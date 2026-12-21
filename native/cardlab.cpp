#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <numeric>
#include <random>
#include <thread>
#include <unordered_map>
#include <vector>
#include "poker.hpp"

namespace {
using Shoe = std::array<int,11>; // index 0 unused
struct Hand {
    int low;
    bool ace;
    int total() const { return low + (ace && low <= 11 ? 10 : 0); }
    Hand add(int r) const { return {low+r, ace || r==1}; }
};
int payoff(int p, int d) {
    if (p>21) return -1;
    return d>21 || p>d ? 1 : -(p<d);
}
struct Solver {
    int up, banned;
    std::unordered_map<uint64_t,double> memo;
    explicit Solver(int u):up(u), banned(u==1 ? 10 : u==10 ? 1 : 0) {}

    double dealer(Shoe &s,int n,Hand d,int p,bool hole) {
        if (d.total()>=17) return payoff(p,d.total());
        double sum=0;
        for(int r=1;r<=10;r++) {
            if (!s[r] || (hole && r==banned)) continue;
            int count=s[r];
            s[r]-=1;
            sum+=count*dealer(s,n-1,d.add(r),p,false);
            s[r]+=1;
        }
        return sum/(hole ? n-s[banned] : n);
    }
    // Within a single root, remaining counts uniquely identify player draws.
    double best(Shoe &s,int n,Hand p) {
        if(p.total()>21) return -1;
        uint64_t key=0;
        for(int c:s) key=(key<<5)|c;
        if(auto it=memo.find(key);it!=memo.end()) return it->second;
        auto a=actions(s,n,p,false);
        return memo[key]=std::max(a[0],a[1]);
    }
    std::array<double,3> actions(Shoe &s,int n,Hand p,bool dbl) {
        double stand=dealer(s,n,{up,up==1},p.total(),true);
        if(p.total()==21) return {stand,stand,0};
        double hit=0, twice=0;
        int eligible=n-s[banned];
        for(int r=1;r<=10;r++) {
            if(!s[r]) continue;
            // Marginalize over legal hidden cards before optimizing the next move.
            double prob=double(s[r])*(eligible-(r!=banned))/eligible/(n-1);
            if(!prob) continue;
            s[r]-=1;
            Hand q=p.add(r);
            hit+=prob*best(s,n-1,q);
            if(dbl) twice+=2*prob*(q.total()>21 ? -1. : dealer(s,n-1,{up,up==1},q.total(),true));
            s[r]+=1;
        }
        return {stand,hit,twice};
    }
};

struct Stream {
    uint64_t state;
    uint64_t next() {
        uint64_t z=(state+=0x9e3779b97f4a7c15ULL);
        z=(z^(z>>30))*0xbf58476d1ce4e5b9ULL;
        z=(z^(z>>27))*0x94d049bb133111ebULL;
        return z^(z>>31);
    }
    int pick(uint64_t n) {
        uint64_t x=next();
        while(x < (0ULL-n)%n) x=next();
        return int(x%n);
    }
};
}
extern "C" int blackjack(const int* counts,int low,int ace,int up,int dbl,
                         int trials,int threads,uint64_t seed,double* out) try {
    Shoe s{};
    for(int r=1;r<=10;r++) {
        s[r]=counts[r-1];
        if(s[r]<0 || s[r]>(r==10?16:4)) return 1;
    }
    int n=std::accumulate(s.begin(),s.end(),0);
    Hand p{low,ace!=0};
    if(up<1 || up>10 || low<2 || low>20 || p.total()>20 || n<15 ||
       threads<1 || threads>64 || trials<0) return 1;
    Solver solver(up);
    if(!trials) {
        auto a=solver.actions(s,n,p,dbl);
        std::copy(a.begin(),a.end(),out);
        return 0;
    }
    // Each trial owns a separate counter interval, independent of worker count.
    std::array<int,52> base{};
    int size=0;
    for(int r=1;r<=10;r++) if(r!=solver.banned)
        for(int j=0;j<s[r];j++) base[size++]=r;
    int eligible=size;
    while(size<n) base[size++]=solver.banned;
    using Sums=std::array<int64_t,3>;
    std::vector<Sums> sums(threads);
    auto run=[&](int worker) {
        Sums local{};
        for(int64_t i=worker;i<trials;i+=threads) {
            Stream rng{seed+uint64_t(i)*128*0x9e3779b97f4a7c15ULL};
            auto deck=base;
            int left=n;
            auto draw=[&](int bound) {
                int idx=rng.pick(bound),card=deck[idx];
                left-=1;
                deck[idx]=deck[left];
                return card;
            };
            Hand d=Hand{up,up==1}.add(draw(eligible));
            // Coupling: generate dealer runout first, then one player draw.
            // Exchangeability gives the same joint law as reserving that draw first.
            while(d.total()<17) d=d.add(draw(left));
            int reward=payoff(p.add(draw(left)).total(),d.total());
            local[0]+=payoff(p.total(),d.total());
            local[1]+=reward; // mandatory stand after one hit
            local[2]+=2*reward;
        }
        sums[worker]=local;
    };
    std::vector<std::thread> pool;
    pool.reserve(threads);
    try { for(int j=1;j<threads;j++) pool.emplace_back(run,j); }
    catch(...) { for(auto &t:pool)t.join(); return 2; }
    run(0);
    for(auto &t:pool)t.join();
    for(int j=0;j<3;j++) {
        int64_t total=0;
        for(auto &row:sums) total+=row[j];
        out[j]=double(total)/trials;
    }
    return 0;
} catch(...) {return 2;}

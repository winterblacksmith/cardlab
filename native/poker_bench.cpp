#include <bit>
#include <cstdint>
#include <thread>
#include <random>
#include <chrono>
#include <iostream>
#include <vector>
#include <algorithm>
#include <cmath>
#include "poker.hpp"
using namespace std;
using Clock=chrono::steady_clock;
struct Deal { uint64_t hero,board,other; };
// One independent stream per block makes the workload invariant to scheduling.
template<class F> void deals(int block, F process){
    mt19937 rng(91827+block);
    uniform_int_distribution<int> card(0,51);
    for(int i=0;i<10000;i++){
        uint64_t used=0;
        auto pick=[&](){
            uint64_t mask;
            do mask=1ULL<<card(rng);while(used&mask);
            used|=mask;
            return mask;
        };
        auto pair=[&](){auto a=pick();return a|pick();};
        auto h=pair(),v=pair();
        for(int k=0;k<5;k++)pick();
        process(Deal{h,used^h^v,v});
    }
}
struct Counts { long wins=0,ties=0; };
Counts run(int n,int blocks){
    vector<thread> workers;
    vector<Counts> results(n);
    for(int i=0;i<n;i++)workers.emplace_back([&,i](){
        Counts c;
        for(int j=i;j<blocks;j+=n)deals(j,[&](Deal d){
            int a=poker::rank7(d.board|d.hero),b=poker::rank7(d.board|d.other);
            c.wins+=a>b;c.ties+=a==b;
        });
        results[i]=c;
    });
    Counts total;
    for(auto& t:workers)t.join();
    for(auto c:results){total.wins+=c.wins;total.ties+=c.ties;}
    return total;
}
int main(){
    cout.precision(10);
    cout<<"workers,rep,showdowns,seconds,wins,ties\n";
    Counts ref{};
    for(int n:{1,2,4,8})run(n,20);
    for(int r=0;r<5;r++)for(int k=0;k<4;k++){
        int n=1<<((k+r)%4);
        auto start=Clock::now();
        Counts c=run(n,1000);
        double seconds=chrono::duration<double>(Clock::now()-start).count();
        if(!ref.wins)ref=c;
        if(c.wins!=ref.wins||c.ties!=ref.ties)return 2;
        cout<<n<<","<<r<<",10000000,"<<seconds<<","<<c.wins<<","<<c.ties<<endl;
    }
    vector<Deal> cases;
    deals(5000,[&](Deal d){cases.push_back(d);});
    vector<double> exact,us;
    for(auto d:cases){
        auto start=Clock::now();
        double e=equity(d.hero,d.board,nullptr);
        double t=chrono::duration<double,micro>(Clock::now()-start).count();
        exact.push_back(e);us.push_back(t);
    }
    sort(us.begin(),us.end());
    cerr<<"Exact 10000 rivers p50/p95 us "<<us[4999]<<" "<<us[9499]<<endl;
    for(int samples:{64,256,1024}){
        mt19937 rng(811);
        double mae=0,regret=0;int errors=0;
        auto start=Clock::now();
        for(int i=0;i<10000;i++){
            auto d=cases[i];
            int avail[45],m=0;
            for(int j=0;j<52;j++)if(!((d.hero|d.board)>>j&1))avail[m++]=j;
            int h=poker::rank7(d.hero|d.board);
            double sum=0;
            for(int j=0;j<samples;j++){
                int a=uniform_int_distribution<int>(0,44)(rng);
                int b=uniform_int_distribution<int>(0,43)(rng);b+=b>=a;
                int v=poker::rank7(d.board|(1ULL<<avail[a])|(1ULL<<avail[b]));
                sum+=(h>v)+0.5*(h==v);
            }
            double e=sum/samples;
            mae+=abs(e-exact[i]);
            if((e>=.25)!=(exact[i]>=.25)){errors++;regret+=abs(120*exact[i]-30);}
        }
        double sec=chrono::duration<double>(Clock::now()-start).count();
        cerr<<"MC "<<samples<<" mean_us MAE disagreements regret_chips "<<sec*100<<" "<<mae/10000<<" "<<errors<<" "<<regret/10000<<endl;
    }
}

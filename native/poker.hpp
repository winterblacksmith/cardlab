#pragma once
// Card index = 4 * rank + suit, from deuce through ace.
namespace poker {
int top(int mask) { return int(std::bit_width(unsigned(mask)))-1; }
int straight(int m) {
    int ends=m&(m<<1)&(m<<2)&(m<<3)&(m<<4);
    return ends ? top(ends) : (m&0x100f)==0x100f ? 3 : -1;
}
int score(int category,int kickers,int first=-1,int second=-1) {
    int result=category;
    for(int i=0;i<5;i++) {
        int rank=i==0 && first>=0 ? first : i==1 && second>=0 ? second : top(kickers);
        result=(result<<4)+(rank+1);
        if(rank>=0) kickers &= ~(1<<rank);
    }
    return result;
}
int rank7(uint64_t hand) {
    int suits[4]{},all=0,pairs=0,trips=0,quads=0;
    while(hand) {
        int card=std::countr_zero(hand), bit=1<<(card/4);
        suits[card%4]|=bit;
        quads|=trips&bit;
        trips|=pairs&bit;
        pairs|=all&bit;
        all|=bit;
        hand&=hand-1;
    }
    for(int suit:suits) if(std::popcount(unsigned(suit))>=5) {
        int high=straight(suit);
        return high>=0 ? score(8,0,high) : score(5,suit);
    }
    if(quads) return score(7,1<<top(all^quads),top(quads));
    int triple=top(trips);
    if(trips && (pairs^(1<<triple)))
        return score(6,0,triple,top(pairs^(1<<triple)));
    int high=straight(all);
    if(high>=0) return score(4,0,high);
    if(trips) {
        int rest=all^trips, best=1<<top(rest);
        return score(3,best|(1<<top(rest^best)),triple);
    }
    int pair=top(pairs);
    if(pairs && (pairs&(pairs-1))) {
        int second=top(pairs^(1<<pair));
        return score(2,1<<top(all^(1<<pair)^(1<<second)),pair,second);
    }
    if(pairs) {
        int rest=all^pairs;
        while(std::popcount(unsigned(rest))>3) rest&=rest-1;
        return score(1,rest,pair);
    }
    return score(0,all);
}
}
extern "C" double equity(uint64_t hero,uint64_t board,const double* weights) {
    if((hero&board) || ((hero|board)>>52) || std::popcount(hero)!=2 ||
       std::popcount(board)!=5) return -1;
    int value=poker::rank7(hero|board);
    double mass=0, wins=0;
    for(int a=0;a<52;a++) {
        uint64_t first=1ULL<<a;
        if(first&(hero|board)) continue;
        for(int b=a+1;b<52;b++) {
            uint64_t second=1ULL<<b;
            if(second&(hero|board)) continue;
            double w=weights ? weights[a*52+b] : 1;
            if(!w) continue;
            int other=poker::rank7(board|first|second);
            mass+=w;
            wins+=w*((value>other)+0.5*(value==other));
        }
    }
    return mass>0 ? wins/mass : -1;
}

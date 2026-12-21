// Heads-up cash practice. Each hand begins 50 big blinds deep.
const Holdem=(()=>{
 const ranks='23456789TJQKA', deck=Array.from({length:52},(_,i)=>ranks[i>>2]+'cdhs'[i%4])
 const streets=['Preflop','Flop','Turn','River']
 const names=['High card','Pair','Two pair','Trips','Straight','Flush','Full house','Quads','Straight flush']
 const base=16**5
 function straight(mask){
  if(mask&16384)mask|=2
  const runs=mask&(mask<<1)&(mask<<2)&(mask<<3)&(mask<<4)
  return runs?31-Math.clz32(runs):0
 }
 function score(cards){
  const counts=Array(15).fill(0), suits=[0,0,0,0], sizes=[0,0,0,0]
  let mask=0,flush=0
  for(const c of cards){
   const r=ranks.indexOf(c[0])+2,s='cdhs'.indexOf(c[1])
   counts[r]++;mask|=1<<r;suits[s]|=1<<r
   if(++sizes[s]>=5)flush=suits[s]
  }
  function pack(category,...vals){
   return category*base+vals.reduce((sum,v,i)=>sum+v*16**(4-i),0)
  }
  function high(bits,n){
   const out=[]
   for(let r=14;r>=2&&out.length<n;r--)if(bits&(1<<r))out.push(r)
   return out
  }
  if(flush)return straight(flush)?pack(8,straight(flush)):pack(5,...high(flush,5))
  const pairs=[];let trips=0
  for(let r=14;r>=2;r--){
   if(counts[r]===4)return pack(7,r,...high(mask^(1<<r),1))
   if(counts[r]===3&&!trips)trips=r
   else if(counts[r]>=2)pairs.push(r)
  }
  if(trips&&pairs.length)return pack(6,trips,pairs[0])
  if(straight(mask))return pack(4,straight(mask))
  if(trips)return pack(3,trips,...high(mask^(1<<trips),2))
  const [a,b]=pairs
  if(b)return pack(2,a,b,...high(mask^(1<<a)^(1<<b),1))
  if(a)return pack(1,a,...high(mask^(1<<a),3))
  return pack(0,...high(mask,5))
 }
 const name=cards=>names[Math.floor(score(cards)/base)]
 function rng(seed){
  return ()=>{seed=(seed+0x6D2B79F5)|0;let t=Math.imul(seed^(seed>>>15),1|seed)
   t=(t+Math.imul(t^(t>>>7),61|t))^t;return ((t^(t>>>14))>>>0)/4294967296}
 }
 // Only public cards and the requesting seat's hole cards enter the estimator.
 function equity(hero,board,random,trials=2000){
  const unseen=deck.filter(c=>!hero.includes(c)&&!board.includes(c))
  let wins=0,ties=0,n=0
  function count(h,v){wins+=+(h>v);ties+=+(h===v);n++}
  if(board.length===5){
   const h=score([...board,...hero])
   for(let i=0;i<45;i++)for(let j=0;j<i;j++)count(h,score([...board,unseen[i],unseen[j]]))
  }else for(let i=0;i<trials;i++){
   for(let j=0;j<7-board.length;j++){
    const k=j+Math.floor(random()*(unseen.length-j))
    const tmp=unseen[j];unseen[j]=unseen[k];unseen[k]=tmp
   }
   const b=board.concat(unseen.slice(2,7-board.length))
   count(score(b.concat(hero)),score([...b,unseen[0],unseen[1]]))
  }
  return {wins,ties,n,value:(wins+ties/2)/n}
 }
 class Hand{
  constructor(random,button=0){
   const d=deck.slice()
   for(let i=0;i<9;i++){
    const j=i+Math.floor(random()*(52-i));[d[i],d[j]]=[d[j],d[i]]
   }
   this.hole=[[d[0],d[2]],[d[1],d[3]]];this.runout=d.slice(4,9)
   this.board=[];this.button=this.actor=button;this.street=0
   this.paid=this.bets=button?[2,1]:[1,2];this.paid=this.bets.slice()
   this.last=2;this.actions=0;this.done=false;this.history=['Blinds · '+(button?'Bot':'You')+' 1 / '+(button?'You':'Bot')+' 2']
  }
  get pot(){return this.paid[0]+this.paid[1]}
  legal(){
   if(this.done)return null
   const i=this.actor,high=this.bets[1-i],max=this.bets[i]+100-this.paid[i]
   return {call:high-this.bets[i],min:Math.min(max,high+this.last),max,raise:high<max}
  }
  settle(winner,show){
   this.done=true;this.show=show
   this.net=winner===2?0:winner===0?this.paid[1]:-this.paid[0]
   this.history.push(winner===2?'Split pot':(winner?'Bot wins ':'You win ')+this.pot)
  }
  act(move,target){
   const l=this.legal(),i=this.actor,j=1-i
   if(!l||!['fold','raise','call','check'].includes(move)||
     (move==='raise'&&(!l.raise||!Number.isInteger(target)||target<l.min||target>l.max))||
     (move==='check'&&l.call)||(move==='call'||move==='fold')&&!l.call)throw Error('Illegal move')
   this.history.push(streets[this.street]+' · '+(i?'Bot':'You')+' · '+move+(move==='raise'?' to '+target:move==='call'?' '+l.call:''))
   if(move==='fold')return this.settle(j,false)
   const cost=move==='raise'?target-this.bets[i]:l.call
   this.paid[i]+=cost;this.bets[i]+=cost;this.actor=j;this.actions++
   if(move==='raise'){this.last=target-this.bets[j];return}
   if(this.actions<2)return
   if(this.street===3||this.paid[i]===100){
    this.board=this.runout.slice()
    const [a,b]=this.hole.map(h=>score(h.concat(this.board)))
    return this.settle(a===b?2:a>b?0:1,true)
   }
   this.street++;this.board=this.runout.slice(0,this.street+2)
   this.bets=[0,0];this.actions=0;this.last=2;this.actor=1-this.button
  }
 }
 // Stochastic demonstration policy. Uses only own cards, public board and price.
 function bot(h,random,style=0){
  const l=h.legal(),i=h.actor,c=h.hole[i],b=h.board
  const r=c.map(x=>ranks.indexOf(x[0])/12)
  const strength=b.length?Math.min(.96,.16+.205*Math.floor(score(c.concat(b))/base)+.15*Math.max(...r)):
    .1+.29*(r[0]+r[1])+.32*(r[0]===r[1])+.06*(c[0][1]===c[1][1])
  const price=l.call/(h.pot+l.call)
  if(l.call&&random()<1/(1+Math.exp(9*(strength-price-.08+style))))return ['fold']
  if(l.raise&&random()<.045+.65*strength**3+style*.3)
   return ['raise',Math.min(l.max,Math.max(l.min,h.bets[1-i]+Math.ceil((h.pot+l.call)/2)))]
  return [l.call?'call':'check']
 }
 function features(h,call,pot){
  const b=h.board
  return [1,call/(pot+call),h.street===0?1:0,h.street===1?1:0,h.street===2?1:0,
    b.length-new Set(b.map(c=>c[0])).size,Math.max(0,...b.map(c=>b.filter(d=>d[1]===c[1]).length)),
    h.actions/5,Math.log1p(pot-call)/5]
 }
 return {features,Hand,score,name,deck,streets,rng,equity,bot}
})()
if(typeof module!=='undefined')module.exports=Holdem

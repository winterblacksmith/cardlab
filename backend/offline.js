const val=c=>Math.min(10,' A23456789TJQK'.indexOf(c[0]))
const sum=h=>h.reduce((n,c)=>n+val(c),0)
const points=(n,a)=>n+(a&&n<=11?10:0)
const total=h=>points(sum(h),h.some(c=>val(c)==1))
function solve(count,up,hand,dbl){
 const banned=up==10?1:up==1?10:0,memo=new Map()
 function dealer(n,l,a,p,hole){
  let d=points(l,a),ev=0
  if(d>=17)return d>21?1:Math.sign(p-d)
  for(let i=1;i<=10;i++){
   let k=count[i]
   if(!k||(hole&&i==banned))continue
   count[i]-=1
   ev+=k*dealer(n-1,l+i,a||i==1,p,false)
   count[i]+=1
  }
  return ev/(n-(hole?count[banned]:0))
 }
 function walk(n,l,a,root){
  let p=points(l,a)
  if(p>21)return -1
  let key=count.join(',')
  if(memo.has(key))return memo.get(key)
  let stand=dealer(n,up,up==1,p,true),hit=0,twice=0,e=n-count[banned]
  if(p==21)return stand
  for(let i=1;i<=10;i++){
   let q=count[i]*(e-Number(i!=banned))/e/(n-1)
   if(!q)continue
   count[i]-=1
   hit+=q*walk(n-1,l+i,a||i==1,false)
   let t=points(l+i,a||i==1)
   if(root&&dbl)twice+=2*q*(t>21?-1:dealer(n-1,up,up==1,t,true))
   count[i]+=1
  }
  if(root)return dbl?{stand,hit,double:twice}:{stand,hit}
  memo.set(key,Math.max(stand,hit))
  return memo.get(key)
 }
 return walk(count.reduce((a,b)=>a+b),sum(hand),hand.some(c=>val(c)==1),true)
}
function predict(count,up,h,dbl){
 const x=Array(38).fill(0)
 x[total(h)-4]=1
 x[16+up]=1
 x[27]=Number(total(h)!=sum(h))
 for(let i=1;i<=10;i++)x[27+i]=count[i]/(i==10?16:4)
 const layer=(v,w,b)=>b.map((z,j)=>v.reduce((a,t,i)=>a+t*w[i][j],z))
 const [stand,hit,d]=layer(layer(x,model.w,model.b).map(t=>Math.max(0,t)),model.u,model.d)
 return dbl?{stand,hit,double:d}:{stand,hit}
}
let deck=[],player=[],dealerHand=[],chips=100,stake=0,net=0,state='idle'
function settle(n){net=n;chips+=n;state='settled'}
async function api({action,uniform,weight,bet=1,pot=90,call=30}){
 if(action=='river'){
  const equity=uniform?uniformEquity:1-weight/100,call_ev=(pot+call)*equity-call
  return {equity,call_ev,action:Math.abs(call_ev)<1e-9?'either':call_ev>0?'call':'fold'}
 }
 if(action=='reset'){deck=[];player=[];dealerHand=[];chips=100;stake=0;net=0;state='idle'}
 if(action=='deal'&&state!='playing'&&chips>=1){
  if(!Number.isInteger(bet)||bet<1||bet>chips)throw Error('Invalid bet')
  stake=bet
  if(deck.length<26){
   deck=[...'A23456789TJQK'].flatMap(r=>[...'cdhs'].map(s=>r+s))
   for(let i=51;i>0;i-=1){
    let j=Math.floor(Math.random()*(i+1))
    ;[deck[i],deck[j]]=[deck[j],deck[i]]
   }
  }
  player=[deck.pop()];dealerHand=[deck.pop()];player.push(deck.pop());dealerHand.push(deck.pop())
  state='playing';net=0
  let p=total(player)==21,d=total(dealerHand)==21
  if(p||d)settle(p&&d?0:p?1.5*stake:-stake)
 }else if(state=='playing'&&['stand','hit','double'].includes(action)){
  if(action=='double'){
   if(player.length!=2||chips<2*stake)throw Error('Double unavailable')
   stake*=2
  }
  if(action!='stand')player.push(deck.pop())
  let p=total(player)
  if(p>21)settle(-stake)
  else if(action!='hit'||p==21){
   while(total(dealerHand)<17)dealerHand.push(deck.pop())
   let d=total(dealerHand)
   settle(stake*(d>21?1:Math.sign(p-d)))
  }
 }
 let analysis={},moves=[],live=state=='playing'
 if(live){
  let count=Array(11).fill(0),up=val(dealerHand[0]),dbl=player.length==2&&chips>=2*stake
  for(let c of [...deck,dealerHand[1]])count[val(c)]++
  analysis.exact=solve(count,up,player,dbl)
  if(player.length==2)analysis.mlp=predict(count,up,player,dbl)
  moves=dbl?['hit','stand','double']:['hit','stand']
 }
 return {state,stake,player,dealer:live?dealerHand.slice(0,1):dealerHand,chips,net,analysis,moves,total:total(player)}
}

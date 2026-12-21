;(()=>{
 const H=Holdem, main=document.querySelector('main'), bank=document.querySelector('.bank'), footer=document.querySelector('footer')
 let hand,number=0,profit=0,waiting=false
 const pct=x=>(100*x).toFixed(1)+'%'
 function cards(id,cs){
  const row=$(id)
  if(row.dataset.key===JSON.stringify(cs))return
  row.dataset.key=JSON.stringify(cs)
  const nodes=cs.map((c,i)=>{
   const old=row.children[i]
   if(old&&old.dataset.card===String(c))return old
   const n=c==='empty'?document.createElement('div'):face(c)
   if(c==='empty')n.className='ghost'
   n.dataset.card=String(c)
   n.style.animationDelay=(i*45)+'ms'
   return n
  })
  row.replaceChildren(...nodes);layout(row)
 }
 function forecast(){
  const h=hand,l=h.legal(),to=+$('sizeBet').value,extra=to-h.bets[0]
  $('sizeLabel').textContent=(h.bets[1]?'Raise to ':'Bet ')+to
  const x=H.features({...h,actions:h.actions+1},to-h.bets[1],h.pot+extra)
  const p=foldProbability(x,foldLayers)
  $('predict').innerHTML='<small>Will the bot fold?</small><div class="call">'+pct(p)+'</div><p>Adding '+extra+' chips brings your bet to '+to+'. The model estimates the bot folds about '+Math.round(100*p)+' times in 100 similar spots. Otherwise it calls or raises.</p><details><summary>How the prediction works</summary><p>Move the slider to test a different amount. A PyTorch network learned from simulated bets using the price to call, betting round, board, pot and action count. It cannot see the bot’s cards. It predicts a reaction, not the best bet.</p></details>'
 }
 function button(label,fn,primary=false){
  const b=document.createElement('button');b.textContent=label;b.onclick=fn
  if(primary)b.className='primary'
  $('pMoves').append(b)
 }
 function render(){
  const h=hand,l=h.legal(),end=h.done
  $('handNo').textContent='Hand '+number
  $('session').textContent='Session '+signed(profit)
  $('opp').textContent='Bot'+(h.button?' · Button':'')+' · '+(end?100-h.net:100-h.paid[1])+' chips'+(h.show?' · '+H.name(h.hole[1].concat(h.board)):'')
  $('heroSeat').textContent='You'+(!h.button?' · Button':'')+' · '+(end?100+h.net:100-h.paid[0])+' chips'
  cards('oppCards',h.show?h.hole[1]:[null,null])
  cards('mine',h.hole[0]);cards('community',h.board.concat(Array(5-h.board.length).fill('empty')))
  $('myRank').textContent=h.board.length?H.name(h.hole[0].concat(h.board)):'Your hole cards'
  $('potLabel').textContent=end?(h.net===0?'Split pot':h.net>0?'You win +'+h.net:'You lose '+(-h.net)):'Pot · '+h.pot
  $('round').textContent=end?(h.show?'Showdown':'Fold')+' · '+h.pot+' in pot':H.streets[h.street]+' · '+(h.actor?'Bot to act':l.call?l.call+' to call':'Your action')
  $('phistory').innerHTML=h.history.map((x,i)=>'<div class="event"><span>'+(i+1)+'</span>'+x+'</div>').join('')
  $('phistory').scrollTop=$('phistory').scrollHeight
  $('pMoves').replaceChildren();$('sizing').hidden=true;$('predict').textContent=''
  if(end){
   $('odds').innerHTML='<small>Hand settled</small><div class="call">'+signed(h.net)+' chips</div><p>Each new hand starts with 100 chips. Session profit carries forward.</p>'
   button('Next hand',dealPoker,true);return
  }
  if(h.actor){$('odds').textContent='Waiting for bot…';return}
  const e=H.equity(h.hole[0],h.board,H.rng(191+number*17+h.street))
  $('odds').innerHTML='<small>Your average share of the pot</small><div class="call">'+pct(e.value)+' equity</div><div class="meter"><div></div></div><p>Win '+pct(e.wins/e.n)+' · Tie '+pct(e.ties/e.n)+' · Lose '+pct((e.n-e.wins-e.ties)/e.n)+'</p><details><summary>Where does this come from?</summary><p>'+(h.street===3?'We checked all 990 possible pairs of opposing cards.':'We kept your cards and the visible board, then dealt 2,000 possible finishes.')+' Each possible opponent hand starts equally likely, regardless of betting. We assume nobody folds.</p><p>'+e.wins+' wins + half of '+e.ties+' ties = '+(e.wins+e.ties/2)+' full wins out of '+e.n+'. You lost the other '+(e.n-e.wins-e.ties)+' deals.</p></details>'
  $('odds').querySelector('.meter div').style.width=pct(e.value)
  if(l.call){
   const ev=e.value*(h.pot+l.call)-l.call
   $('odds').innerHTML+='<p class="sub">Equity needed to call · '+pct(l.call/(h.pot+l.call))+' · Average call result · '+signed(ev.toFixed(2))+'</p><p>Measured in chips if nobody bets again. Folding costs 0 extra.</p>'
   button('Fold',()=>turn(['fold']))
  }
  button(l.call?'Call '+l.call:'Check',()=>turn([l.call?'call':'check']),true)
  if(l.raise){
   $('sizing').hidden=false
   const slider=$('sizeBet')
   slider.min=l.min;slider.max=l.max
   $('half').onclick=()=>{slider.value=Math.min(l.max,Math.max(l.min,h.bets[1]+Math.ceil((h.pot+l.call)/2)));forecast()}
   $('allIn').onclick=()=>{slider.value=l.max;forecast()}
   slider.oninput=forecast;$('half').onclick()
   button(h.bets[1]?'Raise':'Bet',()=>turn(['raise',+slider.value]))
  }
 }
 async function turn(action){
  if(waiting)return
  waiting=true
  try{
   if(action)hand.act(...action)
   while(!hand.done&&hand.actor){
    render();await pause(520);hand.act(...H.bot(hand,Math.random,.025))
   }
   if(hand.done)profit+=hand.net
   render()
  }finally{waiting=false}
 }
 function dealPoker(){
  if(waiting)return
  hand=new H.Hand(Math.random,number++%2);turn()
 }
 $('restartP').onclick=()=>{if(!waiting){number=profit=0;dealPoker()}}
 function toggle(active){
  main.hidden=bank.hidden=footer.hidden=active
  $('hold').hidden=!active
  $('holdTab').classList.toggle('on',active)
  $('pk').classList.toggle('on',!active&&pokerMode)
  $('bj').classList.toggle('on',!active&&!pokerMode)
 }
 $('holdTab').onclick=()=>{if(busy)return;toggle(true);if(!hand)dealPoker();else render()}
 for(const id of ['bj','pk'])$(id).onclick=()=>{if(busy||waiting)return;toggle(false);switchGame(id==='pk')}
})()

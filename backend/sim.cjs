const H=require('./holdem.js'),fs=require('node:fs'),assert=require('node:assert/strict')
function run(n,seed,style,collect){
 const rand=H.rng(seed),rows=[]
 let show=0,actions=0,net=0
 const t=performance.now()
 for(let i=0;i<n;i++){
  const h=new H.Hand(rand,i%2)
  while(!h.done){
   const l=h.legal()
   let a=H.bot(h,rand,h.actor?style:0)
   if(collect&&h.actor===0&&l.raise&&rand()<.32)
    a=['raise',Math.min(l.max,Math.max(l.min,h.bets[1]+Math.ceil((h.pot+l.call)*[.25,.5,1,2][Math.floor(rand()*4)])))]
   if(collect&&h.actor===1&&l.call&&h.actions)
    rows.push([...H.features(h,l.call,h.pot),+(a[0]==='fold')].join(','))
   h.act(...a);actions++
   if(Math.max(...h.paid)>100||h.net>100)throw Error('Stack limit')
  }
  show+=+h.show;net+=h.net
 }
 return {metrics:{n,seed,show,actions,net,seconds:(performance.now()-t)/1000},rows}
}
if(process.argv.includes('data')){
 for(const [name,seed,style] of [['tight',731,-.12],['loose',732,.12],['test',927,.025]]){
  const r=run(60000,seed,style,true)
  fs.writeFileSync('/tmp/cardlab-'+name+'.csv',r.rows.join('\n'))
 }
}else{
 run(20000,1,0,false)
 const results=Array.from({length:5},()=>run(1000000,659,0,false).metrics)
 for(const x of results)for(const k of ['net','actions','show'])assert.equal(x[k],results[0][k])
 console.log(JSON.stringify(results,null,2))
}

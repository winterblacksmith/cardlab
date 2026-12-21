const H=require('./holdem.js'),a=require('node:assert/strict')
const rand=H.rng(22)
let h=new H.Hand(rand)
a.equal(h.legal().call,1)
a.throws(()=>h.act('check'))
a.throws(()=>h.act('raise',3))
h.act('call');a.equal(h.actor,1);a.equal(h.street,0)
h.act('check');a.equal(h.board.length,3);a.equal(h.actor,1)
h.act('raise',7);a.equal(h.legal().min,14)
h.act('raise',19);a.equal(h.legal().min,31)
h.act('fold');a.equal(h.net,9);a.equal(h.show,false)
a.throws(()=>h.act('check'))
h=new H.Hand(rand,1)
h.runout='As Ks Qs Js Ts'.split(' ');h.hole=[['2c','3c'],['4c','5d']]
h.act('raise',100);a.equal(h.legal().raise,false);h.act('call')
a.equal(h.net,0);a.equal(h.pot,200);a.equal(h.board.length,5)
a.equal(H.equity(h.hole[0],h.board,rand).ties,990)
h=new H.Hand(rand)
h.act('call');for(let i=0;i<7;i++)h.act('check')
a.ok(h.done&&h.show)
const fixtures=[]
for(let i=0;i<10000;i++){
 const d=new H.Hand(rand,i%2)
 a.equal(new Set(d.hole.flat().concat(d.runout)).size,9)
 const cards=d.hole[0].concat(d.runout)
 fixtures.push([cards,H.score(cards)])
 while(!d.done){
  const l=d.legal()
  if(l.raise&&rand()<.35)d.act('raise',l.min+Math.floor(rand()*(l.max-l.min+1)))
  else d.act(l.call?(rand()<.1?'fold':'call'):'check')
  a.ok(d.pot<=200&&d.history.length<210)
 }
 a.ok(d.show?d.paid[0]===d.paid[1]:!d.show)
}
const python=`import json,sys
from app.poker import best
for cards,n in json.load(sys.stdin):
    c,*r=best(cards)
    assert n==c*16**5+sum(v*16**(4-i) for i,v in enumerate(r)), (cards,n,best(cards))
print("10000 scores matched Python best-of-21 reference")`
require('node:child_process').execFileSync('python3',['-c',python],{cwd:__dirname,input:JSON.stringify(fixtures),stdio:['pipe','inherit','inherit']})
const predict=require('./infer.js'),weights=require('./fold_net.json'),checks=require('./fold_checks.json')
const maxError=Math.max(...checks.map(([x,p])=>Math.abs(predict(x,weights)-p)))
a.ok(maxError<1e-6)
console.log('PyTorch parity',checks.length,'cases, maximum absolute error',maxError)

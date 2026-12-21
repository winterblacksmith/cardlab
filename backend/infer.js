// Mirror the trained PyTorch Linear, ReLU, Linear, ReLU, Linear network.
function foldProbability(features,layers){
 let values=features.slice(1)
 for(const [i,layer] of layers.entries()){
  values=layer.w.map((row,j)=>{
   const z=row.reduce((a,w,k)=>a+w*values[k],layer.b[j])
   return i===layers.length-1?z:Math.max(0,z)
  })
 }
 return 1/(1+Math.exp(-values[0]))
}
if(typeof module!=='undefined')module.exports=foldProbability

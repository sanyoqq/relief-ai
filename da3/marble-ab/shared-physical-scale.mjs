export function sharedHeightScale(a,b){
 let min=Infinity,max=-Infinity;
 for(const f of [a,b]){
  if(!f||!Number.isSafeInteger(f.nx)||!Number.isSafeInteger(f.ny)||f.nx<1||f.ny<1||!Number.isSafeInteger(f.nx*f.ny)||f.a?.length!==f.nx*f.ny||!Number.isFinite(f.D)||f.D<=0)throw Error('Invalid height field');
  for(const v of f.a){if(!Number.isFinite(v)||v<0||v>1)throw Error('Invalid height sample');const mm=v*f.D;min=Math.min(min,mm);max=Math.max(max,mm);}
 }
 const span=max-min;
 return {min,max,normalize:mm=>{if(!Number.isFinite(mm))throw Error('Invalid physical height');return span===0?0:(mm-min)/span;}};
}

export function sharedExport(a,b){
 let min=Infinity,max=-Infinity;
 for(const f of [a,b]){
  if(!f||!Number.isSafeInteger(f.nx)||!Number.isSafeInteger(f.ny)||f.nx<1||f.ny<1||!Number.isSafeInteger(f.nx*f.ny)||f.a?.length!==f.nx*f.ny||!Number.isFinite(f.D)||f.D<=0)throw Error('Invalid height field');
  for(const v of f.a){if(!Number.isFinite(v)||v<0||v>1)throw Error('Invalid height sample');const mm=v*f.D;min=Math.min(min,mm);max=Math.max(max,mm);}
 }
 const span=max-min;
 const encode=f=>({...f,a:Float64Array.from(f.a,v=>span?(v*f.D-min)/span:0)});
 return {A:encode(a),B:encode(b),metadata:{version:1,unit:'mm',min,max,levels:65535,constant:span===0}};
}

// Compare registered grids in physical millimetres, not independently normalized values.
export function physicalGridDifference(a,b){
 for(const f of [a,b]){
  if(!f||!Number.isSafeInteger(f.nx)||!Number.isSafeInteger(f.ny)||f.nx<1||f.ny<1||!Number.isSafeInteger(f.nx*f.ny)||f.a?.length!==f.nx*f.ny||!Number.isFinite(f.D)||f.D<=0)throw Error('Invalid height field');
  for(const v of f.a)if(!Number.isFinite(v)||v<0||v>1)throw Error('Invalid height sample');
 }
 if(a.nx!==b.nx||a.ny!==b.ny)throw Error('Grid dimensions differ');
 const delta=new Float64Array(a.a.length);let maxAbs=0,meanAbs=0;
 for(let i=0;i<delta.length;i++){const d=b.a[i]*b.D-a.a[i]*a.D;delta[i]=d;const abs=Math.abs(d);maxAbs=Math.max(maxAbs,abs);meanAbs+=(abs-meanAbs)/(i+1);}
 return {delta,maxAbs,meanAbs,nx:a.nx,ny:a.ny};
}

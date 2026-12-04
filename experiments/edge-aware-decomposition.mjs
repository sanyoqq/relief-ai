// Experimental edge-aware relief decomposition; independent of UI and inference.
// Input: normalized Float32 heights and optional foreground confidence.
export function decomposeRelief(a,w,h,{radius=8,range=.12,volume=1,detail=1,mask=null}={}){
 if(a.length!==w*h || (mask&&mask.length!==a.length))throw new Error('Invalid dimensions');
 if(volume===1&&detail===1)return a.slice();
 const r=Math.max(1,Math.min(64,Math.round(radius))),sigma=Math.max(.001,range);
 const pass=(input,vertical)=>{
  const out=new Float32Array(a.length);
  for(let y=0;y<h;y++)for(let x=0;x<w;x++){
   const i=y*w+x;if(a[i]<=0||(mask&&mask[i]<=0))continue;
   let sum=0,weight=0;
   for(let k=-r;k<=r;k++){
    const xx=vertical?x:x+k,yy=vertical?y+k:y;
    if(xx<0||xx>=w||yy<0||yy>=h)continue;
    const j=yy*w+xx;if(a[j]<=0||(mask&&mask[j]<=0))continue;
    const d=(a[j]-a[i])/sigma;
    const q=Math.exp(-2*k*k/(r*r)-.5*d*d)*(mask?mask[j]:1);
    sum+=q*input[j];weight+=q;
   }
   out[i]=weight?sum/weight:input[i];
  }return out;
 };
 const base=pass(pass(a,false),true);
 return Float32Array.from(a,(v,i)=>v<=0||(mask&&mask[i]<=0)?0:Math.max(0,Math.min(1,volume*base[i]+detail*(v-base[i]))));
}

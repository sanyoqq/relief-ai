import {sharedHeightScale} from './shared-physical-scale.mjs';
// Physical relief above base; no resampling or independent normalization.
export function compareCncHeights(a,b){
 const {min,max}=sharedHeightScale(a,b);
 const stats=f=>{let low=Infinity,high=-Infinity;for(const v of f.a){const mm=v*f.D;low=Math.min(low,mm);high=Math.max(high,mm);}return {minMm:low,maxMm:high,rangeMm:high-low};};
 const A=stats(a),B=stats(b);
 return {A,B,sharedMinMm:min,sharedMaxMm:max,peakDifferenceMm:B.maxMm-A.maxMm};
}

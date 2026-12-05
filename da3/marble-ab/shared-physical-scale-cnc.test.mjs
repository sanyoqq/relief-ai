import {test} from 'node:test';
import assert from 'node:assert/strict';
import {sharedHeightScale} from './shared-physical-scale.mjs';
const field=(D,a)=>({D,nx:a.length,ny:1,a:Float32Array.from(a)});
test('physical 2/4 mm ratio is independent of A/B order',()=>{
 const a=field(2,[0,1]),b=field(4,[0,1]);
 for(const [x,y] of [[a,b],[b,a]]){const s=sharedHeightScale(x,y);assert.equal(s.min,0);assert.equal(s.max,4);assert.equal(s.normalize(2),0.5);}
});
test('constant maps with different physical heights remain distinguishable',()=>{
 const s=sharedHeightScale(field(2,[1,1]),field(4,[1,1]));assert.equal(s.min,2);assert.equal(s.max,4);assert.equal(s.normalize(2),0);assert.equal(s.normalize(4),1);
});
test('identical constant maps have finite zero normalization',()=>{
 const s=sharedHeightScale(field(2,[1,1]),field(2,[1,1]));assert.equal(s.normalize(2),0);
});
test('invalid samples and incomplete fields in either slot are rejected',()=>{
 const good=field(2,[0,1]);for(const bad of [field(4,[0,NaN]),field(4,[0,Infinity]),{...good,nx:3},{...good,D:0},field(4,[0,1.5])]){assert.throws(()=>sharedHeightScale(good,bad));assert.throws(()=>sharedHeightScale(bad,good));}
});

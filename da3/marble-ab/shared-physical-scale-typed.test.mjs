import {test} from 'node:test';
import assert from 'node:assert/strict';
import {sharedHeightScale} from './shared-physical-scale.mjs';
const field=(a,D)=>({a:Float32Array.from(a),D,nx:2,ny:2});
test('CNC typed fields preserve nonzero common minimum and physical differences',()=>{
 const a=field([.5,.75,1,.5],2), b=field([.25,.5,.75,1],4);
 const s=sharedHeightScale(a,b);
 assert.equal(s.min,1); assert.equal(s.max,4);
 assert.equal(s.normalize(2),1/3); assert.equal(s.normalize(4),1);
 assert.deepEqual([...a.a],[.5,.75,1,.5]);
 assert.deepEqual([...b.a],[.25,.5,.75,1]);
});
test('equal physical constant heights across different depth settings',()=>{
 const s=sharedHeightScale(field([1,1,1,1],2),field([.5,.5,.5,.5],4));
 assert.equal(s.min,2);assert.equal(s.max,2);assert.equal(s.normalize(2),0);
});
test('NaN in second typed field rejects entire comparison',()=>{
 assert.throws(()=>sharedHeightScale(field([0,1,0,1],2),field([0,1,NaN,1],4)),/Invalid height sample/);
});

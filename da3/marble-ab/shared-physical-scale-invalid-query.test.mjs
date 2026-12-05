import {test} from 'node:test';
import assert from 'node:assert/strict';
import {sharedHeightScale} from './shared-physical-scale.mjs';
const field=(D,a=[0,1])=>({nx:a.length,ny:1,D,a});
test('shared 2/4 mm scale rejects invalid query heights',()=>{
 const s=sharedHeightScale(field(2),field(4));
 assert.equal(s.normalize(2),.5);assert.equal(s.normalize(4),1);
 for(const v of [NaN,Infinity,-Infinity,undefined,'2'])assert.throws(()=>s.normalize(v),/Invalid physical height/);
});
test('constant scale still rejects NaN',()=>{
 const s=sharedHeightScale(field(4,[.5]),field(4,[.5]));
 assert.equal(s.normalize(2),0);assert.throws(()=>s.normalize(NaN),/Invalid physical height/);
});
test('missing field and invalid samples rejected',()=>{
 assert.throws(()=>sharedHeightScale(null,field(4)),/Invalid height field/);
 assert.throws(()=>sharedHeightScale(field(2,[NaN]),field(4)),/Invalid height sample/);
});

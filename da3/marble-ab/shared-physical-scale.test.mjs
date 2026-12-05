import test from 'node:test';
import assert from 'node:assert/strict';
import {sharedHeightScale} from './shared-physical-scale.mjs';
const field=(a,D)=>({a,D,nx:a.length,ny:1});
test('2 and 4 mm share one scale',()=>{const q=sharedHeightScale(field([0,1],2),field([0,1],4));assert.equal(q.min,0);assert.equal(q.max,4);assert.equal(q.normalize(2),.5);assert.equal(q.normalize(4),1);});
test('constant map',()=>{const q=sharedHeightScale(field([1],2),field([1],2));assert.equal(q.min,2);assert.equal(q.max,2);assert.equal(q.normalize(2),0);});
test('reject NaN',()=>assert.throws(()=>sharedHeightScale(field([NaN],2),field([1],4))));

import {test} from 'node:test';
import assert from 'node:assert/strict';
import {compareCncHeights} from './cnc-height-compare.mjs';
const f=(a,D)=>({a:Float32Array.from(a),D,nx:a.length,ny:1});
test('2 and 4 mm',()=>{const r=compareCncHeights(f([0,1],2),f([0,1],4));assert.equal(r.A.maxMm,2);assert.equal(r.B.maxMm,4);assert.equal(r.peakDifferenceMm,2);});
test('constant offset',()=>{const r=compareCncHeights(f([.5,.5],2),f([.5,.5],4));assert.equal(r.A.rangeMm,0);assert.equal(r.sharedMinMm,1);assert.equal(r.sharedMaxMm,2);});
test('NaN rejected',()=>assert.throws(()=>compareCncHeights(f([NaN],2),f([1],4))));

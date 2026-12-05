import {test} from 'node:test';
import assert from 'node:assert/strict';
import {physicalGridDifference as diff} from './physical-grid-difference.mjs';
const f=(a,D,nx=2,ny=2)=>({a:Float32Array.from(a),D,nx,ny});
test('2 and 4 mm share physical units',()=>{const r=diff(f([0,.5,1,1],2),f([0,.5,1,1],4));assert.deepEqual([...r.delta],[0,1,2,2]);assert.equal(r.maxAbs,2);assert.equal(r.meanAbs,1.25)});
test('constant maps retain offset',()=>assert.deepEqual([...diff(f([1,1,1,1],2),f([1,1,1,1],4)).delta],[2,2,2,2]));
test('reject NaN',()=>assert.throws(()=>diff(f([0,NaN,0,0],2),f([0,0,0,0],4)),/Invalid height sample/));
test('reject same length but different shape',()=>assert.throws(()=>diff(f([0,0,0,0],2),f([0,0,0,0],4,4,1)),/Grid dimensions differ/));

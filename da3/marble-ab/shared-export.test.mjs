import {test} from 'node:test';
import assert from 'node:assert/strict';
import {sharedExport} from './shared-export.mjs';
const f=(D,a)=>({D,a,nx:a.length,ny:1});
test('2 and 4 mm share scale',()=>{const r=sharedExport(f(2,[0,1]),f(4,[0,1]));assert.deepEqual([...r.A.a],[0,.5]);assert.deepEqual([...r.B.a],[0,1]);assert.equal(r.metadata.max,4);});
test('constant nonzero height retained in metadata',()=>{const r=sharedExport(f(2,[1]),f(4,[.5]));assert.equal(r.metadata.min,2);assert.equal(r.metadata.max,2);assert.equal(r.A.a[0],0);});
test('NaN rejected',()=>assert.throws(()=>sharedExport(f(2,[NaN]),f(4,[1]))));
test('offset and quantization',()=>{const r=sharedExport(f(2,[.5,1]),f(4,[1]));const v=r.metadata.min+Math.round(r.A.a[1]*65535)/65535*(r.metadata.max-r.metadata.min);assert.ok(Math.abs(v-2)<=3/131070);});

import {test} from 'node:test';
import assert from 'node:assert/strict';
import {physicalLegend} from './physical-legend.mjs';
test('2 and 4 mm share midpoint and endpoint',()=>{const t=physicalLegend({min:0,max:4});assert.deepEqual(t[2],{gray:128,mm:2});assert.deepEqual(t[4],{gray:255,mm:4});});
test('constant map',()=>assert.ok(physicalLegend({min:2,max:2}).every(t=>t.mm===2)));
test('NaN rejected',()=>assert.throws(()=>physicalLegend({min:0,max:NaN})));

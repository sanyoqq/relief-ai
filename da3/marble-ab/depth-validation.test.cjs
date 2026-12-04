// Run: node --test da3/marble-ab/depth-validation.test.cjs
const {readFileSync}=require('node:fs');
const {join}=require('node:path');
const {runInNewContext}=require('node:vm');
const {test}=require('node:test');
const assert=require('node:assert/strict');
const html=readFileSync(join(__dirname,'index.html'),'utf8');
const source=html.match(/^function compareABFields\(a,b\)\{[\s\S]*?^\}/m);
assert.ok(source,'Production compareABFields must exist');
const compare=runInNewContext(source[0]+'\ncompareABFields');
const field=(a=[0,.25,.5,1],extra={})=>({nx:2,ny:2,W:20,H:20,D:4,B:2,a,...extra});
test('valid map and metric units',()=>{const r=compare(field(),field([0,.5,.5,1]));assert.equal(r.mean,.25);assert.equal(r.rms,.5);assert.equal(r.max,1);assert.equal(r.changed,25);});
for(const value of [NaN,Infinity,-Infinity,-.1,1.1])test('reject '+value,()=>{assert.throws(()=>compare(field([0,value,.5,1]),field()),/карта глубины/);assert.throws(()=>compare(field(),field([0,value,.5,1])),/карта глубины/);});
test('mismatched dimensions',()=>assert.throws(()=>compare(field(),field([0,.25,.5,1],{nx:4,ny:1})),/Несовместимые/));
test('incomplete array',()=>{assert.throws(()=>compare(field([0,.5]),field()),/геометрия/);assert.throws(()=>compare(field(),field([0,.5])),/геометрия/);});

test('STL export refuses invalid fields before geometry or download',()=>{
 const validator=html.match(/^function validateReliefField\([\s\S]*?^\}/m);
 const handler=html.match(/^\$\('save'\)\.onclick=.*?(?=function pngChunk)/m);
 assert.ok(validator && handler,'Production STL handler and validator must exist');
 for(const bad of [field([0,NaN,.5,1]),field([0,Infinity,.5,1]),field([0,.5]),field([0,.25,.5,1],{nx:3})]){
  const button={},messages=[];let geometryCalls=0,downloads=0;
  runInNewContext(validator[0]+'\n'+handler[0],{$:()=>button,mesh:{},exportField:bad,geometryFor:()=>{geometryCalls++;throw Error('unexpected geometry')},download:()=>{downloads++},status:m=>messages.push(m)});
  button.onclick();
  assert.equal(geometryCalls,0);assert.equal(downloads,0);
  assert.equal(messages.length,1);assert.match(messages[0],/^Ошибка STL: CNC:/);
 }
});

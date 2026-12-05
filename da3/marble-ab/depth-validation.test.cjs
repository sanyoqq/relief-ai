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
 for(const bad of [field([0,NaN,.5,1]),field([0,Infinity,.5,1]),field([0,.5]),field([0,.25,.5,1],{nx:3}),field([0,,.5,1]),field(undefined,{W:0}),field(undefined,{D:Infinity})]){
  const button={},messages=[];let geometryCalls=0,downloads=0;
  runInNewContext(validator[0]+'\n'+handler[0],{$:()=>button,mesh:{},exportField:bad,geometryFor:()=>{geometryCalls++;throw Error('unexpected geometry')},download:()=>{downloads++},status:m=>messages.push(m)});
  button.onclick();
  assert.equal(geometryCalls,0);assert.equal(downloads,0);
  assert.equal(messages.length,1);assert.match(messages[0],/^Ошибка STL: CNC:/);
 }
});

test('PNG export rejects invalid fields and saves valid 16-bit map',async()=>{
 const validator=html.match(/^function validateReliefField\([\s\S]*?^\}/m);
 const chunk=html.match(/function pngChunk\(type,bytes\)\{[^\n]+/);
 const png=html.match(/^async function png16\(field\)\{[^\n]+/m);
 const bind=html.match(/^function bindDepthExport\([^\n]+/m);
 assert.ok(validator && chunk && png && bind);
 const {png16,bindDepthExport}=runInNewContext([validator[0],chunk[0],png[0],bind[0],'({png16,bindDepthExport})'].join('\n'),{Blob,Response,CompressionStream,clamp:v=>Math.max(0,Math.min(1,v))});
 for(const bad of [field([0,NaN,.5,1]),field([0,Infinity,.5,1]),field([0,.5]),field([0,.25,.5,1],{nx:3}),field([0,,.5,1]),field(undefined,{W:0}),field(undefined,{D:Infinity})]){
  const button={setAttribute(){},removeAttribute(){}},messages=[],saved=[];
  bindDepthExport(button,()=>bad,()=> 'A',png16,(...args)=>saved.push(args),m=>messages.push(m));
  await button.onclick();
  assert.equal(saved.length,0);assert.equal(messages.length,1);assert.match(messages[0],/^Ошибка PNG 16 бит: CNC:/);
 }
 const good=field(),button={setAttribute(){},removeAttribute(){}},saved=[];
 bindDepthExport(button,()=>good,()=> 'A',png16,(...args)=>saved.push(args),m=>assert.fail(m));
 await button.onclick();
 assert.equal(saved.length,1);assert.equal(saved[0][1],'depth-marble-A-16bit.png');
 const bytes=Buffer.from(await saved[0][0].arrayBuffer());
 assert.equal(bytes.readUInt32BE(16),2);assert.equal(bytes.readUInt32BE(20),2);assert.equal(bytes[24],16);assert.equal(bytes[25],0);
 const raw=require('node:zlib').inflateSync(bytes.subarray(41,41+bytes.readUInt32BE(33)));
 assert.deepEqual([...raw],[0,0,0,64,0,0,128,0,255,255]);
});

 test('PNG export ignores stale A/B results and duplicate taps',async()=>{
 const source=html.match(/^function bindDepthExport\([^\n]+/m);
 assert.ok(source);
 const bind=runInNewContext(source[0]+'\nbindDepthExport');
 await (async(bind,check)=>{for(const mode of ['key','field','duplicate']){let field={},key='A',resolve,calls=0,saved=[],messages=[],busy=false;const button={setAttribute(){busy=true},removeAttribute(){busy=false}};bind(button,()=>field,()=>key,()=>{calls++;return new Promise(r=>resolve=r)},(...a)=>saved.push(a),m=>messages.push(m));const first=button.onclick();await button.onclick();check(calls,1);check(busy,true);if(mode==='key')key='B';if(mode==='field')field={};resolve('png');await first;check(saved.length,mode==='duplicate'?1:0);check(messages.length,0);check(busy,false);}})(bind,assert.equal);
});


test('binary STL rejects corrupt exporter output before download',()=>{
 const source=html.match(/^function validateBinarySTL[^\n]+/m);
 assert.ok(source);
 const validate=runInNewContext(source[0]+'\nvalidateBinarySTL');
 const make=()=>{const b=new ArrayBuffer(134),v=new DataView(b);v.setUint32(80,1,true);v.setFloat32(108,1,true);v.setFloat32(124,1,true);return b;};
 assert.equal(validate(make(),1),1);
 assert.throws(()=>validate(make(),2),/число треугольников/);
 assert.throws(()=>validate(make().slice(0,133),1),/число треугольников/);
 const bad=make();new DataView(bad).setFloat32(108,Infinity,true);
 assert.throws(()=>validate(bad,1),/координата/);
 const flat=make();new DataView(flat).setFloat32(108,0,true);
 assert.throws(()=>validate(flat,1),/вырожденный/);
});

test('STL click rejects corrupt binary and disposes temporary geometry',()=>{
 const validator=html.match(/^function validateReliefField\([\s\S]*?^\}/m);
 const handler=html.match(/^\$\('save'\)\.onclick=[^\n]+/m);
 const binary=html.match(/^function validateBinarySTL[^\n]+/m);
 assert.ok(validator && handler && binary);
 for(const mode of ['truncated','throw','valid']){
  const button={},messages=[],saved=[];let disposed=0;
  const data=new ArrayBuffer(84+50*14),v=new DataView(data);v.setUint32(80,14,true);
  for(let i=0;i<14;i++){v.setFloat32(84+50*i+24,1,true);v.setFloat32(84+50*i+40,1,true);}
  runInNewContext([validator[0],binary[0],handler[0]].join('\n'),{$:()=>button,mesh:{},exportField:field(),geometryFor:()=>({dispose(){disposed++}}),STLExporter:class{parse(){if(mode==='throw')throw Error('export failure');return mode==='truncated'?data.slice(0,83):data}},T:{Mesh:class{}},Blob,abActive:'B',download:(...args)=>saved.push(args),status:m=>messages.push(m)});
  button.onclick();assert.equal(disposed,1);assert.equal(saved.length,mode==='valid'?1:0);assert.equal(messages.length,mode==='valid'?0:1);
  if(mode==='valid')assert.equal(saved[0][1],'relief-marble-B.stl');else assert.match(messages[0],/^Ошибка STL:/);
 }
});

// Run: node --test da3/marble-ab/depth-export.test.cjs
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const source=fs.readFileSync(path.join(__dirname,'index.html'),'utf8');
const line=source.split('\n').find(x=>x.startsWith('function bindDepthExport('));
assert.ok(line,'export handler missing');
const bind=Function(line+';return bindDepthExport')();
for(const mode of ['success','switch','error','stale-error']){
 test(mode,async()=>{
  let field={},key='A',saved=[],errors=[],attrs=new Map(),resolve,reject,calls=0;
  const b={setAttribute:(k,v)=>attrs.set(k,v),removeAttribute:k=>attrs.delete(k)};
  bind(b,()=>field,()=>key,()=>{calls++;return new Promise((a,z)=>{resolve=a;reject=z})},(...a)=>saved.push(a),e=>errors.push(e));
  const p=b.onclick();await b.onclick();
  assert.equal(calls,1);assert.equal(attrs.get('aria-busy'),'true');
  if(mode.includes('stale')||mode==='switch')key='B';
  if(mode.includes('error'))reject(Error('test'));else resolve('blob');
  await p;
  assert.equal(attrs.size,0);
  assert.equal(saved.length,mode==='success'?1:0);
  assert.equal(errors.length,mode==='error'?1:0);
  if(saved.length)assert.equal(saved[0][1],'depth-marble-A-16bit.png');
 });
}

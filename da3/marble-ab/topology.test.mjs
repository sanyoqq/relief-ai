import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
function validateClosedIndex(idx,vertexCount){
 if(idx.length%3)throw Error('STL: invalid index length');
 const edges=new Map();
 for(let i=0;i<idx.length;i+=3){
  for(let j=0;j<3;j++){
   const a=idx[i+j],b=idx[i+(j+1)%3];
   if(!Number.isInteger(a)||!Number.isInteger(b)||a<0||b<0||a>=vertexCount||b>=vertexCount||a===b)throw Error('STL: invalid edge');
   const key=Math.min(a,b)*vertexCount+Math.max(a,b), sign=a<b?1:-1;
   const old=edges.get(key)||0;
   if(old===3||old===sign)throw Error('STL: inconsistent or non-manifold edge');
   edges.set(key,old===-sign?3:sign);
  }
 }
 for(const v of edges.values())if(v!==3)throw Error('STL: open edge');
 return true;
}
const html=readFileSync(new URL('./index.html',import.meta.url),'utf8');
const source=html.slice(html.indexOf('function geometryFor('),html.indexOf('function makeMesh('));
const T={BufferGeometry:class{setAttribute(k,v){this[k]=v}setIndex(v){this.index=v}computeVertexNormals(){}},BufferAttribute:class{constructor(array){this.array=array}}};
const geometryFor=vm.runInNewContext(source+'\ngeometryFor',{T});
for(const [nx,ny] of [[2,2],[3,5],[16,9]]){const g=geometryFor(Float32Array.from({length:nx*ny},(_,i)=>(i%7)/7),150,90,3,14,nx,ny);const idx=g.index.array,n=g.position.array.length/3;assert.equal(validateClosedIndex(idx,n),true);assert.throws(()=>validateClosedIndex(idx.slice(3),n));const flipped=idx.slice();[flipped[0],flipped[1]]=[flipped[1],flipped[0]];assert.throws(()=>validateClosedIndex(flipped,n));assert.throws(()=>validateClosedIndex([...idx,...idx.slice(0,3)],n));}
console.log('12 topology checks passed');

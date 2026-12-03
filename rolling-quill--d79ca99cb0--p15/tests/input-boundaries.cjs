const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const cp=require('node:child_process');
const Q=require('../core.js');
const v=[[0,0],[8,0],[10,7],[3,12],[-3,4]];
const d={version:1,title:'<wheel & ink>',vertices:v,pens:[{at:v[1],ink:'#5c3033'},{at:[-95,92],ink:'#224433'}],cycles:1};
const m=Q.compile(d);
assert.equal((Q.trace(m,d.pens[0]).d.match(/ A /g)||[]).length,4);
assert.equal((Q.trace(m,d.pens[1]).d.match(/ A /g)||[]).length,5);
assert.match(Q.svg(m),/&lt;wheel &amp; ink&gt;/);
const star=Array.from({length:5},(_,i)=>[Math.cos(i*4*Math.PI/5)*8,Math.sin(i*4*Math.PI/5)*8]);
const bad=[
  {...d,vertices:star},{...d,vertices:[...v].reverse()},{...d,vertices:[[0,0],[1e-3,0],[2,4]]},
  {...d,cycles:1.2},{...d,cycles:7},{...d,pens:[]},{...d,pens:new Array(9).fill(d.pens[0])},
  {...d,pens:[{at:[Infinity,1],ink:'#333333'}]},{...d,pens:[{at:['1',0],ink:'#445566'}]},
  {...d,pens:[{at:[1,0],ink:'red'}]},{...d,pens:[{at:[101,0],ink:'#445566'}]},
  {...d,title:'  '},{...d,version:2}
];
bad.forEach(s=>assert.throws(()=>Q.compile(s)));
const temp=fs.mkdtempSync(path.join(os.tmpdir(),'quill-input-'));
try{
  const f=path.join(temp,'shape.json'),cli=path.join(__dirname,'..','render.cjs');
  fs.writeFileSync(f,JSON.stringify(d));
  function run(){
    const outFile=path.join(temp,'out.svg'),errorFile=path.join(temp,'err.txt');
    const out=fs.openSync(outFile,'w'),err=fs.openSync(errorFile,'w');
    let command;
    try{command=cp.spawnSync(process.execPath,[cli,f],{stdio:['ignore',out,err]});}
    finally{fs.closeSync(out);fs.closeSync(err);}
    if(command.error)throw command.error;
    return {status:command.status,output:fs.readFileSync(outFile,'utf8')};
  }
  const command=run();
  assert.equal(command.status,0);assert.equal(command.output,Q.svg(m));
  fs.writeFileSync(f,JSON.stringify(bad[0]));
  const failure=run();
  assert.equal(failure.status,1);assert.equal(failure.output,'');
}finally{fs.rmSync(temp,{recursive:true,force:true});}
console.log('13 invalid documents rejected, including pentagram and reversed winding. Vertex pen holds at pivot for one turn segment; remote pen produces all 5 arcs. Escaped XML title and CLI exit/output checked.');

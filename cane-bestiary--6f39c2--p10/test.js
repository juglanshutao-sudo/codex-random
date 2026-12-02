'use strict';
const assert=require('node:assert/strict'), fs=require('node:fs'), cp=require('node:child_process'), os=require('node:os'), path=require('node:path'), t=require('node:test');
const {validate,sample,plate,lineage}=require('./engine');
const fixture=name=>JSON.parse(fs.readFileSync(path.join(__dirname,'recipes',name+'.json')));
const c=(ref,x,y,sx,sy,angle=0)=>({ref,x,y,sx,sy,angle});
function small(){
 const n=(fill,children=[])=>({label:fill,fill,children});
 const r=fixture('owl');r.stages=['core','shell'];r.root='shell';
 r.nodes={core:n('#ff4400'),last:n('#001122'),shell:n('#eeeeee',[c('core',.3,0,.36,.12,90),c('last',.3,0,.08,.08)])};
 return r;
}
t('inverse transform, topmost child and clipping against hand-evaluated points',()=>{
 const r=validate(small());
 for(const [x,y,color] of [[.3,0,'#001122'],[.3,.23,'#ff4400'],[.52,0,'#eeeeee'],[1,0,'#eeeeee'],[1.001,0,null]]) assert.equal(sample(r,r.root,x,y),color);
 r.nodes.core.points=[[0,-1],[1,1],[-1,1]];
 assert.equal(sample(r,'core',0,-1),'#ff4400');
 assert.equal(sample(r,'core',.9,-.8),null);
 r.nodes.shell.children[0]=c('core',.9,0,1,1);
 assert.equal(sample(r,'shell',1.01,.8),null);
});
t('360 degree periodicity and lateral reflection',()=>{
 const r=small();r.nodes.core.points=[[0,-1],[1,1],[0,1]];
 const e=r.nodes.shell.children[0];e.angle=0;
 assert.equal(sample(r,'shell',.4,.05),'#ff4400');
 e.sx=-e.sx;assert.equal(sample(r,'shell',.4,.05),'#eeeeee');
 const a=Array.from({length:25},(_,i)=>sample(r,'shell',.04*i-.4,.03));e.angle=360;
 assert.deepEqual(a,Array.from({length:25},(_,i)=>sample(r,'shell',.04*i-.4,.03)));
});
t('all three plates render, preserve JSON and escape titles',()=>{
 for(const name of ['owl','moth','ray']){
   const r=fixture(name), svg=plate(r);assert.ok(svg.includes('transverse'.toUpperCase()));assert.equal(plate(JSON.parse(JSON.stringify(r))),svg);
   assert.ok(lineage(r).includes(r.nodes.pupil.label));r.nodes.pupil.fill='#cc7700';assert.notEqual(plate(r),svg);
 }
 const r=small();r.title='<script>';assert.ok(!plate(r).includes('<script>'));
});
t('reject invalid DAG and resource bounds',()=>{
 for(const mutate of [r=>r.nodes.core.children.push(c('shell',0,0,1,1)),r=>r.nodes.core.children.push(c('stale',0,0,1,1)),r=>r.nodes.core.fill='url(bad)',r=>r.nodes.shell.children[0].sx=0,r=>r.layout[0].r=221,r=>r.stages=['toString'],r=>r.nodes.core.points=[[0,0],[1,1],[0,3]],r=>r.nodes.core.children=[c('last',0,0,'1',1)]]){const r=small();mutate(r);assert.throws(()=>validate(r));}
 const r=small();let last='last';for(let i=0;i<5;i++){const id='gen'+i;r.nodes[id]={label:id,fill:'#445566',children:Array(15).fill(c(last,0,0,1,1))};last=id;}assert.throws(()=>validate(r),/预算/);
});
t('CLI fails before writing malformed input; valid output agrees with library',()=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'cane-test-'));try{
 const output=path.join(dir,'result.svg'), run=(...args)=>cp.spawnSync(process.execPath,[path.join(__dirname,'render.js'),...args],{encoding:'utf8'});
 assert.equal(run(path.join(__dirname,'recipes','moth.json'),'plate',output).status,0);assert.equal(fs.readFileSync(output,'utf8'),plate(fixture('moth')));
 const prev=fs.readFileSync(output,'utf8'), broken=path.join(dir,'bad.json');fs.writeFileSync(broken,'{');assert.notEqual(run(broken,'plate',output).status,0);assert.equal(fs.readFileSync(output,'utf8'),prev);
 }finally{fs.rmSync(dir,{recursive:true,force:true});}
});
t('lineage follows ancestry to the root; SVG clip and source IDs are disjoint',()=>{
  const r=small();
  r.nodes.core_clip=r.nodes.core;delete r.nodes.core;
  r.nodes.shell.children[0].ref='core_clip';
  r.nodes.core=r.nodes.shell;r.root='core';r.stages=['core_clip','core'];
  const svg=plate(r), ids=[...svg.matchAll(/ id="([^"]+)"/g)].map(m=>m[1]);
  assert.equal(ids.length,new Set(ids).size);
  const original=fixture('owl');original.stages=['pupil','cane'];assert.doesNotThrow(()=>validate(original));
  r.stages=['last','core_clip','core'];assert.throws(()=>validate(r),/谱系/);
  r.stages=['core_clip'];assert.throws(()=>validate(r),/谱系/);
});
t('locating a mark returns the upper slice, clipped path, and exact packing slot',()=>{
  const r=small(),l=r.layout[0],copy={...l,angle:0};
  r.layout=[copy,copy];
  const at=(x,y)=>require('./engine').locate(r,l.x+x*l.r,l.y+y*l.r);
  assert.deepEqual(at(.3,0),{index:1,branch:[{id:'shell',child:1},{id:'last',child:null}]});
  assert.deepEqual(at(.3,.23),{index:1,branch:[{id:'shell',child:0},{id:'core',child:null}]});
  assert.equal(at(1.3,.4),null);
});

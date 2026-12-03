const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const path=require('node:path');
const rules=require('../src/engine.js');
const root=path.join(__dirname,'..');
const levels=vm.runInNewContext(fs.readFileSync(path.join(root,'src/levels.js'),'utf8')+'; LEVELS');
const sample=JSON.parse(fs.readFileSync(path.join(root,'evidence/v0-search.json')));
const toPlain=a=>JSON.parse(JSON.stringify(a));
const campaign={format:'last-piano-turn/1',acts:sample.map(x=>x.moves),ended:true};
assert.deepEqual(rules.readRecord(levels,campaign),campaign);
for(const l of levels)assert.equal(rules.won(l.goal.slice().reverse(),l),false);
for(const [patch,pattern] of [
 [{acts:[['L','L']]},/障碍/],
 [{acts:[['toString']]},/未知/],
 [{acts:[[['R']]]},/未知/],
 [{acts:[[]],ended:true},/尚未/],
 [{acts:[[],[]],ended:false},/尚未/],
 [{acts:[],ended:false},/幕数/],
 [{acts:[[...campaign.acts[0],'L']],ended:false},/多余/]
])assert.throws(()=>rules.readRecord(levels,{...campaign,...patch}),pattern);
if(process.argv[2]==='edges'){
 const edges=[];
 for(const l of levels){
  const e={};
  for(let y=0;y<l.rows.length;y++)for(let x=0;x<l.rows[0].length;x++)
   for(const [dx,dy] of [[0,1],[0,-1],[1,0],[-1,0]]){
    if(l.rows[y][x]!=='.'||l.rows[y+dy]?.[x+dx]!=='.')continue;
    const s=[[x,y],[x+dx,y+dy]],key=s.flat().join(',');
    e[key]={};
    for(const a of rules.actions){
     const {next,blocked}=rules.probe(l,s,a);
     if(!blocked.length)e[key][a]=toPlain(next).flat().join(',');
    }
   }
  edges.push(e);
 }
 process.stdout.write(JSON.stringify(edges));
}else console.log('Five complete replays accepted. Swapped endpoints and seven malformed or obstructed records tested.');

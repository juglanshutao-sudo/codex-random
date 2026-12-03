/* node editions.js [recipe.json] [output-directory] */
'use strict';
const fs=require('node:fs'), path=require('node:path');
const print=require('./print.js'),{catalog}=require('./art.js');
const target=path.resolve(process.argv[3]||'plates');
const recipes=process.argv[2]?[print.validate(JSON.parse(fs.readFileSync(process.argv[2],'utf8')))]:catalog.map(a=>({...print.defaults,moth:a.id}));
fs.mkdirSync(target,{recursive:true});
for(const r of recipes){
  const modeList=process.argv[2]||r.moth==='luna'?['proof','pinA','pinB','triptych']:['proof'];
  const lines=print.paths(r);
  for(const stage of modeList){
    const data=stage==='triptych'?print.triptych(r):print.plate(r,stage,{lines});
    fs.writeFileSync(path.join(target,r.moth+'-'+stage+'.svg'),data+'\n');
  }
  fs.writeFileSync(path.join(target,r.moth+'-recipe.json'),JSON.stringify(r,null,2)+'\n');
  console.log(r.moth,lines.map(l=>l.holes.length).reduce((a,b)=>a+b),modeList.join(', '));
}

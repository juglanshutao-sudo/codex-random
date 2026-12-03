const fs=require('node:fs'),path=require('node:path');
const Q=require('../core.js'),presets=require('../presets.js');
const stems=['intertidal','folded-heron','red-echo','reed-bank'];
for (const [i,doc] of presets.entries()) {
  const dest=path.join(__dirname,'..','examples',stems[i]),m=Q.compile(doc);
  fs.writeFileSync(dest+'.quill.json',JSON.stringify(doc,null,2)+'\n');
  fs.writeFileSync(dest+'.svg',Q.svg(m));
  console.log(stems[i]+': '+m.events.length+' contacts, '+doc.pens.length+' pen paths');
}

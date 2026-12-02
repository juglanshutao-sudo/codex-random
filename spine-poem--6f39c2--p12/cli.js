"use strict";
const fs = require("node:fs");
const { parseArgs } = require("node:util");
const { prepare, compose, plain } = require("./engine");
const help = 'node cli.js SOURCE.txt SPINE [--rule 50|100|both] [--wings 0|1|2] [--anchor LINE:WORD:CHAR] [--json]\nUse - for standard input. Exit 1 for an incomplete poem, 2 for invalid input.';
function main(){
  const {values,positionals}=parseArgs({allowPositionals:true,options:{
    rule:{type:"string",default:"both"},wings:{type:"string",default:"1"},
    anchor:{type:"string"},json:{type:"boolean"}, help:{type:"boolean",short:"h"}
  }});
  if(values.help){ console.log(help); return; }
  if(positionals.length!==2) throw Error(help);
  if(!["50","100","both"].includes(values.rule)) throw Error("Use --rule 50, 100 or both.");
  if(!["0","1","2"].includes(values.wings)) throw Error("Use --wings 0, 1 or 2.");
  const [file,name]=positionals;
  const input=prepare(fs.readFileSync(file==="-"?0:file,"utf8"),name);
  const rules=values.rule==="both"?[50,100]:[Number(values.rule)];
  let pin=null;
  if(values.anchor!==undefined){
    if(!/^[1-9]\d*:[1-9]\d*:[1-9]\d*$/.test(values.anchor)) throw Error("Use --anchor LINE:WORD:CHAR, counting each from 1.");
    const [line,word,character]=values.anchor.split(":").map(Number);
    pin={line,word,character};
  }
  const poems=rules.map(r=>compose(input,r,Number(values.wings),pin));
  if(values.json) console.log(JSON.stringify({source:input.source,words:input.words,poems},null,2));
  else console.log(poems.map(p=>p.name+"  /  "+p.rule+"%\n\n"+plain(p)).join("\n\n"));
  if(poems.some(p=>!p.lines)) process.exitCode=1;
}
try {main();} catch(error){console.error(error.message);process.exitCode=2;}

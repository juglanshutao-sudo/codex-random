"use strict";
const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto");
const {atlas,Diagnostic}=require("./compiler.js");
if(process.argv.length!==4){
  console.error("Usage: node print.js source.blz roll.svg");
  process.exitCode=2;
} else {
  const [input,output]=process.argv.slice(2);
  let tmp;
  try {
    if(path.resolve(input)===path.resolve(output))throw new Error("Select different input and output files.");
    const svg=atlas(fs.readFileSync(input,"utf8"));
    tmp=path.join(path.dirname(output),".blazon-"+crypto.randomUUID());
    fs.writeFileSync(tmp,svg,{flag:"wx"});
    fs.renameSync(tmp,output);
  } catch(e){
    const where=e instanceof Diagnostic?`${input}:${e.line}:${e.column}: `:"";
    console.error(where+e.message);process.exitCode=1;
  } finally {if(tmp&&fs.existsSync(tmp))fs.unlinkSync(tmp);}
}

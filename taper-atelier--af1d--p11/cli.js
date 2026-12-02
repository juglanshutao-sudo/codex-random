#!/usr/bin/env node
"use strict";
const fs=require("node:fs"), path=require("node:path");
const {develop,sheet,gaugeSheet,schedule,printBook}=require("./pattern");
function main(args) {
  if(args.length!==2) throw Error("Usage: node cli.js PROFILE.json NEW_OUTPUT_DIRECTORY");
  const [source,destination]=args, out=path.resolve(destination);
  const result=develop(JSON.parse(fs.readFileSync(source,"utf8")));
  if(fs.existsSync(out)) throw Error("Choose a new output directory.");
  fs.mkdirSync(path.dirname(out),{recursive:true});
  const tmp=fs.mkdtempSync(path.join(path.dirname(out),".taper-"));
  try {
    fs.writeFileSync(path.join(tmp,"profile.json"),JSON.stringify(result.profile,null,2)+"\n");
    result.bands.forEach((_,i)=>fs.writeFileSync(path.join(tmp,"band-"+(i+1)+".svg"),sheet(result,i)));
    fs.writeFileSync(path.join(tmp,"fit-gauges.svg"),gaugeSheet(result));
    fs.writeFileSync(path.join(tmp,"assembly.md"),schedule(result));
    fs.writeFileSync(path.join(tmp,"print.html"),printBook(result));
    fs.renameSync(tmp,out);
  } catch(err) {fs.rmSync(tmp,{recursive:true,force:true});throw err;}
  console.log(result.bands.length+" band templates, "+result.copies+" copies each. Open "+path.join(out,"print.html"));
}
module.exports = main;
if (require.main === module) {
  try {main(process.argv.slice(2));} catch(err) {console.error(err.message);process.exitCode=1;}
}

#!/usr/bin/env node
"use strict";
const fs = require("node:fs");
const readline = require("node:readline");
const E = require("./engine.js");
const C = require("./console.js");
const cases = require("./cases.js");

function main(argv) {
  const flags = new Map();
  const withValue = new Set(["--case","--scene","--csv","--config","--replay"]);
  for (let i=0;i<argv.length;i++) {
    const flag=argv[i];
    if (flags.has(flag)) throw new Error("Repeated option "+flag);
    if (["--help","--demo"].includes(flag)) flags.set(flag,true);
    else if (withValue.has(flag) && argv[i+1] && !argv[i+1].startsWith("--")) flags.set(flag,argv[++i]);
    else throw new Error("Unknown option or missing value: "+flag);
  }
  if(flags.has("--help")) {
    console.log("node cli.js [--case "+Object.keys(cases).join("|")+" | --scene FILE | --csv FILE --config FILE | --replay FILE | --demo]");
    console.log(C.help+"\nsave FILE  保存实验场景、当前决定与改判对照    quit  离开");
    return;
  }
  if(["--case","--scene","--csv","--replay","--demo"].filter(k=>flags.has(k)).length>1)
    throw new Error("Select one input source");
  if(flags.has("--csv")!==flags.has("--config")) throw new Error("Use --csv and --config together");
  if(flags.has("--demo")) {
    const desk=C.session(cases.hold);
    console.log(desk.dispatch("status"));
    for(const cmd of ["auto fifo","points","rewind 14 fifo","wait","finish fifo","compare"]) {
      console.log("\n> "+cmd+"\n"+desk.dispatch(cmd));
    }
    return;
  }
  const read = path=>fs.readFileSync(path,"utf8");
  const json = path=>JSON.parse(read(path));
  let scene=cases[flags.get("--case")||"night-shift"];
  let record=null;
  if(flags.has("--scene")) scene=json(flags.get("--scene"));
  if(flags.has("--csv")) {
    const p=json(flags.get("--config"));
    scene=E.parseCSV(read(flags.get("--csv")),p.tapes,p.params,p.name);
  }
  if(flags.has("--replay")) {
    record=json(flags.get("--replay"));
    if(!record || typeof record!=="object") throw new Error("无法识别值班存档。");
  }
  if(!record && !scene) throw new Error("Unknown case. Use --help to list names.");
  const desk=C.session(scene,record);
  console.log("磁带库的夜班  /  help 查看操作，quit 离开\n"+desk.dispatch("status"));
  const tty=Boolean(process.stdin.isTTY && process.stdout.isTTY);
  const rl=readline.createInterface({input:process.stdin,output:process.stdout,terminal:tty});
  rl.setPrompt("spool> ");
  if(tty) rl.prompt();
  rl.on("line",line=>{
    const cmd=line.trim();
    if(cmd==="quit" || cmd==="exit") {rl.close();return;}
    try {
      if(cmd.startsWith("save ")) {
        const dest=cmd.slice(5).trim();
        fs.writeFileSync(dest,JSON.stringify(desk.save(),null,2)+"\n",{flag:"wx"});
        console.log("已保存 "+dest);
      } else console.log(desk.dispatch(cmd));
    } catch (err) {console.log("! "+err.message);}
    if(tty) rl.prompt();
  });
}
try {main(process.argv.slice(2));} catch (err) {console.error(err.message);process.exitCode=1;}

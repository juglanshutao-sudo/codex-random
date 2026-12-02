#!/usr/bin/env node
"use strict";
const fs = require("node:fs");
const readline = require("node:readline");
const Optics = require("./optics");
const plates = require("./levels");
const portName = p => String(p+1).padStart(2,"0");
const usage = `Portglass — probe a hidden mirror box
  node cli.cjs [1|2|3|4|--file chamber.json]
  node cli.cjs 1 < evidence/first-light.commands
Commands: board, probe PORT, trace PORT DIAGONALS, hint, guess DIAGONALS, next, help, quit
Number ports clockwise from the top left. Sockets are lettered in reading order.
Enter literal / and backslash characters on stdin (without quotes).
A guess needs a complete proof that all survivors behave identically.`;
let index = 0, spec;
function show(state) {
  const {model:{g}, draft} = state;
  const cellWidth = 4;
  function label(x,y) {
    const pos=y*g.w+x,i=g.sockets.indexOf(pos);
    return (i>=0 ? String.fromCharCode(65+i)+draft[i] : g.rows[y][x]).padStart(cellWidth);
  }
  console.log("     "+g.ports.slice(0,g.w).map((_,i)=>portName(i).padStart(cellWidth)).join(""));
  for(let y=0;y<g.h;y++)
    console.log(portName(g.ports.length-1-y)+"  |"+Array.from({length:g.w},(_,x)=>label(x,y)).join("")+" | "+portName(g.w+y));
  console.log("     "+Array.from({length:g.w},(_,x)=>portName(2*g.w+g.h-1-x).padStart(cellWidth)).join(""));
  console.log(state.survivors.length+" layouts; "+Optics.behaviorCount(state.survivors)+" exit patterns.");
}
async function main() {
  const args=process.argv.slice(2);
  if (args[0]==="--help" || args[0]==="-h") { console.log(usage);return; }
  if(args[0]==="--file" && args.length===2) {index=-1;spec=JSON.parse(fs.readFileSync(args[1],"utf8"));}
  else if (!args.length || (args.length===1 && /^[1-4]$/.test(args[0]))) {index=Number(args[0]||1)-1;spec=plates[index];}
  else throw new Error(usage);
  let state=Optics.start(spec);
  console.log(state.model.name+" · "+state.model.mode+" mode");show(state);
  const input=readline.createInterface({input:process.stdin,output:process.stdout,terminal:!!process.stdin.isTTY});
  if(process.stdin.isTTY)console.log("Type help for commands.");
  for await (const line of input) {
    const [cmd,...args]=line.trim().split(/\s+/);
    try {
      if (!cmd || cmd.startsWith("#")) continue;
      if(cmd==="quit" && !args.length) break;
      if(cmd==="help" && !args.length) console.log(usage);
      else if(cmd==="board" && !args.length) show(state);
      else if(cmd==="hint" && !args.length) {
        const best=Optics.rankings(state.survivors)[0];
        console.log(best ? "Try "+portName(best.port)+"; at worst "+best.worst+" layouts across "+best.buckets.length+" exits." :
          state.survivors.length===1?"A unique layout remains.":"Optical ambiguity: "+state.survivors.length+" layouts share all port responses.");
      }
      else if(cmd==="probe" && args.length===1) {
        if (!/^\d+$/.test(args[0])) throw new Error("Port must be an integer.");
        const p=Optics.probe(state,Number(args[0])-1);
        console.log(portName(p.port)+" ↔ "+portName(p.exit)+(p.repeated?" (repeat)":"")+"; "+state.survivors.length+" left.");
      }
      else if(cmd==="trace" && args.length===2) {
        const port=Number(args[0])-1;
        const observation=state.log.find(row=>row.port===port || row.exit===port);
        if (!observation) throw new Error("Probe this port first to record its exit.");
        const result=Optics.hypothesis(state.model.g,args[1],port);
        const recorded=port===observation.port ? observation.exit : observation.port;
        console.log("Hypothesis "+portName(port)+" → "+portName(result.exit)+"; recorded "+
          portName(recorded)+". Cells (row,column): "+result.steps.map(s=>"("+[s.y+1,s.x+1].join(",")+")").join(" → ")+".");
      }
      else if(cmd==="guess" && args.length===1) {
        const result=Optics.guess(state,args[0]);
        console.log(({conflict:"Conflict with recorded pair "+portName(result.port)+" ↔ "+portName(result.exit)+".",open:"Consistent with readings; another exit pattern survives.",ambiguous:"Optical ambiguity prevents an exact proof.",exact:"Solved: unique layout.",equivalent:"Solved: equivalent layout accepted."})[result.kind]);
      } else if(cmd==="next" && !args.length) {
        if (!state.solved) throw new Error("Solve this chamber first.");
        if (index<0 || index>=plates.length-1) {console.log("End of this collection."); continue;}
        state=Optics.start(plates[++index]);console.log(state.model.name);show(state);
      } else throw new Error("Unknown command or argument count. Type help.");
    } catch(error) { console.log("Error: "+error.message); }
  }
}
main().catch(error=>{console.error(error.message);process.exitCode=1;});

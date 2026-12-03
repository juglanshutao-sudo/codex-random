"use strict";
const fs = require("node:fs");
const waveform = require("./waveform");
const {simulate} = require("./engine");
function main(args) {
  if (args.length === 1 && args[0] === "--help") {
    console.log("node trace.js FILE.json [--tick INTEGER | --json | --vcd ROW COL]"); return;
  }
  if (![1,2,3,4].includes(args.length) || (args.length===2 && args[1]!=="--json") ||
      (args.length===4 && (args[1]!=="--vcd" || !args.slice(2).every(x=>/^\d+$/.test(x)))) ||
      (args.length===3 && (args[1]!=="--tick" || !/^-?\d+$/.test(args[2])))) {
    throw Error("用法：node trace.js FILE.json [--tick INTEGER | --json | --vcd ROW COL]");
  }
  const input = JSON.parse(fs.readFileSync(args[0],"utf8"));
  const r = simulate(input.config ?? input);
  if(args[1] === "--vcd"){process.stdout.write(waveform(r,Number(args[2]),Number(args[3])));return;}
  if (args[1] === "--json") {console.log(JSON.stringify(r,null,2)); return;}
  const t = args[1] === "--tick" ? Number(args[2]) : r.firstCross?.t ?? r.firstDeviation?.t ?? r.end;
  if (t<r.start || t>r.end) throw Error("有效拍范围 "+r.start+"…"+r.end);
  console.log("t="+t+" / ["+r.start+", "+r.end+"]");
  r.frames[t-r.start].cells.forEach((row,i) => row.forEach((c,j) => {
    const a = c.a ? "A["+c.a.i+","+c.a.k+"]="+c.a.value : "∅";
    const b = c.b ? "B["+c.b.k+","+c.b.j+"]="+c.b.value : "∅";
    console.log("PE["+i+","+j+"]",a,b,c.kind,"acc="+c.before+"→"+c.acc);
  }));
  for (const key of ["actual","expected","firstDeviation","firstCross","missing","masked"]) {
    console.log(key,JSON.stringify(r[key]));
  }
}
try {main(process.argv.slice(2));} catch (error) {console.error(error.message); process.exitCode=2;}

"use strict";
const fs = require("node:fs");
const {parseGerber,inspect,DEFAULTS}=require("./geometry.js");
const usage="node check.js FILE [--thickness 0.08,0.10,0.12] [--area 0.66] [--aspect 1.5] [--web 0.12]";
if (process.argv[2]==="--help") { console.log(usage); process.exit(0); }
try {
  const [file,...args]=process.argv.slice(2);
  if (!file || args.length%2) throw new Error(usage);
  const options={...DEFAULTS};
  for (let i=0;i<args.length;i+=2) {
    const [key,value]=args.slice(i,i+2);
    if (!value.trim()) throw new Error(usage);
    if (key==="--thickness") options.thicknesses=value.split(",").map(Number);
    else if (["--area","--aspect","--web"].includes(key)) options[key.slice(2)]=Number(value);
    else throw new Error(usage);
  }
  const report=inspect(parseGerber(fs.readFileSync(file,"utf8")),options);
  console.log(JSON.stringify(report,null,2));
  process.exitCode=report.scenarios.some(s=>s.count) ? 1 : 0;
} catch(e) { console.error(e.message); process.exitCode=2; }

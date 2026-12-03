"use strict";
const fs=require("node:fs"), path=require("node:path");
const {validate,fit,compare,readCsv,residualCsv}=require("./fit.js");
function json(file) { return JSON.parse(fs.readFileSync(file,"utf8")); }
try {
  const [cmd,...args]=process.argv.slice(2);
  let work, out;
  if (cmd==="import" && [3,4].includes(args.length)) {
    const [meta,csv,dest,p="50"]=args;
    const run={...json(meta),readings:readCsv(fs.readFileSync(csv,"utf8"))};
    work={format:"pressure-fit/1",referencePa:Number(p),runs:[run]}; out=dest;
  } else if (cmd==="open" && args.length===2) {work=json(args[0]); out=args[1];}
  else throw new Error("node cli.js import META.json READINGS.csv OUT_DIR [Pa] | open WORKSPACE.json OUT_DIR");
  validate(work);
  const reports=work.runs.map(r=>fit(r,work.referencePa));
  const summary={referencePa:work.referencePa,runs:reports.map(({rows,...s},i)=>({name:work.runs[i].name,...s})),comparison:compare(work.runs,work.referencePa)};
  const outputs={"workspace.json":JSON.stringify(work,null,2)+"\n","summary.json":JSON.stringify(summary,null,2)+"\n"};
  reports.forEach((report,i)=>{outputs["residuals-"+(i+1)+".csv"]=residualCsv(report);});
  const publish=require("node:child_process").spawnSync("python3",[path.join(__dirname,"export_files.py"),out],
    {input:JSON.stringify(outputs),encoding:"utf8"});
  if (publish.error) throw publish.error;
  if (publish.status!==0) throw new Error(publish.stderr.trim() || "导出中断，可重试");
  process.stdout.write(JSON.stringify(summary,null,2)+"\n");
} catch(e) { console.error("pressure-fit: "+e.message); process.exitCode=1; }

"use strict";
// Print one deterministic sensitivity report; the original workspace is only read.
const {sensitivity,validate}=require("./fit.js");
const fs=require("node:fs");
try {
  const args=process.argv.slice(2);
  if(args.length!==6) throw new Error("node study.js WORKSPACE.json RUN_1_BASED REF_PA MIN_NET_PA PRESSURE_STEP_PA FLOW_STEP");
  const [file,ordinal,ref,minNetPa,pressureStepPa,flowStep]=args;
  if(args.slice(1).some(v=>!v.trim())) throw new Error("情景参数不能为空");
  const book=validate(JSON.parse(fs.readFileSync(file,"utf8")));
  const run=book.runs[Number(ordinal)-1];
  if(!run) throw new Error("需要有效场次编号");
  const analysis=sensitivity(run,Number(ref),{minNetPa:Number(minNetPa),pressureStepPa:Number(pressureStepPa),flowStep:Number(flowStep)});
  console.log(JSON.stringify({format:"pressure-fit-sensitivity/1",run,analysis},null,2));
} catch (e) { console.error(e.message);process.exitCode=1; }

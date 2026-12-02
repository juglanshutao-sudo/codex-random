#!/usr/bin/env node
"use strict";
const fs = require("node:fs");
const planner = require("./planner");
const marks = require("./marks");
const proof = require("./proof");
try {
  const [source, format="json"] = process.argv.slice(2);
  if (!source || !["json","svg","checked-svg"].includes(format) || process.argv.length>4)
    throw Error("Usage: node cut.js job.json [json|svg|checked-svg]");
  const job = JSON.parse(fs.readFileSync(source,"utf8"));
  const plan = planner.solve(job);
  if(job.chalkStarts!==undefined) plan.chalkCheck=marks.check(job,job.chalkStarts,planner);
  if(format==="checked-svg" && !plan.chalkCheck) throw Error("This job has no chalkStarts to check.");
  if(format==="json") process.stdout.write(JSON.stringify(plan,null,2)+"\n");
  else process.stdout.write(proof.svg(job,format==="svg"?plan:plan.chalkCheck)+"\n");
  if (!plan.fit || (plan.chalkCheck && !plan.chalkCheck.ok)) process.exitCode = 2;
} catch(e) { console.error(e.message); process.exitCode=1; }

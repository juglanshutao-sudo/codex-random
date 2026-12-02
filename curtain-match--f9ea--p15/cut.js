#!/usr/bin/env node
"use strict";
const fs = require("node:fs");
const planner = require("./planner");
const proof = require("./proof");
try {
  const [source, format="json"] = process.argv.slice(2);
  if (!source || !["json","svg"].includes(format) || process.argv.length>4)
    throw Error("Usage: node cut.js job.json [json|svg]");
  const job = JSON.parse(fs.readFileSync(source,"utf8"));
  const plan = planner.solve(job);
  process.stdout.write(format === "svg" ? proof.svg(job,plan)+"\n" : JSON.stringify(plan,null,2)+"\n");
  if (!plan.fit) process.exitCode = 2;
} catch(e) { console.error(e.message); process.exitCode=1; }

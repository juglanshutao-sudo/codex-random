#!/usr/bin/env node
"use strict";
const {cases,judge}=require("./src/model");
const [name,level,guess]=process.argv.slice(2);
try{
  if(!Object.hasOwn(cases,name))throw Error("用法：node solve.js harbour|compass 1|2 [LR|RL|D|U]");
  const tests=judge(cases[name],Number(level));
  if(guess&&!cases[name].histories.includes(guess))throw Error("候选折史无效");
  console.log(JSON.stringify({case:name,stage:Number(level),compatible:tests.filter(t=>!t.firstConflict).map(t=>t.history),inspections:guess?tests.filter(t=>t.history===guess):tests},null,2));
}catch(e){console.error(e.message);process.exitCode=2;}

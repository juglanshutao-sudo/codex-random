"use strict";
const fs = require("node:fs");
const {parse, enumerate, inspect} = require("./engine.js");
try {
  const args = process.argv.slice(2);
  if (args.length < 1 || !["solve","inspect"].includes(args[0]) || args.length !== (args[0] === "solve" ? 2 : 3)) {
    throw Error('用法：node cli.js solve <文件|-> 或 node cli.js inspect <文件|-> "a,b"；空候选传 ""。');
  }
  const program = parse(fs.readFileSync(args[1] === "-" ? 0 : args[1], "utf8"));
  const result = args[0] === "solve" ? enumerate(program) :
    inspect(program, args[2].trim() ? args[2].split(",").map(x => x.trim()) : []);
  console.log(JSON.stringify(result, null, 2));
} catch (error) {
  console.error(JSON.stringify({error:error.message})); process.exitCode = 2;
}

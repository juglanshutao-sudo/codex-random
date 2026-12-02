"use strict";
const fs = require("node:fs");
const {parseMatrix, study} = require("./model");
try {
  const [file, limit="20", target="0.8"] = process.argv.slice(2);
  if (!file) throw Error("Usage: node cli.js scores.csv [panel-limit] [target]");
  const result = study(parseMatrix(fs.readFileSync(file,"utf8")), Number(limit), Number(target));
  console.log(JSON.stringify(result,null,2));
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}

"use strict";
const fs=require("node:fs");
const {parseMatrix,sensitivity,sensitivityCSV}=require("./model");
try {
  const [file,limit="20",target=".8"]=process.argv.slice(2);
  if (!file) throw Error("Usage: node sensitivity.js scores.csv [panel-limit] [target]");
  const matrix=parseMatrix(fs.readFileSync(file,"utf8"));
  process.stdout.write(sensitivityCSV(sensitivity(matrix,Number(limit),Number(target))));
} catch(error) {
  console.error(error.message);
  process.exitCode=1;
}

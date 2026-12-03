"use strict";
const {fit} = require("./model.js");
try {
  if (process.argv.length !== 4) throw new Error('Usage: node cli.js "[12,5,3]" 100');
  const result = fit(JSON.parse(process.argv[2]), JSON.parse(process.argv[3]));
  process.stdout.write(JSON.stringify(result) + "\n");
} catch (error) {
  process.stderr.write(error.message + "\n");
  process.exitCode = 2;
}

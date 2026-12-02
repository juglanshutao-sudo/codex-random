import {readFileSync} from "node:fs";
import {run} from "./optics.mjs";

try {
  if (process.argv.length !== 3) throw new Error("Usage: node cli.mjs settings.json (use - for stdin)");
  const path = process.argv[2];
  const result = run(JSON.parse(readFileSync(path === "-" ? 0 : path, "utf8")));
  console.log(JSON.stringify(result, null, 2));
} catch (error) {
  console.error(error.message);
  process.exitCode = 2;
}

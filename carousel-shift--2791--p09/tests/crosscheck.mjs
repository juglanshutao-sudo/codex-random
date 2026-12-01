import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {shortest,replay,status} from "../engine.mjs";
const levels=JSON.parse(readFileSync(new URL("../levels.json",import.meta.url)));
const oracle=JSON.parse(readFileSync(0,"utf8"));
for(const l of levels){
  const ref=oracle[l.id], route=shortest(l);
  assert.equal(ref.minimum,route.length);
  assert.equal(status(l,replay(l,ref.route)),"won");
  console.log(l.id, "node optimum",route.length,route,"reference",ref.route,"frontier expansions",ref.expanded);
}

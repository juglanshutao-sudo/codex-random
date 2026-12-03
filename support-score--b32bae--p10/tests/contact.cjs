const assert = require("node:assert/strict");
const {compile, mirror} = require("../engine.js");
const base = {...require("../repertoire.js")[0], bars:1};
const step = (id,lane,at=0,dur=2,dir="F",kind="move") => ({id,lane,at,dur,dir,kind});
const cases={
  lone_forward:{...base, initial:"L", events:[step("a","LS")]},
  lone_close:{...base, initial:"L", events:[step("a","LS",0,2,"C")]},
  hold_still:{...base, initial:"L", events:[step("a","LS",0,2,"C","hold")]},
  repeated:{...base, initial:"R", events:[step("first","LS",0,1),step("again","LS",1,1)]},
  unknown:{...base, initial:"?", events:[step("a","LS")]},
  double:{...base, initial:"both", events:[step("a","LS")]},
  alternating:{...base, initial:"R", events:[step("a","LS",0,1),step("b","RS",1,1)]},
  hold_unknown:{...base,initial:"?",events:[step("keep","RS",0,2,"C","hold")]},
  shared:{...base,initial:"?",events:[step("keep","RS",0,2,"C","hold"),step("a","LS",0,2)]},
  no_ground:{...base,initial:"?",events:[step("g1","LG"),step("g2","RG")]},
  known_air:{...base, initial:"?", events:[step("gesture","RG",0,1),step("a","LS",1,1)]}
};
const report={};
for(const [name,score] of Object.entries(cases)) {
  const c=compile(score);
  report[name]={issues:c.issues, placements:c.placements, rows:[0,48,96,144,192].map(t=>{
    const s=c.at(t);return {t,phase:s.phase,support:s.support,contact:s.contact,pos:s.pos};
  })};
}
if(process.argv.includes("--observe")) {console.log(JSON.stringify(report,null,2));process.exit(0);}
for(const name of ["lone_forward","lone_close"]) {
  const x=report[name];assert(x.issues.some(i=>i.ids.includes("a")));assert.equal(x.placements.length,0);
  for(const row of x.rows){assert.equal(row.support,"L");assert.deepEqual(row.pos.L,[-.08,0]);assert.equal(row.contact.R,false);assert(!row.phase.includes("释放"));}
}
assert.equal(report.hold_still.issues.length,0);assert.equal(report.hold_still.placements.length,0);
assert.equal(report.hold_still.rows[0].phase,"左脚持重");
assert(report.repeated.issues.some(i=>i.ids.includes("first")&&i.ids.includes("again")));assert.equal(report.repeated.placements.length,1);
for(const k of ["alternating","double","unknown"])assert.deepEqual(report[k].issues,[]);
assert.equal(report.unknown.rows[0].contact.R,"?");assert.equal(report.unknown.rows.at(-1).phase,"左脚落稳");
assert.equal(report.known_air.rows[2].contact.R,false);
assert(report.known_air.issues.some(i=>i.ids.includes("a")));
assert.equal(report.known_air.placements.length,0);
assert.equal(report.double.rows[0].support,"R");assert.equal(report.double.rows.at(-1).phase,"右脚释放");
assert.equal(report.alternating.rows.at(-1).phase,"左脚释放");
assert.equal(report.hold_unknown.rows[0].contact.R,true);
assert.equal(report.shared.rows[0].support,"R");
assert.equal(report.shared.rows[2].support,"transfer");
assert.equal(report.shared.rows.at(-1).support,"both");
assert(report.no_ground.issues.some(i=>i.ids.includes("g1")&&i.ids.includes("g2")));
assert.equal(compile(mirror(cases.lone_forward)).issues.length,1);
console.log(JSON.stringify(report,null,2));

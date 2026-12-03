"use strict";
const fs = require("node:fs");
const path = require("node:path");
const { plan, formatReport } = require("./core.cjs");

const examples = path.join(__dirname, "examples");
const input = name => fs.readFileSync(path.join(examples, name), "utf8");
const job = () => JSON.parse(input("two-leaf.json"));
let passed = 0;
function check(name, body) {
  try { body(); } catch (err) { throw new Error(name + " → " + err.message); }
  passed += 1;
  console.log("ok " + passed + " " + name);
}
function equal(actual, expected) {
  if (actual !== expected) throw new Error(JSON.stringify({actual, expected}));
}
function near(actual, expected) {
  if (!Number.isFinite(actual) || Math.abs(actual - expected) > 1e-9)
    throw new Error(actual + " ≠ " + expected);
}
function rejected(make, fragment) {
  try { make(); } catch (err) {
    if (err.message.includes(fragment)) return;
    throw err;
  }
  throw new Error("expected refusal containing " + fragment);
}
check("known aperture, black margin and mixed interior", () => {
  const r = plan(job(), input);
  equal(r.leaves[0].black_outside, 20);
  equal(r.leaves[0].loss_pixels, 2);
  equal(r.leaves[1].loss_cm2, 3);
  near(r.leaves[0].retained_g, .016);
  near(r.leaves[0].stock_ml, 8);
  near(r.leaves[1].stock_ml, 12);
  near(r.total.stock_ml, 20);
  near(r.trial.bulk_cm3_g, 1.25);
});
check("published 1983 worked example", () => {
  const r = plan(JSON.parse(input("futernick.json")), input);
  near(r.trial.bulk_cm3_g, 1.5625);
  near(r.total.retained_g, 1.632);
  near(r.total.stock_ml, 163.2);
});
check("complete vat mass balance distinct from trimmed coupon", () => {
  const j = job();
  j.balance = {id:"Whole-cast control", profile:j.profile.id, fed_dry_g:1, recovered_dry_g:.8};
  const r = plan(j, input);
  near(r.total.retained_g, .04);
  near(r.total.charged_g, .05);
  near(r.total.stock_ml, 25);
});
check("reject impossible mass balance", () => {
  const j = job();
  j.balance = {id:"Whole-cast control", profile:j.profile.id, fed_dry_g:1, recovered_dry_g:1.1};
  rejected(() => plan(j, input), "balance");
});
check("independent scale detects length/unit error", () => {
  const j = job(); j.frame.width_cm = 40;
  rejected(() => plan(j, input), "check_x");
});
check("one bad axis blocks the whole sheet", () => {
  const j = job(); j.frame.height_cm = 3;
  rejected(() => plan(j, input), "check_y");
});
check("frame cannot crop beyond the scanned mask", () => {
  const j = job(); j.frame.x = 3;
  rejected(() => plan(j, input), "frame");
});
check("thickness and stock lots gate pooled casting", () => {
  const j = job(); j.leaves[1].target_mm = .11;
  rejected(() => plan(j, input), "target_mm");
  j.leaves[1].target_mm = .1; j.leaves[1].profile = "other pulp";
  rejected(() => plan(j, input), "profile");
});
check("reject duplicate leaf and non-positive trial mass", () => {
  const j = job(); j.leaves[1].id = j.leaves[0].id;
  rejected(() => plan(j, input), "id");
  j.leaves.pop(); j.trial.dry_g = 0;
  rejected(() => plan(j, input), "dry_g");
});
check("valid compact PBM and zero loss inside aperture", () => {
  const blank = "P1\n6 6\n" + "0".repeat(36);
  const r = plan(job(), () => blank);
  near(r.total.stock_ml, 0); equal(r.leaves[0].loss_pixels, 0);
});
check("corrupt data, unsupported PBM and partial masks rejected", () => {
  for (const data of ["P1\n6 6\n101", "P4\n6 6\nbinary", "P1\n3 1\n12A", "P1\n100000000 100000000\n1"]) {
    rejected(() => plan(job(), () => data), "PBM");
  }
});
check("draft accepts unfinished review, issuance names missing leaf", () => {
  const j = job(); delete j.leaves[1].review;
  equal(plan(j, input).status, "draft");
  rejected(() => plan(j, input, "签发人"), "叶 13r");
});
check("signed estimate carries reviewer, conditions and accounting", () => {
  const r = plan(job(), input, "签发人");
  equal(r.status, "issued");
  const sheet = formatReport(r,"sheet");
  for (const term of ["签发人","样例复核员","叶 12r","T02","RAG-A/02","1.25","20 mL","g/mL"])
    equal(sheet.includes(term), true);
  equal(JSON.parse(formatReport(r,"json")).total.stock_ml, 20);
  equal(formatReport(r,"csv").includes("TOTAL"), true);
});
check("invalid physical inputs cannot round to a credible zero", () => {
  const j = job(); j.trial.thickness_mm = 1e-323;
  rejected(() => plan(j, input), "trial");
});

check("independent grid check detects inverted or mistyped area and can be repaired", () => {
  const j = job();
  j.leaves[0].area_check = {method:"透明网格",cm2:5,tolerance_cm2:.1};
  const r = plan(j,input);
  equal(r.leaves[0].area_check.agrees,false);
  rejected(() => plan(j,input,"B"),"area_check");
  j.leaves[0].area_check.cm2 = 2.05;
  equal(plan(j,input,"B").leaves[0].area_check.agrees,true);
});
check("rectangular physical pixels and opposite frame corners", () => {
  const j = job();
  j.frame.width_cm = 8; j.frame.check_x.length_cm = 6;
  const m = "P1\n6 6\n"+["000000","010000","000000","000000","000010","000000"].join("");
  const r = plan(j,()=>m);
  near(r.leaves[0].loss_cm2,4); near(r.leaves[0].stock_ml,16);
  near(r.frame.x_cm_per_px,2); near(r.frame.y_cm_per_px,1);
});
check("reviewer case: 36 / 24 cm² stays draft; 18 / 24 can issue", () => {
  const j = JSON.parse(input("over-capacity.json"));
  const draft = plan(j,input);
  equal(draft.capacity.frame_px,4); equal(draft.capacity.used_px,6);
  equal(draft.capacity.remaining_cm2,-12); equal(draft.capacity.over,true);
  near(draft.total.stock_ml,56.25);
  equal(formatReport(draft,"sheet").includes("36 / 24 cm²"),true);
  rejected(() => plan(j,input,"B"),"capacity");
  j.leaves.pop();
  const single = plan(j,input,"B");
  equal(single.capacity.remaining_cm2,6);
  near(single.total.stock_ml,28.125);
});
console.log(passed + " checks passed");

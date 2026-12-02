"use strict";
const test=require("node:test"),assert=require("node:assert/strict"),fs=require("node:fs");
const B=require("./compiler.js"),example=fs.readFileSync(__dirname+"/examples/fieldbook.blz","utf8");
const src='plate "Oak & Ash"\n  divide pale\n    part sinister\n      field sable\n    part dexter\n      divide fess\n        part base\n          field vert\n        part chief\n          field or\n      charge tern argent at heart reversed\n';
test("nested parts can be named out of order; offsets identify exact source",()=>{
 const tree=B.parse(src.replaceAll("\n","\r\n"))[0],charge=tree.children[0].children[1].children[1];
 assert.equal(charge.line,11);assert.equal(charge.col,7);
 assert.equal(src.replaceAll("\n","\r\n").slice(charge.start,charge.end),"charge tern argent at heart reversed");
 const img=B.shield(tree);assert.match(img,/width="50" height="56.5"/);assert.match(img,/scale\(-0.42 0.42\)/);
});
test("every grammar error points to its token or owning block",()=>{
 for(const [s,line,col] of [[src.replace("field vert","field vurt"),8,17],[src.replace("part base","part chief"),9,9],
 [src.replace("    part dexter","      part dexter"),5,7],[src.replace("charge tern","cargo tern"),11,7],
 [src.replace("at heart reversed","at heart upside"),11,35],['plate "Empty"',1,1],
 ['plate "A"\n  field or\n  field sable',3,3],['plate "A"\n  field or past',2,12],['plate "A"\n\tfield or',2,1],["# only",1,1]]){
  assert.throws(()=>B.parse(s),e=>e instanceof B.Diagnostic&&e.line===line&&e.column===col,`expected ${line}:${col} for ${s}`);
 }
});
test("SVGs independent, deterministic and escapable; editor and print example agree",()=>{
 const svg=B.atlas(src);assert.match(svg,/Oak &amp; Ash/);assert.match(svg,/data-format="blazon-block-1"/);
 assert.equal(B.atlas(example),fs.readFileSync(__dirname+"/examples/fieldbook.svg","utf8"));
 const ids=[...B.atlas(example).matchAll(/ id="([^"]+)"/g)].map(m=>m[1]);assert.equal(new Set(ids).size,ids.length);
 assert.ok(fs.readFileSync(__dirname+"/index.html","utf8").includes(">"+example+"</textarea>"));
 assert.throws(()=>B.parse('plate "X"\n  field or\n'.repeat(25)),/at most 24/);
});
test("counterchange maps exactly the local pair, keeps one source anchor, and rejects ambiguous fields",()=>{
 const fixture=fs.readFileSync(__dirname+"/examples/counterproof.blz","utf8");
 const plate=B.parse(fixture)[1],img=B.shield(plate),layer=plate.children.at(-1);
 assert.equal(img.match(new RegExp(`data-line="${layer.line}"`,"g")).length,1);
 assert.equal(img.match(/<clipPath id="proof-counter-/g).length,2);
 const three=fixture.replaceAll("field azure","field vert").replace("field vert","field gules").replace("charge tern azure","charge tern counterchanged");
 assert.throws(()=>B.parse(three),e=>e.line===15&&e.column===15&&/exactly two/.test(e.message));
 const local='plate "Nested"\n  divide pale\n    part dexter\n      divide fess\n        part chief\n          field azure\n        part base\n          field argent\n      ordinary pale counterchanged\n    part sinister\n      field gules';
 assert.match(B.shield(B.parse(local)[0]),/proof-counter-3/);
 assert.throws(()=>B.parse('plate "X"\n  field argent\n  charge key counterchanged at heart'),/exactly two field inks/);
 assert.equal(B.atlas(fixture),fs.readFileSync(__dirname+"/examples/counterproof.svg","utf8"));
});

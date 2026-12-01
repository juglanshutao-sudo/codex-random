"use strict";
const assert=require("node:assert/strict");
const w=require("../wheel");require("../score");
const distinct=new Set(), moves=new Set(), keys=new Set();
for(let seed=0; seed<128;seed++) {
 for(const motif of Object.keys(w.labels)) {
  const raw={seed:String(seed),motif,act:"keep"};
  const a=w.compose(raw), b=w.compose({...raw,act:"cross"});
  assert.equal(a.passages.length,6);
  assert.equal(b.title,a.title);
  assert.deepEqual(a.passages.slice(0,5),b.passages.slice(0,5));
  assert.notEqual(a.passages[5].text,b.passages[5].text);
  assert.deepEqual(w.compose(w.parseBookmark(w.bookmark(a.spec))),a);
  for(const echo of a.echoes){
    for(const i of echo.beats){
      for(const r of [a,b])assert.ok(r.passages[i].text.includes(echo.key),echo.key+" at "+i);
    }
    keys.add(echo.key);
  }
  for(let i=0;i<6;i++){
    const s=a.passages[i];assert.notEqual(s.from,s.to);
    if(i>0)assert.equal(s.from,a.passages[i-1].to);
    moves.add(i+s.from+s.to);
    assert.ok(s.text.length>=35);
  }
  distinct.add(a.passages.map(p=>p.text).join(""));
 }
}
assert.equal(keys.size,9);assert.equal(moves.size,36);assert.ok(distinct.size>340);
const inputs=["江 & # ? +","e\u0301","𠮷舟","<script>","🙂".repeat(40)];
for(const seed of inputs) assert.deepEqual(w.parseBookmark(w.bookmark({seed})),w.normalize({seed}));
assert.equal(w.bookmark({seed:"é"}),w.bookmark({seed:"e\u0301"}));
for(const raw of [{seed:"  "},{seed:"x".repeat(41)},{seed:"x\n y"},{motif:"toString"},{act:"constructor"},{v:"2"}])assert.throws(()=>w.compose(raw));
for(const b of ["","v=1&seed=a&motif=bell","v=1&seed=x&seed=y&motif=bell&act=cross","v=1&seed=s&motif=bell&act=keep&extra=x"])assert.throws(()=>w.parseBookmark(b));
console.log("128 seeds × 3 motifs × 2 endings; "+distinct.size+" distinct keep readings; "+moves.size+" station edges; "+keys.size+" planted memories. Checked Unicode bookmarks, all echo placements, endings, and invalid inputs.");

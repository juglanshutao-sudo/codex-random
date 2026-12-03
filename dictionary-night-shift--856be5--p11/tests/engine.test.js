"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const e = require("../engine.js");
const code = require("../score-code.js");
const folder = path.join(__dirname, "../samples");
let count = 0;
function ok(name, check) { check(); count++; console.log("PASS", name); }

ok("three distinct complete originals and expected fixed readings", () => {
  const expected = [
    ["雨跟着最后一个人上车。","我在起雾的玻璃上描出掌纹，","用袖口轻轻擦去呼吸。","到了桥头，灯影还在，","像有人把回程也买了票。"],
    ["江走它的，车走它的。","每逢换挡，口信便轻轻一颤。","她把空座让给邮戳，","自己站着，听旧址往后退。","一声轮响，把两岸缝在一起。"],
    ["下桥时，雨留在了另一岸。","车灯把口信送到巷口，","我的口袋里还压着桥墩。","母亲问一路怎样。我说，桥墩，","说完才发觉，那是上一站的名字。"]
  ];
  e.presets.forEach((preset, i) => {
    const score = JSON.parse(fs.readFileSync(path.join(folder, "station-" + (i + 1) + ".json"), "utf8"));
    assert.deepEqual(score.events, preset.events);
    assert.deepEqual(e.text(e.read(score)), expected[i]);
    console.log(preset.name + "\n" + expected[i].join("\n"));
  });
});
ok("all signed whole shifts -99 through +99, across 3 banks × 3 stations", () => {
  for (let station = 0; station < 3; station++) {
    for (let book = 0; book < 3; book++) {
      const words = e.books[book].words;
      const state = e.read(e.make([["station", station], ["book", book]]));
      for (let n = -99; n <= 99; n++) {
        e.apply(state, ["whole", n]);
        e.poems[station].lines.forEach((line, i) => line.forEach((seed, j) => {
          if (!Number.isInteger(seed)) return;
          const expected = words.at(((seed + n) % words.length));
          assert.equal(e.trace(state, i, j).word, expected);
        }));
      }
    }
  }
});
ok("pin holds an occurrence, remembers its book and signed step, independent station edits", () => {
  const events = [["whole", -1], ["pin", 3, 1], ["book", 1], ["line", 1, -8], ["station", 1], ["whole", 2], ["station", 0]];
  const s = e.read(e.make(events));
  assert.deepEqual(e.trace(s, 3, 1), {seed:0, book:0, step:-1, start:0, target:7, word:"路牌", pinned:true});
  assert.equal(e.trace(s, 1, 1).word, "呼吸");
  e.apply(s, ["pin", 3, 1]); assert.equal(e.trace(s, 3, 1).word, "肩窝");
  assert.equal(s.pages[1].shift, 2);
  assert.deepEqual(code.decode(code.encode(events)).events, events);
});
ok("unmarked starting score and whitespace on folded paper", () => {
  assert.deepEqual(code.decode(" NS1 \n"), e.make());
  assert.deepEqual(code.decode("NS1.W-2.\n L3,1"), e.make([["whole",-2],["line",2,1]]));
});
ok("invalid or oversized inputs fail", () => {
  const bad = [null,{},e.make([["line",0,1]]),e.make([["book","1"]]),e.make([["pin",1,0]]),e.make([["whole",100]]),e.make(new Array(4097).fill(["whole",1]))];
  bad.forEach(score => assert.throws(() => e.read(score)));
  for (const s of ["","NS2","NS1.P0,1","NS1.W99x","NS1.S4","NS1.W1.","NS1.".repeat(30000)]) assert.throws(() => code.decode(s));
});
ok("4096 steps fit file and paper limits, preserving operation order", () => {
  const events = Array.from({length:4096}, (_, i) => ["line", 2, i % 2 === 0 ? -99 : 99]);
  const score = e.make(events);
  assert.ok(Buffer.byteLength(JSON.stringify(score, null, 2)) < 350000);
  assert.deepEqual(code.decode(code.encode(events)), score);
  assert.equal(e.read(score).pages[0].lines[2], 99);
});
console.log(count, "test groups passed");

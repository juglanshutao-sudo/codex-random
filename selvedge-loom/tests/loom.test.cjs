const assert = require("node:assert/strict");
const test = require("node:test");
const Loom = require("../loom.js");

function draft() {
  return {
    name: "小织样",
    threading: [2, 0, 3, 1],
    treadling: [1, 2, 3, 0, 1],
    tieUp: [
      [true, true, false, false], [false, true, true, false],
      [false, false, true, true], [true, false, false, true]
    ],
    warpColors: ["#222244", "#ffeedd", "#222244", "#ffeedd"],
    weftColors: Array(5).fill("#226688")
  };
}

test("the lifted shaft determines the upper yarn and coordinates wrap independently", () => {
  const d = draft();
  assert.equal(Loom.warpOnTop(d, 0, 0), true);
  assert.equal(Loom.warpOnTop(d, 1, 0), false);
  assert.equal(Loom.warpOnTop(d, -1, -1), true);
  assert.equal(Loom.warpOnTop(d, 4, 6), true);
});

test("float analysis joins runs crossing the repeat boundary", () => {
  const d = draft();
  d.threading = [0, 1, 2, 3];
  d.treadling = [0, 1, 2, 3];
  d.tieUp = [
    [true, false, true, false], [true, true, false, true],
    [false, true, false, false], [true, false, true, true]
  ];
  assert.deepEqual(Loom.analyzeFloats(d), { warp: 3, weft: 3 });
});

test("a yarn which never crosses the other set has no finite maximum float", () => {
  const d = draft();
  d.tieUp.forEach(row => row.fill(false));
  assert.deepEqual(Loom.analyzeFloats(d), { warp: 0, weft: Infinity });
  d.tieUp.forEach(row => row.fill(true));
  assert.deepEqual(Loom.analyzeFloats(d), { warp: Infinity, weft: 0 });
});

test("library samples are valid independent drafts and survive WIF interchange", () => {
  assert.ok(Loom.presets.length >= 4);
  for (const preset of Loom.presets) {
    assert.equal(preset.draft.name, preset.name);
    assert.equal(Loom.validateDraft(preset.draft), true);
    assert.deepEqual(Loom.fromWif(Loom.toWif(preset.draft)), preset.draft);
    const copy = Loom.clone(preset.draft);
    const before = preset.draft.tieUp[0][0];
    copy.tieUp[0][0] = !before;
    assert.equal(preset.draft.tieUp[0][0], before);
  }
});

test("WIF uses one-based treadle/shaft assignments and supports an unused treadle", () => {
  const d = draft();
  d.tieUp[2].fill(false);
  const wif = Loom.toWif(d);
  assert.match(wif, /\[WIF\]\r\nVersion=1\.1/);
  assert.match(wif, /\[THREADING\]\r\n1=3\r\n2=1/);
  assert.match(wif, /\[TIEUP\]\r\n1=1,2\r\n2=2,3\r\n4=1,4/);
  assert.deepEqual(Loom.fromWif(wif), d);
});

const externalWif = `
[WIF]
Version=1.1
[CONTENTS]
WEAVING=yes
WARP=yes
WEFT=yes
THREADING=yes
TREADLING=yes
TIEUP=yes
COLOR PALETTE=yes
COLOR TABLE=yes
WARP COLORS=yes
[weaving]
Shafts=4
Treadles=4
Rising Shed=yes
[WARP]
Threads=2
Color=1
[WEFT]
Threads=3
Color=2
[threading]
2=4
1=3
[treadling]
1=2
2=1
3=2
[TIEUP]
2=1,3
[COLOR PALETTE]
Entries=2
Range=0,999
[COLOR TABLE]
1=999,0,500
2=0,999,999
[WARP COLORS]
2=2
`;

test("third-party WIF supports sparse tie-up, reordered rows, channel range and default yarns", () => {
  const d = Loom.fromWif(externalWif);
  assert.deepEqual(d.warpColors, ["#ff0080", "#00ffff"]);
  assert.deepEqual(d.weftColors, Array(3).fill("#00ffff"));
  assert.deepEqual(d.threading, [2, 3]);
  assert.deepEqual(d.tieUp[0], [false, false, false, false]);
  assert.equal(Loom.warpOnTop(d, 0, 0), true);
});

test("unsupported and malformed WIFs produce an error before changing a draft", () => {
  for (const [oldValue, newValue] of [
    ["Shafts=4", "Shafts=8"], ["Rising Shed=yes", "Rising Shed=no"],
    ["Threads=2", "Threads=90000000"], ["2=4", "2=5"], ["1=2\n2=1", "1=2,4\n2=1"],
    ["2=1,3", "2=2,2"], ["2=2\n", "3=2\n"], ["Range=0,999", "Range=0,0"]
  ]) {
    assert.throws(() => Loom.fromWif(externalWif.replace(oldValue, newValue)));
  }
  assert.throws(() => Loom.fromWif(externalWif + "\n[LIFTPLAN]\n1=1"));
});

test("missing or invalid yarn data cannot pass validation or be exported", () => {
  const d = draft();
  d.warpColors.pop();
  assert.equal(Loom.validateDraft(d), false);
  assert.throws(() => Loom.toWif(d));
  assert.equal(Loom.validateDraft(undefined), false);
  const invalid = draft();
  invalid.name = "冒名\n[TEXT]\nTitle=test";
  assert.equal(Loom.validateDraft(invalid), false);
});

test("missing Rising Shed defaults false, and undeclared structure is rejected", () => {
  assert.throws(() => Loom.fromWif(externalWif.replace("Rising Shed=yes", "")));
  assert.throws(() => Loom.fromWif(externalWif.replace("TIEUP=yes", "TIEUP=no")));
});

test("ASCII interchange preserves the Chinese title across a round trip", () => {
  const d = draft();
  d.name = "布样; 双斜纹 = 二";
  const wif = Loom.toWif(d);
  assert.doesNotMatch(wif, /[^\x00-\x7f]/);
  assert.deepEqual(Loom.fromWif(wif), d);
  assert.equal((wif.match(/Units=Centimeters/g) || []).length, 2);
});

test("an all-empty tie-up survives a sparse export and explicit zero rows from other programs", () => {
  const d = draft();
  d.tieUp.forEach(row => row.fill(false));
  const wif = Loom.toWif(d);
  assert.deepEqual(Loom.fromWif(wif), d);
  assert.deepEqual(Loom.fromWif(wif.replace("[TIEUP]\r\n", "[TIEUP]\r\n2=0\r\n")), d);
});

test("literal semicolons in text and inline comments on numbers are readable", () => {
  const file = externalWif.replace("WEFT=yes", "WEFT=yes\nTEXT=yes")
    .replace("1=3", "1=3 ; shaft 3")
    + "\n[TEXT]\nTitle=Sample; swatch = red";
  const d = Loom.fromWif(file);
  assert.equal(d.name, "Sample; swatch = red");
  assert.equal(d.threading[0], 2);
});

test("a repeated key or numeric alias cannot mask an invalid shaft assignment", () => {
  for (const lines of ["1=999\n1=3", "01=2\n1=3", "1=2\n01=3"]) {
    assert.throws(() => Loom.fromWif(externalWif.replace("1=3", lines)));
  }
  assert.throws(() => Loom.fromWif(externalWif.replace("Shafts=4", "Shafts=8\nsHaFtS=4")));
});

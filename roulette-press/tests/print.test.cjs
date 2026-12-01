const test = require("node:test");
const assert = require("node:assert/strict");

const base = {
  fixed: 60, rolling: 20, hole: 1, rotation: 0, scale: 1,
  mode: "inside", ink: "#b5412d"
};
const second = { ...base, rolling: 24, rotation: 12, ink: "#245852" };
const plate = { name: "鸢尾轮纹", english: "IRIS ROSETTE", layers: [base, second] };

function renderer() {
  require("../src/print.js");
  require("../src/mechanism.js");
  return globalThis.Press.print;
}

function attributes(element) {
  return Object.fromEntries(Array.from(element.matchAll(/([\w:-]+)="([^"]*)"/g), match => match.slice(1)));
}

function curves(svg) {
  return Array.from(svg.matchAll(/<path\b[^>]*>/g), match => attributes(match[0]))
    .filter(path => path["data-curve-index"] !== undefined);
}

test("the standalone sheet carries every editable layer as a complete vector curve in plate order", () => {
  const art = renderer().sheet(plate);
  const paths = curves(art);
  assert.match(art, /<svg\b[^>]*xmlns="http:\/\/www\.w3\.org\/2000\/svg"/);
  assert.match(art, /viewBox="0 0 600 600"/);
  assert.match(art, /<title>[^<]*鸢尾轮纹/);
  assert.match(art, /IRIS ROSETTE/);
  assert.match(art, /60:20/);
  assert.match(art, /60:24/);
  assert.equal(paths.length, 2);
  for (const [index, path] of paths.entries()) {
    assert.equal(path["data-curve-index"], String(index));
    assert.equal(path.pathLength, "1");
    assert.equal(path.stroke, plate.layers[index].ink);
    assert.equal(path.d, globalThis.Press.mechanics.trace(plate.layers[index]));
  }
  assert.doesNotMatch(art, /data-guide-part|<script\b|<image\b|stroke-dasharray/);
});

test("thumbnails and sheets display the same edited geometry, including a single recolored plate", () => {
  const print = renderer();
  const original = curves(print.sheet(plate));
  const edited = { ...plate, layers: [{ ...base, rotation: 36, ink: "#84731d" }] };
  const preview = Array.from(print.thumb(edited).matchAll(/<path\b[^>]*>/g), match => attributes(match[0]));
  const [path] = curves(print.sheet(edited));
  assert.equal(preview.filter(item => item.stroke === "#84731d" && item.d === path.d).length, 1);
  assert.notEqual(path.d, original[0].d);
  assert.equal(path.stroke, "#84731d");
  assert.equal(curves(print.sheet(plate))[0].d, original[0].d);
});

test("edition names stay XML text and ink accepts only a hexadecimal paint", () => {
  const print = renderer();
  const input = {
    name: '甲 <乙> & "丙"',
    english: "A'S <image/>",
    layers: [{ ...base, ink: 'url("https://example.test/ink")' }]
  };
  for (const output of [print.sheet(input), print.thumb(input)]) {
    assert.match(output, /甲 &lt;乙&gt; &amp; &quot;丙&quot;/);
    assert.doesNotMatch(output, /<image\/|url\(|example\.test/);
  }
  assert.match(print.sheet(input), /A&apos;S &lt;image\/&gt;/);
});

test("the removable live guide puts the pen at the analytically known sheet coordinate", () => {
  const guide = renderer().guide(base, 0);
  assert.match(guide, /^<g\b/);
  assert.doesNotMatch(guide, /<svg\b/);
  const parts = Array.from(guide.matchAll(/<circle\b[^>]*>/g), match => attributes(match[0]));
  const tip = parts.find(part => part["data-guide-part"] === "pen");
  assert.ok(tip);
  assert.equal(Number(tip.cx), 525);
  assert.equal(Number(tip.cy), 275);
  const rotated = renderer().guide({ ...base, rotation: 90 }, 0);
  const tip90 = Array.from(rotated.matchAll(/<circle\b[^>]*>/g), match => attributes(match[0]))
    .find(part => part["data-guide-part"] === "pen");
  assert.equal(Number(tip90.cx), 300);
  assert.equal(Number(tip90.cy), 500);
});

const test = require("node:test");
const assert = require("node:assert/strict");
const { processPixels, renderStrip, paintMask } = require("../engine.js");

const normal = { exposure: 0, grade: 2, tone: "neutral" };

function grayImage(levels, width = levels.length) {
  return {
    width,
    height: levels.length / width,
    data: Uint8ClampedArray.from(levels.flatMap(level => [level, level, level, 255]))
  };
}

function reds(image) {
  return [...image.data.filter((_, i) => i % 4 === 0)];
}

test("adding paper exposure darkens the print and retains highlight and shadow detail", () => {
  const levels = [0, 12, 40, 96, 144, 200, 243, 255];
  const source = grayImage(levels);
  const light = reds(processPixels(source, { ...normal, exposure: -2 }));
  const dark = reds(processPixels(source, { ...normal, exposure: 2 }));
  assert.equal(dark[0], 0);
  assert.equal(light.at(-1), 255);
  for (let i = 1; i < levels.length - 1; i++) {
    assert.ok(dark[i] < levels[i] && levels[i] < light[i]);
    assert.ok(dark[i] > dark[i - 1] && light[i] < light[i + 1]);
  }
  assert.deepEqual(reds(source), levels);
});

test("a harder paper grade deepens shadows and lifts highlights", () => {
  const source = grayImage([50, 128, 204]);
  const soft = reds(processPixels(source, { ...normal, grade: 0 }));
  const hard = reds(processPixels(source, { ...normal, grade: 5 }));
  assert.ok(hard[0] < soft[0] && hard[2] > soft[2]);
  assert.ok(Math.abs(hard[1] - soft[1]) <= 2);
});

test("the print tones grayscale according to the chosen paper and preserves transparency", () => {
  const source = { width: 1, height: 1, data: Uint8ClampedArray.of(78, 173, 125, 87) };
  const neutral = processPixels(source, normal);
  assert.equal(neutral.data[0], neutral.data[1]);
  assert.equal(neutral.data[1], neutral.data[2]);
  assert.equal(neutral.data[3], 87);
  const [wr, wg, wb] = processPixels(source, { ...normal, tone: "warm" }).data;
  const [cr, cg, cb] = processPixels(source, { ...normal, tone: "cool" }).data;
  assert.ok(wr > wg && wg > wb);
  assert.ok(cr < cg && cg < cb);
  assert.deepEqual([...source.data], [78, 173, 125, 87]);
});

test("the negative inverts the original grayscale independently of paper and brush settings", () => {
  const source = grayImage([20, 55, 230]);
  const mask = Float32Array.of(1, -1, 0.4);
  const negative = processPixels(source, { exposure: 2, grade: 5, tone: "warm" }, mask, "negative");
  assert.deepEqual(reds(negative), [235, 200, 25]);
  assert.deepEqual([...negative.data.slice(0, 4)], [235, 235, 235, 255]);
});

test("brush strokes add exposure at their center and feather to zero in a circle", () => {
  const width = 21;
  const height = 11;
  const mask = new Float32Array(width * height);
  const at = (x, y) => mask[y * width + x];
  paintMask(mask, width, height, 0.5, 0.5, 4 / height, 1);
  assert.equal(at(10, 5), 1);
  assert.ok(at(10, 5) > at(12, 5) && at(12, 5) > 0);
  assert.equal(at(12, 5), at(10, 7));
  assert.equal(at(14, 5), 0);
  assert.equal(at(13, 8), 0);
  paintMask(mask, width, height, 0.5, 0.5, 4 / height, -0.5);
  assert.equal(at(10, 5), 0.5);
});

test("brush stops combine with paper exposure in the affected pixels", () => {
  const source = grayImage([128, 128, 128]);
  const [burn, untouched, dodge] = reds(processPixels(source, normal, Float32Array.of(1, 0, -1)));
  assert.ok(burn < untouched && dodge > untouched);
  assert.equal(burn, reds(processPixels(grayImage([128]), { ...normal, exposure: 1 }))[0]);
});

test("a test strip applies one exposure per vertical band across the original image", () => {
  const source = grayImage([105, 105, 105, 105, 105, 170, 170, 170, 170, 170], 5);
  const result = renderStrip(source, { ...normal, exposure: 1 }, [-1, 0, 1]);
  const values = reds(result);
  assert.equal(result.width, 5);
  assert.equal(result.height, 2);
  assert.equal(values[0], 105);
  assert.equal(values[5], 170);
  for (const row of [values.slice(0, 5), values.slice(5)]) {
    assert.equal(row[0], row[1]);
    assert.equal(row[2], row[3]);
    assert.ok(row[1] > row[2] && row[3] > row[4]);
  }
});

test("a brushed test strip matches the selected exposure in each band", () => {
  const source = grayImage([130, 130, 130, 130]);
  const mask = Float32Array.of(1, -1, 1, -1);
  const strip = reds(renderStrip(source, normal, [-0.5, 0.5], mask));
  const shorter = reds(processPixels(source, { ...normal, exposure: -0.5 }, mask));
  const longer = reds(processPixels(source, { ...normal, exposure: 0.5 }, mask));
  assert.deepEqual(strip, [shorter[0], shorter[1], longer[2], longer[3]]);
});

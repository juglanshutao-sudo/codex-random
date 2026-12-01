const { test } = require('node:test');
const assert = require('node:assert/strict');
const { solve, actual } = require('../src/mechanism.js');
const { sheet } = require('../src/print.js');

const knots = [0, 20, 0, 4, 5, 6, 4, 2];

function outline(svg) {
  return svg.match(/<path id="cam-outline" d="([^"]+)"/)[1];
}

test('standalone sheet has accessible A4 portrait dimensions and a physical calibration bar', () => {
  const svg = sheet(knots, solve(knots));
  assert.match(svg, /<svg[^>]+xmlns="http:\/\/www.w3.org\/2000\/svg"/);
  assert.match(svg, /width="210mm" height="297mm" viewBox="0 0 210 297"/);
  assert.match(svg, /aria-labelledby="sheet-title sheet-desc"/);
  assert.match(svg, /<title id="sheet-title">[^<]+<\/title>/);
  assert.match(svg, /<desc id="sheet-desc">[^<]+<\/desc>/);
  const [, x1, y1, x2, y2] = svg.match(/<line id="calibration" x1="([\d.]+)" y1="([\d.]+)" x2="([\d.]+)" y2="([\d.]+)"/).map(Number);
  assert.equal(x2 - x1, 50);
  assert.equal(y1, y2);
  assert.match(svg, /100%/);
});

test('every printed cut vertex is a translated, full-scale solution vertex with identical orientation', () => {
  const cam = solve(knots);
  const svg = sheet(knots, cam);
  const d = outline(svg);
  assert.ok(d.startsWith('M') && d.endsWith('Z'));
  const coordinates = d.match(/-?\d+(?:\.\d+)?/g).map(Number);
  assert.equal(coordinates.length, cam.points.length * 2);
  const [, ox, oy] = svg.match(/<g id="cam-template" transform="translate\(([\d.]+) ([\d.]+)\)"/).map(Number);
  for (const [i, point] of cam.points.entries()) {
    const [x, y] = coordinates.slice(2 * i, 2 * i + 2);
    assert.ok(Math.abs(x - point.x) < 0.0001);
    assert.ok(Math.abs(y - point.y) < 0.0001);
    assert.ok(x + ox > 10 && x + ox < 200 && y + oy > 10 && y + oy < 287);
  }
  assert.match(svg, /id="shaft-center"/);
  assert.match(svg, /顺时针/);
});

test('an edited height propagates through the template, eight phase readings and full-cycle metrics', () => {
  const changed = [...knots];
  changed[1] = 8;
  const original = solve(knots);
  const edited = solve(changed);
  const svg = sheet(changed, edited);
  assert.notEqual(outline(svg), outline(sheet(knots, original)));
  for (const [index, height] of changed.entries()) {
    const phase = index * 45;
    assert.ok(svg.includes(`data-phase="${phase}" data-series="target">${height.toFixed(1)}<`));
    assert.ok(svg.includes(`data-phase="${phase}" data-series="actual">${actual(edited, phase).toFixed(1)}<`));
  }
  assert.ok(svg.includes(`id="cam-travel">${edited.travel.toFixed(1)} mm<`));
  assert.ok(svg.includes(`id="cam-loss">${edited.maxLoss.toFixed(1)} mm<`));
  assert.ok(svg.includes(`${edited.worstAngle}°`));
});

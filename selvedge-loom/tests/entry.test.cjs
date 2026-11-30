const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');

const root = path.resolve(__dirname, '..');
const read = name => fs.readFileSync(path.join(root, name), 'utf8');
const source = read('index.html');
const packed = read('selvedge.html');

test('controls and SVG symbols have distinct IDs in both application entry points', () => {
  for (const page of [source, packed]) {
    const markup = page.replace(/<(script|style)\b[^>]*>[\s\S]*?<\/\1>/gi, '');
    const ids = [...markup.matchAll(/\bid="([^"]+)"/g)].map(match => match[1]);
    assert.equal(new Set(ids).size, ids.length);
    for (const [, symbol] of markup.matchAll(/<use href="#([^"]+)"/g)) {
      assert.ok(ids.includes(symbol), 'missing symbol ' + symbol);
    }
  }
});

test('download includes every application script in source order and has no external asset references', () => {
  const files = [...source.matchAll(/<script defer src="([^"]+)"><\/script>/g)];
  const scripts = [...packed.matchAll(/<script>([\s\S]*?)<\/script>/g)];
  assert.ok(files.length > 0);
  assert.deepEqual(scripts.map(match => match[1].trim()), files.map(match => read(match[1]).trim()));
  const markup = packed.replace(/<(script|style)\b[^>]*>[\s\S]*?<\/\1>/gi, '');
  for (const [, uri] of markup.matchAll(/(?:href|src)="([^"]+)"/g)) {
    assert.ok(uri.startsWith('#') || uri.startsWith('data:'), 'unpacked asset ' + uri);
  }
  for (const [, css] of packed.matchAll(/<style>([\s\S]*?)<\/style>/g)) {
    for (const [, uri] of css.matchAll(/url\(["']?([^"')]+)["']?\)/g)) {
      assert.ok(uri.startsWith('#') || uri.startsWith('data:'), 'unpacked CSS asset ' + uri);
    }
  }
});

const test = require('node:test');
const assert = require('node:assert/strict');
const { crc32 } = require('node:zlib');
const PngCredit = require('../src/png-credit.js');

// A one-pixel PNG with an existing tEXt comment.
const source = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAAAAAA6fptVAAAAE3RFWHRDb21tZW50AHNvdXJjZSBub3Rl0oSXcwAAAApJREFUeJxjCAUAAFcAVj9DH0wAAAAASUVORK5CYII=',
  'base64'
);

for (const license of ['CC BY-SA 3.0', '公有领域']) {
  test(`preserves original PNG chunks and embeds readable ${license} attribution`, async () => {
    const record = {
      original: '桥畔 · Après la pluie', author: '林嘉', url: 'https://example.org/photo', license
    };
    const output = await PngCredit.attach(new Blob([source], { type: 'image/png' }), record);
    assert.equal(output.type, 'image/png');
    const png = Buffer.from(await output.arrayBuffer());
    const firstText = source.length - 12;
    const end = png.length - 12;
    assert.deepEqual(png.subarray(0, firstText), source.subarray(0, firstText));
    assert.deepEqual(png.subarray(end), source.subarray(-12));

    const fields = new Map();
    let offset = firstText;
    while (offset < end) {
      const length = png.readUInt32BE(offset);
      const crcOffset = offset + 8 + length;
      assert.ok(crcOffset + 4 <= end);
      assert.equal(png.toString('ascii', offset + 4, offset + 8), 'iTXt');
      assert.equal(png.readUInt32BE(crcOffset), crc32(png.subarray(offset + 4, crcOffset)));
      const data = png.subarray(offset + 8, crcOffset);
      const delimiter = data.indexOf(0);
      assert.ok(delimiter >= 1 && delimiter <= 79);
      // Terminator, compression flag/method, empty language tag and translated keyword.
      assert.deepEqual(data.subarray(delimiter, delimiter + 5), Buffer.alloc(5));
      const value = new TextDecoder('utf-8', { fatal: true }).decode(data.subarray(delimiter + 5));
      fields.set(data.toString('latin1', 0, delimiter), value);
      offset = crcOffset + 4;
    }
    assert.equal(fields.get('Title'), record.original);
    assert.equal(fields.get('Author'), record.author);
    const description = fields.get('Description');
    for (const value of Object.values(record)) assert.ok(description.includes(value), value);
    assert.match(description, /crop/i);
    assert.match(description, /resiz/i);
    assert.match(description, /seam.carv/i);
    assert.equal(description.includes('https://creativecommons.org/licenses/by-sa/3.0/'),
      license === 'CC BY-SA 3.0');
  });
}

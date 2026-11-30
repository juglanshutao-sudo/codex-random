const assert = require('node:assert/strict');
const test = require('node:test');
global.window = {};
require('../music.js');
const {midi, stripSVG, printSegments} = window.PunchMusic;

// A chord, two adjacent notes across a splice, both ends of the comb, and a silent tail.
const score = {title: 'A & B', bpm: 96, steps: 24, notes: [
  {step: 0, pitch: 0}, {step: 0, pitch: 14}, {step: 7, pitch: 3},
  {step: 8, pitch: 3}, {step: 16, pitch: 7},
]};

function decodeTrack(bytes) {
  const data = Buffer.from(bytes);
  assert.equal(data.toString('ascii', 0, 4), 'MThd');
  assert.equal(data.readUInt16BE(8), 0);
  assert.equal(data.readUInt16BE(10), 1);
  assert.equal(data.toString('ascii', 14, 18), 'MTrk');
  assert.equal(data.readUInt32BE(18), data.length - 22);
  let cursor = 22;
  let tick = 0;
  const events = {ppq: data.readUInt16BE(12), on: [], off: []};
  function variableLength() {
    let value = 0;
    let byte;
    do {
      byte = data.readUInt8(cursor++);
      value = value * 128 + (byte & 127);
    } while (byte & 128);
    return value;
  }
  while (cursor < data.length) {
    tick += variableLength();
    const status = data.readUInt8(cursor++);
    if (status === 0xff) {
      const type = data.readUInt8(cursor++);
      const length = variableLength();
      if (type === 0x51) events.tempo = data.readUIntBE(cursor, 3);
      if (type === 0x2f) events.end = tick;
      cursor += length;
    } else if (status === 0xc0) {
      events.program = data.readUInt8(cursor++);
    } else {
      assert.ok(status === 0x90 || status === 0x80, 'expected a note event');
      const pitch = data.readUInt8(cursor++);
      const velocity = data.readUInt8(cursor++);
      const list = status === 0x90 && velocity > 0 ? events.on : events.off;
      list.push([tick, pitch]);
    }
  }
  return events;
}

test('MIDI preserves chord attacks, repeated notes, tempo and trailing silence', () => {
  const events = decodeTrack(midi(score));
  assert.equal(events.ppq, 480);
  assert.equal(events.program, 10);
  assert.equal(events.tempo, 60000000 / score.bpm);
  const eighth = events.ppq / 2;
  const pitches = [60, 62, 64, 65, 67, 69, 71, 72, 74, 76, 77, 79, 81, 83, 84];
  const attacks = score.notes.map(({step, pitch}) => [step * eighth, pitches[pitch]]);
  assert.deepEqual(events.on, attacks);
  assert.equal(events.off.length, attacks.length);
  events.off.forEach(([off, pitch], i) => {
    const [start, expectedPitch] = attacks[i];
    assert.equal(pitch, expectedPitch);
    assert.ok(start < off && off <= start + eighth, 'release must fit within its step');
  });
  assert.equal(events.end, score.steps * eighth);
});

test('paper tiles join into the full strip at millimetre scale without losing punches', () => {
  const expected = score.notes.map(({step, pitch}) => [36 + 8 * step, 34.5 - 2 * pitch]);
  for (const maxWidth of [96, 265]) {
    const tiles = printSegments(score, maxWidth);
    const full = stripSVG(score);
    let left = 0;
    const punches = [];
    for (const [i, svg] of tiles.entries()) {
      const dimensions = /width="([\d.]+)mm" height="([\d.]+)mm"/.exec(svg);
      const width = Number(dimensions[1]);
      assert.equal(Number(dimensions[2]), 41);
      assert.ok(width > 0 && width <= maxWidth);
      for (const hole of svg.matchAll(/<circle cx="([\d.]+)" cy="([\d.]+)"[^>]+stroke=/g)) {
        punches.push([left + Number(hole[1]), Number(hole[2])]);
      }
      left += width;
      if (i + 1 < tiles.length) {
        const joinStep = (left - 32) / 8;
        assert.ok(Number.isInteger(joinStep));
        assert.ok(svg.includes('>J' + joinStep + '</text>'));
        assert.ok(tiles[i + 1].includes('>J' + joinStep + '</text>'));
      }
    }
    assert.equal(left, 32 + 8 * score.steps + 16);
    assert.ok(full.includes('width="' + left + 'mm" height="41mm"'));
    assert.deepEqual(punches, expected);
  }
});

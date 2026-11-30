const assert = require('node:assert/strict');
const test = require('node:test');
global.window = {};
require('../midi-import.js');
const {read, arrange} = window.PunchMidi;

const ppq = 96;
const bar = 4 * ppq;
const end = [0xff, 0x2f, 0];

function vlq(value) {
  const bytes = [value & 127];
  while ((value = Math.floor(value / 128)) > 0) bytes.unshift((value & 127) | 128);
  return bytes;
}

// Fixture events are written in absolute ticks. End-of-track can preserve a silent tail.
function track(events, endTick = events.at(-1)?.[0] || 0) {
  const bytes = [];
  let previous = 0;
  for (const [tick, ...event] of [...events, [endTick, ...end]]) {
    bytes.push(...vlq(tick - previous), ...event);
    previous = tick;
  }
  return bytes;
}

function smf(tracks, format = tracks.length > 1 ? 1 : 0, division = ppq) {
  const header = Buffer.alloc(14);
  header.write('MThd');
  header.writeUInt32BE(6, 4);
  header.writeUInt16BE(format, 8);
  header.writeUInt16BE(tracks.length, 10);
  header.writeUInt16BE(division, 12);
  const parts = [header];
  for (const bytes of tracks) {
    const chunk = Buffer.alloc(8);
    chunk.write('MTrk');
    chunk.writeUInt32BE(bytes.length, 4);
    parts.push(chunk, Buffer.from(bytes));
  }
  return Buffer.concat(parts);
}

function tempo(tick, microseconds) {
  return [tick, 0xff, 0x51, 3, microseconds >> 16, (microseconds >> 8) & 255, microseconds & 255];
}

test('format 0 handles running status, channel message widths, VLQ lengths and percussion', () => {
  const bytes = smf([track([
    [0, 0xff, 3, 4, ...Buffer.from('Tine')], [0, 0xc0, 10], [0, 0xd0, 48],
    [0, 0x90, 60, 90], [48, 62, 70], [96, 62, 0], [96, 0x99, 36, 80],
    [96, 0xb0, 7, 90], [96, 0xf0, 3, 0x01, 0x02, 0xf7], [96, 0xf7, 1, 0xf7],
    [96, 0xff, 1, ...vlq(130), ...Array(130).fill(65)], [300, 0x90, 76, 75],
  ], 384)]);
  const wrapped = Buffer.concat([Buffer.alloc(13), bytes, Buffer.alloc(9)]);
  const inputs = [wrapped.subarray(13, 13 + bytes.length), Uint8Array.from(bytes).buffer];
  for (const input of inputs) {
    const parsed = read(input);
    assert.equal(parsed.format, 0);
    assert.equal(parsed.ppq, ppq);
    assert.equal(parsed.tracks[0].name, 'Tine');
    assert.deepEqual(parsed.tracks[0].notes.map(n => [n.tick, n.midi]), [[0, 60], [48, 62], [300, 76]]);
    assert.equal(parsed.tracks[0].endTick, 384);
  }
});

test('type 1 slices 4/4 windows across conductor, melody and empty parts, regardless of source meter', () => {
  const cut = 16 * bar;
  const finish = 20 * bar;
  const conductor = track([[0, 0xff, 0x58, 4, 3, 2, 24, 8], tempo(0, 500000),
    tempo(cut, 250000), tempo(cut + ppq, 400000)], finish);
  const melody = track([[0, 0x90, 60, 80], [cut - 48, 0x90, 62, 80],
    [cut - 1, 0x90, 72, 80], [cut + 48, 0x90, 64, 80], [cut + 3 * bar, 0x90, 67, 80]], finish);
  const bass = track([[0, 0x90, 72, 80]], finish);
  const parsed = read(smf([conductor, melody, bass]));
  assert.equal(parsed.format, 1);
  assert.equal(parsed.bars, 20);
  assert.deepEqual(parsed.tracks.map(t => t.index), [0, 1, 2]);
  assert.ok(parsed.timeSignatures.length > 0);

  const head = arrange(parsed, {track: 'all', startBar: 1, transpose: 0});
  assert.equal(head.score.steps, 128);
  assert.equal(head.stats.total, 3);
  assert.equal(head.stats.endBar, 16);
  const tail = arrange(parsed, {track: 1, startBar: 17, transpose: 0, title: '返航'});
  assert.equal(tail.score.title, '返航');
  assert.deepEqual(tail.score.notes, [{step: 0, pitch: 7}, {step: 1, pitch: 2}, {step: 24, pitch: 4}]);
  assert.equal(tail.score.steps, 32);
  assert.equal(tail.stats.bars, 20);
  assert.equal(tail.stats.startBar, 17);
  assert.equal(tail.stats.endBar, 20);
  assert.equal(tail.stats.sourceBpm, 240);
  assert.equal(tail.score.bpm, 200);
  assert.equal(tail.stats.tempoClamped, true);
  assert.equal(tail.stats.tempoChanges, 1);
  const empty = arrange(parsed, {track: 2, startBar: 17, transpose: 0});
  assert.equal(empty.stats.total, 0);
  assert.deepEqual(empty.score.notes, []);
});

test('quantization, octave folding and chromatic snapping account for every source note', () => {
  const parsed = read(smf([track([
    [1, 0x90, 48, 80], [2, 60, 80], [48, 61, 80], [74, 74, 80], [144, 96, 80],
  ], bar)]));
  const {score, stats} = arrange(parsed, {transpose: 0});
  assert.deepEqual([stats.total, stats.output, stats.folded, stats.snapped, stats.merged], [5, 4, 2, 1, 1]);
  assert.deepEqual(score.notes.map(n => n.step), [0, 1, 2, 3]);
  assert.deepEqual([score.notes[0].pitch, score.notes[2].pitch, score.notes[3].pitch], [0, 8, 14]);
  assert.ok([0, 1].includes(score.notes[1].pitch));
  assert.deepEqual(arrange(parsed, {transpose: 0}).score.notes, score.notes);
});

test('automatic key choice prefers a diatonic fit and keeps a fitting key unchanged', () => {
  const keys = [[61, 63, 65, 66, 68, 70, 72, 73], [60, 62, 64, 65, 67, 69, 71, 72], [60]];
  for (const [i, pitches] of keys.entries()) {
    const parsed = read(smf([track(pitches.map((note, step) => [step * 48, 0x90, note, 90]), bar)]));
    const {stats} = arrange(parsed, {transpose: 'auto'});
    assert.equal(stats.semitones, i === 0 ? -1 : 0);
    assert.equal(stats.snapped, 0);
    assert.equal(stats.output, pitches.length);
  }
});

test('the workstation’s exported MIDI reopens with identical holes, tempo and final bar', () => {
  require('../music.js');
  for (const original of window.PunchMusic.presets) {
    const parsed = read(window.PunchMusic.midi(original));
    const {score} = arrange(parsed, {transpose: 0});
    const sorted = notes => [...notes].sort((a, b) => a.step - b.step || a.pitch - b.pitch);
    assert.deepEqual(sorted(score.notes), sorted(original.notes));
    assert.equal(score.bpm, original.bpm);
    assert.equal(score.steps, original.steps);
  }
});

test('unreadable headers, chunks, event data and unsupported timing receive readable errors', () => {
  const valid = smf([track([])]);
  const invalid = [
    Buffer.from('MThd'), valid.subarray(0, valid.length - 1),
    smf([track([])], 2), smf([track([])], 0, 0xe728), smf([track([])], 0, 0),
    smf([[0, 60, 64, 0, ...end]]), smf([[0, 0x90, 60]]), smf([[0, 0x90, 60, 0x80, 0, ...end]]),
    smf([[0, 0xff, 3, 10, 65]]), smf([[0, 0xf0, 10, 0xf7]]),
    smf([[0x81, 0x80, 0x80, 0x80, 0, ...end]]), smf([[0, ...end, 1, 0x90, 60, 64]]),
    smf([Buffer.concat([Buffer.from([0, 0xf0, ...vlq(4 * 1024 * 1024)]),
      Buffer.alloc(4 * 1024 * 1024), Buffer.from([0, ...end])])]),
  ];
  for (const file of invalid) assert.throws(() => read(file), /[\u3400-\u9fff]/u);
});

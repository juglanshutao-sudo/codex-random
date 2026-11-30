const test = require('node:test');
const assert = require('node:assert/strict');
const { pitches, songs, stepSeconds, renderWav } = require('../src/music.js');

function readWav(bytes) {
  const buffer = Buffer.from(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  return {
    buffer,
    rate: buffer.readUInt32LE(24),
    frames: (buffer.length - 44) / 2,
    sample(frame) { return buffer.readInt16LE(44 + frame * 2); }
  };
}

test('the three original strips fit their paper and tine count', () => {
  assert.deepEqual(pitches, 'C4 D4 E4 F4 G4 A4 B4 C5 D5 E5 F5 G5 A5 B5 C6'.split(' '));
  assert.deepEqual(songs.map(song => song.title), ['雨落在檐口', '候鸟来信', '零点慢车']);
  assert.equal(new Set(songs.map(song => song.id)).size, 3);
  assert.equal(songs[0].bpm, 92);
  assert.equal(songs[0].steps, 32);
  for (const { id, description, bpm, steps, notes } of songs) {
    assert.ok(id && description && bpm > 0);
    assert.ok([32, 64].includes(steps) && notes.length > 12);
    assert.equal(new Set(notes.map(pair => pair.join(','))).size, notes.length);
    for (const [position, pitch] of notes) {
      assert.ok(Number.isInteger(position) && position >= 0 && position < steps);
      assert.ok(Number.isInteger(pitch) && pitch >= 0 && pitch < pitches.length);
    }
  }
});

test('a step is an eighth note at the selected quarter-note tempo', () => {
  assert.equal(stepSeconds(60), 0.5);
  assert.equal(stepSeconds(120), 0.25);
  assert.throws(() => stepSeconds(0), RangeError);
  assert.throws(() => stepSeconds(NaN), RangeError);
});

test('a blank two-beat strip exports as one second of silent mono PCM at 120 BPM', () => {
  const bytes = renderWav({ bpm: 120, steps: 4, notes: [] });
  const { buffer, rate, frames } = readWav(bytes);
  assert.ok(bytes instanceof Uint8Array);
  assert.equal(buffer.toString('ascii', 0, 4), 'RIFF');
  assert.equal(buffer.readUInt32LE(4), buffer.length - 8);
  assert.equal(buffer.toString('ascii', 8, 16), 'WAVEfmt ');
  assert.equal(buffer.readUInt32LE(16), 16);
  assert.equal(buffer.readUInt16LE(20), 1);
  assert.equal(buffer.readUInt16LE(22), 1);
  assert.equal(buffer.readUInt32LE(28), rate * 2);
  assert.equal(buffer.readUInt16LE(32), 2);
  assert.equal(buffer.readUInt16LE(34), 16);
  assert.equal(buffer.toString('ascii', 36, 40), 'data');
  assert.equal(buffer.readUInt32LE(40), frames * 2);
  assert.equal(frames, rate);
  assert.ok(buffer.subarray(44).every(value => value === 0));
});

test('WAV strikes start on the punched step and decay past the end of the strip', () => {
  for (const pitch of [0, 14]) {
    const { rate, frames, sample } = readWav(renderWav({ bpm: 120, steps: 2, notes: [[1, pitch]] }));
    assert.ok(frames > rate / 2);
    const peak = (from, to) => {
      let level = 0;
      for (let i = Math.floor(from * rate); i < Math.floor(to * rate); i++) {
        level = Math.max(level, Math.abs(sample(i)));
      }
      return level;
    };
    assert.equal(peak(0, 0.25), 0);
    assert.ok(peak(0.25, 0.30) > 1000);
    assert.ok(peak(0.5, 0.55) > 30);
    assert.ok(peak(0.5, 0.55) < peak(0.25, 0.30));
    assert.ok(Math.abs(sample(frames - 1)) < 3);
  }
});

test('two simultaneous punches preserve both plucks in the mix', () => {
  const exportNotes = notes => readWav(renderWav({ bpm: 120, steps: 4, notes }));
  const low = exportNotes([[0, 0]]);
  const high = exportNotes([[0, 14]]);
  const together = exportNotes([[0, 0], [0, 14]]);
  for (let frame = 100; frame < 3000; frame += 73) {
    assert.ok(Math.abs(together.sample(frame) - low.sample(frame) - high.sample(frame)) <= 2);
  }
});

test('a fully punched strip at maximum tempo keeps headroom without flattening the loudest peaks', () => {
  const notes = [];
  for (let step = 0; step < 64; step++) {
    for (let pitch = 0; pitch < 15; pitch++) notes.push([step, pitch]);
  }
  const { frames, sample } = readWav(renderWav({ bpm: 180, steps: 64, notes }));
  let peak = 0;
  let samplesAtPeak = 0;
  for (let frame = 0; frame < frames; frame++) {
    const level = Math.abs(sample(frame));
    if (level > peak) {
      peak = level;
      samplesAtPeak = 1;
    } else if (level === peak) {
      samplesAtPeak++;
    }
  }
  assert.ok(peak > 24575 && peak < 32700, 'strong peaks retain headroom');
  assert.ok(samplesAtPeak < frames / 1000, 'loud transients retain individual peak shapes');
});

test('a punch beyond the paper or between its tines is rejected', () => {
  const exportNote = (step, pitch) => renderWav({ bpm: 120, steps: 2, notes: [[step, pitch]] });
  for (const [step, pitch] of [[2, 0], [-1, 0], [0, 15], [0, -1], [0, 0.5]]) {
    assert.throws(() => exportNote(step, pitch), RangeError);
  }
});

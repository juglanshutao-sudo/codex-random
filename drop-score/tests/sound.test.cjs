const { test } = require('node:test');
const assert = require('node:assert/strict');
const sound = require('../src/sound.js');

function strike(t, pitch, strength = 0.8) {
  return { t, pitch, strength, x: 400, barId: 'b1' };
}

function peak(samples) {
  let max = 0;
  for (const sample of samples) max = Math.max(max, Math.abs(sample));
  return max;
}

// Measure a sinusoidal component over a Hann window in the rendered PCM.
function amplitude(samples, hz, start, end) {
  let real = 0;
  let imaginary = 0;
  const size = end - start;
  for (let i = 0; i < size; i++) {
    const w = 0.5 - 0.5 * Math.cos(2 * Math.PI * i / size);
    const angle = 2 * Math.PI * hz * i / 44100;
    real += samples[start + i] * w * Math.cos(angle);
    imaginary += samples[start + i] * w * Math.sin(angle);
  }
  return 4 * Math.hypot(real, imaginary) / size;
}

test('rests, zero-strength strikes and unusable events render digital silence', () => {
  const silent = sound.render([null, strike(0, 0, 0), strike(-1, 3), strike(0, 8), strike(NaN, 2)], 0.25);
  assert.equal(sound.rate, 44100);
  assert.ok(silent instanceof Float32Array);
  assert.equal(silent.length, 11025);
  assert.equal(peak(silent), 0);
});

test('each labelled bar rings at the corresponding concert pitch', () => {
  const frequencies = [261.626, 293.665, 329.628, 391.995, 440, 523.251, 587.330, 659.255];
  assert.deepEqual(sound.pitches, ['C4', 'D4', 'E4', 'G4', 'A4', 'C5', 'D5', 'E5']);
  for (const [pitch, frequency] of frequencies.entries()) {
    const note = sound.render([strike(0, pitch)]);
    const target = amplitude(note, frequency, 1000, 11000);
    assert.ok(target > 0.045, 'missing fundamental at ' + frequency + ' Hz');
    for (const neighbor of [frequency * 2 ** (-1 / 12), frequency * 2 ** (1 / 12)]) {
      assert.ok(target > 8 * amplitude(note, neighbor, 1000, 11000));
    }
  }
});

test('hits keep their exact onset, ring beyond the timeline and fade to silence', () => {
  const note = sound.render([strike(0, 3)]);
  const offsetNote = sound.render([strike(0.25, 3)], 0.3);
  assert.equal(peak(offsetNote.subarray(0, 11025)), 0);
  assert.deepEqual(offsetNote.subarray(11025), note);
  assert.equal(note[0], 0);
  assert.ok(peak(note.subarray(0, 10)) < 0.03);
  assert.ok(peak(note.subarray(20, 300)) > 0.08);
  assert.ok(peak(note.subarray(13230, 13671)) > 0.005);
  assert.ok(peak(note.subarray(-441)) < 0.001);
  assert.equal(note[note.length - 1], 0);
});

test('hard strikes increase both amplitude and the proportion of high-frequency energy', () => {
  function relativeHighs(samples) {
    let energy = 0;
    let diffEnergy = 0;
    for (let i = 1; i < 1800; i++) {
      energy += samples[i] ** 2;
      diffEnergy += (samples[i] - samples[i - 1]) ** 2;
    }
    return diffEnergy / energy;
  }
  const soft = sound.render([strike(0, 2, 0.2)]);
  const hard = sound.render([strike(0, 2, 1)]);
  assert.ok(peak(hard) > peak(soft) * 2);
  assert.ok(relativeHighs(hard) > 1.25 * relativeHighs(soft));
});

test('overlapping hits repeat deterministically and stay within PCM headroom', () => {
  const hits = Array.from({ length: 16 }, (_, i) => strike(0.5, i % 8));
  const first = sound.render(hits, 3);
  assert.equal(first.length, 132300);
  assert.deepEqual(first, sound.render(hits, 3));
  assert.ok(peak(first) > 0.6 && peak(first) < 1);
});

test('score and tail lengths are bounded and invalid timing cannot cause a huge allocation', () => {
  assert.equal(sound.render([], -1).length, 0);
  assert.equal(sound.render([], 1e20).length, 60 * 44100);
  const last = sound.render([strike(60, 1), strike(1e20, 2)]);
  assert.equal(last.length, 2725380);
  assert.equal(peak(last.subarray(0, 60 * 44100)), 0);
  assert.ok(peak(last.subarray(60 * 44100)) > 0.1);
});

test('WAV carries exactly the supplied quantized samples in a mono 16-bit little-endian RIFF', () => {
  const bytes = sound.toWav(new Float32Array([-2, -0.5, 0, 0.5, 2]));
  assert.ok(bytes instanceof Uint8Array);
  const wav = Buffer.from(bytes);
  assert.equal(wav.length, 54);
  assert.equal(wav.toString('ascii', 0, 4), 'RIFF');
  assert.equal(wav.readUInt32LE(4), 46);
  assert.equal(wav.toString('ascii', 8, 16), 'WAVEfmt ');
  assert.equal(wav.readUInt32LE(16), 16);
  assert.equal(wav.readUInt16LE(20), 1);
  assert.equal(wav.readUInt16LE(22), 1);
  assert.equal(wav.readUInt32LE(24), 44100);
  assert.equal(wav.readUInt32LE(28), 88200);
  assert.equal(wav.readUInt16LE(32), 2);
  assert.equal(wav.readUInt16LE(34), 16);
  assert.equal(wav.toString('ascii', 36, 40), 'data');
  assert.equal(wav.readUInt32LE(40), 10);
  assert.deepEqual([44, 46, 48, 50, 52].map(offset => wav.readInt16LE(offset)), [-32768, -16384, 0, 16384, 32767]);
  const preview = sound.render([strike(0.1, 2)]);
  const exported = Buffer.from(sound.toWav(preview));
  assert.equal(exported.length, 44 + 2 * preview.length);
  for (let i = 0; i < preview.length; i++) {
    assert.ok(Math.abs(exported.readInt16LE(44 + 2 * i) / 32768 - preview[i]) < 1 / 32768);
  }
});

test('timeline length matches actual PCM when a note rings beyond the ball exit', () => {
  const hits = [strike(0.34567, 7)];
  const frames = sound.frameCount(hits, 0.8);
  assert.equal(frames, sound.render(hits, 0.8).length);
  assert.ok(frames > 0.8 * sound.rate);
});

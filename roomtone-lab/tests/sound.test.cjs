const test = require('node:test');
const assert = require('node:assert/strict');
require('../sound.js');

const sound = globalThis.RoomSound;
const direct = { order: 0, time: 0, gain: 1 };
const energy = samples => samples.reduce((sum, sample) => sum + sample * sample, 0);
const peak = samples => samples.reduce((max, sample) => Math.max(max, Math.abs(sample)), 0);

test('direct sound arrives at the specified time and retains distance attenuation', () => {
  const near = sound.render([{ ...direct, gain: 0.5 }], 'knock');
  const far = sound.render([{ ...direct, time: 0.01, gain: 0.25 }], 'knock');
  assert.equal(near.sampleRate, 44100);
  assert.ok(near.samples instanceof Float32Array);
  assert.equal(energy(far.samples.subarray(0, 441)), 0);
  assert.ok(peak(near.samples) > 0.15);
  for (let i = 0; i < near.samples.length; i++) {
    assert.ok(Math.abs(near.samples[i] * 0.5 - far.samples[i + 441]) < 1e-6);
  }
});

test('dry sound contains only the direct path and a distant reflection arrives on time', () => {
  const first = { ...direct, time: 0.01, gain: 0.5 };
  const reflection = { order: 1, time: 0.13, gain: 0.25 };
  const paths = [reflection, first];
  const dry = sound.render(paths, 'click', true).samples;
  const wet = sound.render(paths, 'click').samples;
  assert.deepEqual(dry, sound.render([first], 'click').samples);
  assert.deepEqual(wet.subarray(0, dry.length), dry);
  assert.equal(energy(wet.subarray(dry.length, 5733)), 0);
  assert.ok(energy(wet.subarray(5733, 5777)) > 0.001);
  assert.ok(wet.length >= 5733 + dry.length - 441);
});

test('nearby reflections change the transient and higher orders reach the file', () => {
  const first = { ...direct, gain: 0.22 };
  const early = { order: 1, time: 0.004, gain: 0.18 };
  const late = { order: 6, time: 0.2, gain: 0.06 };
  const wet = sound.render([first, early, late], 'clap').samples;
  const dry = sound.render([first], 'clap').samples;
  const transient = wet.slice(0, dry.length).map((sample, i) => sample - dry[i]);
  assert.equal(energy(transient.subarray(0, 176)), 0);
  assert.ok(energy(transient) > 0.1 * energy(dry));
  assert.ok(energy(wet.subarray(8820)) > 0.001);
});

test('all three sources are deterministic and have different transient signatures', () => {
  const [clap, click, knock] = ['clap', 'click', 'knock'].map(kind => {
    const result = sound.render([direct], kind);
    assert.deepEqual(result, sound.render([direct], kind));
    assert.ok(peak(result.samples) > 0.35);
    assert.ok(peak(result.samples) < 1);
    return result.samples;
  });
  assert.deepEqual(clap, sound.render([direct]).samples);
  // A switch click dies quickly. A clap has several contacts. Wood sustains a pitched ring.
  const tailShare = samples => energy(samples.subarray(550)) / energy(samples);
  assert.ok(tailShare(click) < 0.05);
  assert.ok(tailShare(clap) > 0.07);
  assert.ok(tailShare(knock) > 0.07);
  const brightness = samples => {
    const slopes = samples.subarray(1).map((sample, i) => sample - samples[i]);
    return energy(slopes) / energy(samples);
  };
  assert.ok(brightness(clap) > 2 * brightness(knock));
});

test('overlapping loud arrivals retain headroom and low-level samples retain path gain', () => {
  const paths = Array.from({ length: 25 }, (_, i) => ({ ...direct, order: i ? 1 : 0 }));
  const loud = sound.render(paths, 'knock').samples;
  assert.ok(peak(loud) > 0.75 && peak(loud) < 1);
  assert.ok(loud.every(Number.isFinite));
  const moderate = sound.render([{ ...direct, gain: 0.15 }]).samples;
  const quiet = sound.render([{ ...direct, gain: 0.03 }]).samples;
  assert.ok(Math.abs(energy(quiet) / energy(moderate) - 0.04) < 1e-5);
});

test('fixed master level keeps each source audible across the room presets', () => {
  for (const kind of ['clap', 'click', 'knock']) {
    const gallery = sound.render([{ ...direct, gain: 1 / 7.4 }], kind, true);
    const hall = sound.render([{ ...direct, gain: 1 / 24 }], kind, true);
    assert.ok(peak(gallery.samples) > 0.19);
    assert.ok(peak(hall.samples) > 0.06);
  }
});

test('mono PCM16 WAV headers identify the sample rate, payload and signed little-endian format', () => {
  const samples = Float32Array.of(-1, -0.5, 0, 0.5, 1);
  const wav = sound.wav({ samples, sampleRate: 44100 });
  assert.ok(wav instanceof Uint8Array);
  assert.equal(wav.length, 54);
  const data = new DataView(wav.buffer, wav.byteOffset, wav.byteLength);
  const tag = offset => String.fromCharCode(...wav.slice(offset, offset + 4));
  assert.equal(tag(0), 'RIFF');
  assert.equal(data.getUint32(4, true), 46);
  assert.equal(tag(8), 'WAVE');
  assert.equal(tag(12), 'fmt ');
  assert.equal(data.getUint32(16, true), 16);
  assert.equal(data.getUint16(20, true), 1);
  assert.equal(data.getUint16(22, true), 1);
  assert.equal(data.getUint32(24, true), 44100);
  assert.equal(data.getUint32(28, true), 88200);
  assert.equal(data.getUint16(32, true), 2);
  assert.equal(data.getUint16(34, true), 16);
  assert.equal(tag(36), 'data');
  assert.equal(data.getUint32(40, true), 10);
  assert.deepEqual(Array.from(samples, (_, i) => data.getInt16(44 + i * 2, true)),
    [-32768, -16384, 0, 16384, 32767]);
});

test('export preserves every playback sample and the entire reflected tail', () => {
  const paths = [{ ...direct, time: 0.0147, gain: 0.17 }, { order: 3, time: 0.1437, gain: 0.04 }];
  for (const dry of [true, false]) {
    const result = sound.render(paths, 'knock', dry);
    const wav = sound.wav(result);
    const data = new DataView(wav.buffer, wav.byteOffset, wav.byteLength);
    assert.equal(wav.length, 44 + 2 * result.samples.length);
    assert.equal(data.getUint32(40, true), 2 * result.samples.length);
    for (let i = 0; i < result.samples.length; i++) {
      const decoded = data.getInt16(44 + i * 2, true) / 32768;
      assert.ok(Math.abs(decoded - result.samples[i]) <= 1 / 32768);
    }
  }
});

'use strict';

// Run in roomtone-lab, or pass that directory as the first argument.
const assert = require('node:assert/strict');
const path = require('node:path');
const root = path.resolve(process.argv[2] || '.');
require(path.join(root, 'engine.js'));
require(path.join(root, 'sound.js'));

const metrics = {
  scenes: 0, paths: 0, wavs: 0, maxDistanceError: 0, maxBounceError: 0,
  maxReciprocalGainError: 0, maxReciprocalTimeError: 0,
  minPeak: 1, maxPeak: 0, maxPcmError: 0
};
let seed = 390282;
function random() {
  seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
  return seed / 2 ** 32;
}

function mirroredPosition(index, length, source) {
  // Construct the image by reflecting the source alternately in the original
  // left and right boundaries. The image index selects the final wall.
  let point = source;
  const count = Math.abs(index);
  for (let remaining = count; remaining > 0; remaining--) {
    const onRight = remaining % 2 ? index > 0 : index < 0;
    point = 2 * (onRight ? length : 0) - point;
  }
  return point;
}

function verifyAudio(paths, direct, kind, dry) {
  const { samples, sampleRate } = RoomSound.render(paths, kind, dry);
  assert.equal(sampleRate, 44100);
  assert.ok(samples.every(Number.isFinite));
  const peak = samples.reduce((largest, sample) => Math.max(largest, Math.abs(sample)), 0);
  metrics.maxPeak = Math.max(metrics.maxPeak, peak);
  metrics.minPeak = Math.min(metrics.minPeak, peak);
  assert.ok(peak > 0.04 && peak < 0.99, 'output level in these test scenes');
  const directIndex = Math.floor(sampleRate * direct.time);
  assert.ok(samples.subarray(0, directIndex).every(sample => sample === 0));
  const wav = RoomSound.wav({ samples, sampleRate });
  const bytes = new DataView(wav.buffer, wav.byteOffset, wav.byteLength);
  assert.equal(wav.length, 44 + 2 * samples.length);
  assert.equal(bytes.getUint32(40, true), 2 * samples.length);
  assert.equal(bytes.getUint32(24, true), sampleRate);
  assert.equal(bytes.getUint16(22, true), 1);
  assert.equal(bytes.getUint16(34, true), 16);
  for (let i = 0; i < samples.length; i++) {
    const decoded = bytes.getInt16(44 + 2 * i, true) / 32768;
    metrics.maxPcmError = Math.max(metrics.maxPcmError, Math.abs(decoded - samples[i]));
  }
  metrics.wavs++;
}

function verifyScene(scene, includeAudio) {
  const { width, depth, source, listener, reflection } = scene;
  const paths = RoomModel.compute(scene);
  const direct = paths[0];
  assert.equal(direct.order, 0, 'direct arrival has precedence at coincident times');
  const first = paths.find(arrival => arrival.order === 1);
  assert.ok(first.time >= direct.time);
  assert.notEqual(((first.time - direct.time) * 1000).toFixed(2), '-0.00');
  assert.equal(paths.length, 85);
  const reversed = RoomModel.compute({ ...scene, source: listener, listener: source });
  const reverseIndex = new Map(reversed.map(arrival => [arrival.ix + ',' + arrival.iy, arrival]));
  assert.equal(reverseIndex.size, 85);
  for (let i = 0; i < paths.length; i++) {
    const arrival = paths[i];
    if (i) assert.ok(arrival.time >= paths[i - 1].time);
    const imageX = mirroredPosition(arrival.ix, width, source.x);
    const imageY = mirroredPosition(arrival.iy, depth, source.y);
    const expected = Math.hypot(imageX - listener.x, imageY - listener.y);
    metrics.maxDistanceError = Math.max(metrics.maxDistanceError, Math.abs(arrival.distance - expected));
    assert.ok(Math.abs(arrival.time - expected / 343) < 1e-12);
    assert.ok(Math.abs(arrival.gain - reflection ** arrival.order / Math.max(1, expected)) < 1e-12);
    const reverseX = arrival.ix % 2 ? arrival.ix : -arrival.ix;
    const reverseY = arrival.iy % 2 ? arrival.iy : -arrival.iy;
    const opposite = reverseIndex.get(reverseX + ',' + reverseY);
    assert.ok(opposite);
    metrics.maxReciprocalGainError = Math.max(metrics.maxReciprocalGainError, Math.abs(arrival.gain - opposite.gain));
    metrics.maxReciprocalTimeError = Math.max(metrics.maxReciprocalTimeError, Math.abs(arrival.time - opposite.time));
    if (arrival.order === 1) {
      const { x, y } = arrival.bounce;
      const folded = Math.hypot(source.x - x, source.y - y) + Math.hypot(listener.x - x, listener.y - y);
      metrics.maxBounceError = Math.max(metrics.maxBounceError, Math.abs(folded - arrival.distance));
    }
  }
  if (includeAudio) {
    for (const kind of ['click', 'knock', 'clap']) {
      for (const dry of [false, true]) verifyAudio(paths, direct, kind, dry);
    }
  }
  metrics.scenes++;
  metrics.paths += paths.length;
}

const audioExamples = new Set([44, 49, 69, 71, 72, 75, 79, 80, 85]);
for (const [width, depth] of [[6, 4], [14, 10], [24, 9]]) {
  const point = (x, y) => ({ x: width * x, y: depth * y });
  const extremes = [
    point(0, 0), point(1, 0), point(0, 1), point(1, 1), point(0.5, 0.5),
    point(0.000001, 0.000001), point(0.999999, 0.999999), point(0.25, 0.32), point(0.75, 0.56)
  ];
  const pairs = extremes.flatMap(source => extremes.map(listener => [source, listener]));
  for (let i = 0; i < 900; i++) pairs.push([point(random(), random()), point(random(), random())]);
  for (const [i, [source, listener]] of pairs.entries()) {
    const reflection = [0.34, 0.78, 0.93][i % 3];
    verifyScene({ width, depth, source, listener, reflection }, i < 12 || audioExamples.has(i));
  }
}
assert.ok(metrics.maxDistanceError < 1e-12);
assert.ok(metrics.maxBounceError < 1e-12);
assert.ok(metrics.maxReciprocalTimeError < 1e-12);
assert.ok(metrics.maxReciprocalGainError < 1e-12);
assert.ok(metrics.maxPcmError <= 0.5 / 32768);
console.log(JSON.stringify(metrics, null, 2));

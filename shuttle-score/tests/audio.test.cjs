const test = require('node:test');
const assert = require('node:assert/strict');
const { createHash } = require('node:crypto');
require('../audio.js');

function pattern(tempo = 60) {
  return {
    grid: Array.from({ length: 8 }, () => Array(8).fill(0)),
    tempo,
    scale: 'pentatonic',
    voice: 'pluck'
  };
}

async function wav(score, cycles) {
  const blob = await LoomAudio.renderWav(score, cycles);
  assert.equal(blob.type, 'audio/wav');
  return Buffer.from(await blob.arrayBuffer());
}

test('the default export contains four eight-step cycles of stereo PCM', async () => {
  const buffer = await wav(pattern(160));
  assert.equal(buffer.toString('ascii', 0, 4), 'RIFF');
  assert.equal(buffer.toString('ascii', 8, 16), 'WAVEfmt ');
  assert.equal(buffer.readUInt16LE(20), 1);
  assert.equal(buffer.readUInt16LE(22), 2);
  assert.equal(buffer.readUInt16LE(34), 16);
  assert.equal(buffer.toString('ascii', 36, 40), 'data');
  const rate = buffer.readUInt32LE(24);
  assert.ok(rate >= 32000);
  // At 160 BPM, four cycles of eight eighth notes last six seconds.
  assert.equal(buffer.length, 44 + rate * 6 * 4);
  assert.equal(buffer.readUInt32LE(4) + 8, buffer.length);
  assert.equal(buffer.readUInt32LE(40) + 44, buffer.length);
  assert.ok(buffer.subarray(44).every(byte => byte === 0));
});

test('row three starts on the third eighth note', async () => {
  const score = pattern();
  score.grid[2][7] = 1;
  const buffer = await wav(score, 1);
  const rate = buffer.readUInt32LE(24);
  const attack = 44 + rate * 4;
  assert.ok(buffer.subarray(44, attack).every(byte => byte === 0));
  assert.ok(buffer.subarray(attack, attack + 400).some(byte => byte !== 0));
});

test('a ringing final note wraps into the start of each exported cycle', async () => {
  const score = pattern(100);
  score.voice = 'mallet';
  score.grid[7][0] = 1;
  const one = (await wav(score, 1)).subarray(44);
  const two = (await wav(score, 2)).subarray(44);
  assert.ok(one.subarray(0, 2048).some(byte => byte !== 0));
  assert.deepEqual(two.subarray(0, one.length), one);
  assert.deepEqual(two.subarray(one.length), one);
});

test('each voice and scale has its own reproducible sound', async () => {
  const score = pattern(120);
  score.grid[1][5] = 1;
  const variants = new Set();
  for (const voice of ['pluck', 'felt', 'mallet']) {
    score.voice = voice;
    for (const scale of ['pentatonic', 'minor', 'dorian']) {
      score.scale = scale;
      const buffer = await wav(score, 1);
      assert.deepEqual(await wav(score, 1), buffer);
      variants.add(createHash('sha256').update(buffer).digest('hex'));
    }
  }
  assert.equal(variants.size, 9);
});

test('dense fast chords leave headroom in every voice', async () => {
  const score = pattern(160);
  score.grid.forEach(row => row.fill(1));
  for (const voice of ['pluck', 'mallet', 'felt']) {
    score.voice = voice;
    const buffer = await wav(score, 1);
    let peak = 0;
    for (let i = 44; i < buffer.length; i += 2) {
      peak = Math.max(peak, Math.abs(buffer.readInt16LE(i)));
    }
    assert.ok(peak > 1500 && peak < 30000, voice + ' peak was ' + peak);
  }
});

test('play fails cleanly when the browser has no audio output API', async () => {
  const player = LoomAudio.createPlayer({ getPattern: () => pattern(), onStep: () => {} });
  await assert.rejects(player.play(), /audio/i);
  assert.equal(player.isPlaying(), false);
  player.stop();
});

const test = require("node:test");
const assert = require("node:assert/strict");
const terrain = require("./terrain.js");
const music = require("./music.js");

const record = {
  version: 1,
  preset: "archipelago",
  seed: 4817,
  scale: "pentatonic",
  bpm: 84,
  route: { a: { x: 0.18, y: 0.68 }, b: { x: 0.82, y: 0.30 } }
};

test("all three landforms reproduce from their seed", () => {
  const signatures = new Set();
  for (const preset of ["archipelago", "caldera", "ridge"]) {
    const first = terrain.generate(record.seed, preset);
    const second = terrain.generate(record.seed, preset);
    const different = terrain.generate(record.seed + 1, preset);
    assert.deepEqual(first.grid, second.grid);
    assert.notDeepEqual(first.grid, different.grid);
    assert.ok(first.grid.every(h => Number.isFinite(h) && h >= 0 && h <= 1));
    const points = [0.15, 0.34, 0.57, 0.81].map(x => first.sample(x, 0.45));
    signatures.add(JSON.stringify(points));
  }
  assert.equal(signatures.size, 3);
});

test("the score follows the route in either direction and quantizes to its scale", () => {
  const model = terrain.generate(record.seed, record.preset);
  const { a, b } = record.route;
  const scales = {
    pentatonic: [0, 2, 4, 7, 9],
    minor: [0, 2, 3, 5, 7, 8, 10],
    lydian: [0, 2, 4, 6, 7, 9, 11]
  };
  for (const [scale, degrees] of Object.entries(scales)) {
    const forward = music.makeScore(model, { a, b }, scale);
    const reverse = music.makeScore(model, { a: b, b: a }, scale);
    assert.equal(forward.length, 32);
    for (const [i, note] of forward.entries()) {
      assert.ok(Math.abs(note.height - reverse[31 - i].height) < 1e-8);
      assert.equal(note.height, model.sample(note.x, note.y));
      assert.ok(degrees.includes((note.midi - 50) % 12));
      assert.ok(note.accent >= 0 && note.accent <= 1);
    }
  }
});

function waveChunks(bytes) {
  assert.equal(bytes.toString("ascii", 0, 4), "RIFF");
  assert.equal(bytes.toString("ascii", 8, 12), "WAVE");
  assert.equal(bytes.readUInt32LE(4) + 8, bytes.length);
  const chunks = new Map();
  for (let at = 12; at < bytes.length;) {
    const length = bytes.readUInt32LE(at + 4);
    assert.ok(at + 8 + length <= bytes.length);
    chunks.set(bytes.toString("ascii", at, at + 4), bytes.subarray(at + 8, at + 8 + length));
    at += 8 + length + (length % 2);
  }
  return chunks;
}

test("a WAV restores its composition and preserves the same stereo audio", async () => {
  const model = terrain.generate(record.seed, record.preset);
  const score = music.makeScore(model, record.route, record.scale);
  const plain = await music.renderWav(score, record.bpm);
  const packed = await music.renderWav(score, record.bpm, record);
  const raw = waveChunks(Buffer.from(await plain.arrayBuffer()));
  const stored = waveChunks(Buffer.from(await packed.arrayBuffer()));
  assert.equal(stored.get("fmt ").readUInt16LE(2), 2);
  const rate = stored.get("fmt ").readUInt32LE(4);
  assert.equal(stored.get("fmt ").readUInt16LE(14), 16);
  assert.deepEqual(raw.get("data"), stored.get("data"));
  assert.ok(stored.get("data").length > 32 * 30 / record.bpm * rate * 4);
  assert.ok(stored.get("data").some(byte => byte !== 0));
  assert.deepEqual(await music.readRecord(packed), record);
  await assert.rejects(music.readRecord(plain));
  await assert.rejects(music.readRecord(packed.slice(0, packed.size - 1)));
});

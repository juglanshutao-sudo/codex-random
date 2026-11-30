const test = require('node:test');
const assert = require('node:assert/strict');
const api = require('./instrument.js');

function fixture() {
  const steps = Array.from({ length: 32 }, () => []);
  steps[1] = [0, 2, 4];
  steps[31] = [14];
  return { title: '春 & <风>', bpm: 120, steps };
}

function midiEvents(data) {
  const events = [];
  let offset = 22;
  let tick = 0;
  function variableLength() {
    let value = 0;
    let byte;
    do {
      assert.ok(offset < data.length);
      byte = data[offset++];
      value = (value << 7) + (byte & 127);
    } while (byte & 128);
    return value;
  }
  while (offset < data.length) {
    tick += variableLength();
    const status = data[offset++];
    if (status === 0xff) {
      const type = data[offset++];
      const size = variableLength();
      events.push({ tick, type, payload: data.subarray(offset, offset + size) });
      offset += size;
    } else {
      assert.ok([0x80, 0x90, 0xc0].includes(status));
      const pitch = data[offset++];
      const velocity = status === 0xc0 ? undefined : data[offset++];
      events.push({ tick, status, pitch, velocity });
    }
  }
  return events;
}

test('MIDI preserves chord pitches, eighth-note positions, tempo and four full bars', async () => {
  const midi = Buffer.from(await api.makeMidi(fixture()).arrayBuffer());
  assert.equal(midi.toString('ascii', 0, 4), 'MThd');
  assert.equal(midi.readUInt16BE(10), 1);
  assert.equal(midi.toString('ascii', 14, 18), 'MTrk');
  assert.equal(midi.readUInt32BE(18), midi.length - 22);
  const ticks = midi.readUInt16BE(12);
  const events = midiEvents(midi);
  assert.equal(events.find(e => e.type === 0x51).payload.readUIntBE(0, 3), 500000);
  assert.deepEqual([...events.find(e => e.type === 0x58).payload].slice(0, 2), [4, 2]);
  assert.equal(events.find(e => e.status === 0xc0).pitch, 10);
  const attacks = events.filter(e => e.status === 0x90 && e.velocity > 0);
  assert.deepEqual(attacks.map(e => [e.tick / ticks, e.pitch]), [[0.5, 60], [0.5, 64], [0.5, 67], [15.5, 84]]);
  const releases = events.filter(e => e.status === 0x80 || (e.status === 0x90 && e.velocity === 0));
  assert.deepEqual(releases.map(e => e.pitch), attacks.map(e => e.pitch));
  assert.ok(releases.every((e, i) => e.tick > attacks[i].tick && e.tick <= attacks[i].tick + ticks / 2));
  assert.equal(events.at(-1).type, 0x2f);
  assert.equal(events.at(-1).tick / ticks, 16);
});

test('WAV renders stereo PCM, leading rests and the natural tail of the last tine', async () => {
  const wav = Buffer.from(await api.makeWav(fixture()).arrayBuffer());
  assert.equal(wav.toString('ascii', 0, 4), 'RIFF');
  assert.equal(wav.toString('ascii', 8, 12), 'WAVE');
  assert.equal(wav.readUInt16LE(20), 1);
  assert.equal(wav.readUInt16LE(22), 2);
  assert.equal(wav.readUInt16LE(34), 16);
  assert.equal(wav.readUInt32LE(40), wav.length - 44);
  const rate = wav.readUInt32LE(24);
  const frames = (wav.length - 44) / 4;
  function rms(start, end, channel = 0) {
    const first = Math.floor(rate * start);
    const last = Math.floor(rate * end);
    let total = 0;
    for (let i = first; i < last; i++) {
      const sample = wav.readInt16LE(44 + 4 * i + 2 * channel) / 32768;
      total += sample * sample;
    }
    return Math.sqrt(total / (last - first));
  }
  assert.equal(rms(0, 0.25), 0);
  assert.ok(rms(0.26, 0.4) > 0.02);
  assert.ok(frames / rate > 8.2);
  assert.ok(rms(8, 8.1) > 0.005);
  assert.ok(rms(8, 8.1) < rms(7.76, 7.86));
  assert.notEqual(rms(7.76, 7.86), rms(7.76, 7.86, 1));
});

test('print file is A4 landscape, names both terminal pitches and safely embeds the title', async () => {
  const svg = await api.makeStrip(fixture()).text();
  assert.match(svg, /width="297mm"/);
  assert.match(svg, /height="210mm"/);
  assert.match(svg, /C4/);
  assert.match(svg, /C6/);
  assert.match(svg, /春 &amp; &lt;风&gt;/);
  assert.doesNotMatch(svg, /<风>/);
  const holes = [...svg.matchAll(/<circle class="hole" cx="([^"]+)" cy="([^"]+)"/g)];
  assert.equal(holes.length, 4);
  const coordinates = holes.map(match => match.slice(1).map(Number));
  assert.equal(coordinates[0][0], coordinates[2][0]);
  assert.ok(coordinates[0][1] > coordinates[1][1]);
  assert.ok(coordinates[1][1] > coordinates[2][1]);
  assert.ok(coordinates[3][0] > coordinates[0][0]);
  assert.ok(coordinates[3][1] < coordinates[2][1]);
});

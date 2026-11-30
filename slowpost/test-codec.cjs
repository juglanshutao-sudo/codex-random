'use strict'
const { test } = require('node:test')
const assert = require('node:assert/strict')
const codec = require('./codec.js')

function makeImage() {
  const image = new Uint8ClampedArray(320 * 256 * 4)
  for (let y = 0; y < 256; y++) {
    for (let x = 0; x < 320; x++) {
      const i = 4 * (y * 320 + x)
      image[i] = (x * 31 + y * 9) % 256
      image[i + 1] = y
      image[i + 2] = (x & 1) * 255
      image[i + 3] = 255
    }
  }
  return image
}

function observedTone(samples, rate, seconds, length) {
  const from = Math.floor(seconds * rate)
  const to = Math.floor((seconds + length) * rate)
  const crossings = []
  for (let i = from + 1; i < to; i++) {
    if (samples[i - 1] <= 0 && samples[i] > 0) {
      crossings.push(i - samples[i] / (samples[i] - samples[i - 1]))
    }
  }
  return (crossings.length - 1) * rate / (crossings.at(-1) - crossings[0])
}

const firstChannel = 0.915434
const scanMillis = 146.432
const expectedVis = [1200, 1300, 1300, 1100, 1100, 1300, 1100, 1300, 1100, 1200]

test('encoded VIS 44, row sync and G/B/R frequencies follow Martin M1 on the wire', () => {
  const pixels = new Uint8ClampedArray(320 * 256 * 4)
  for (let i = 0; i < pixels.length; i += 4) pixels.set([255, 0, 128, 255], i)
  const signal = codec.encode(pixels)
  const rate = codec.sampleRate
  assert.ok(signal instanceof Float32Array)
  assert.equal(signal.length, Math.round(115.200176 * rate))
  const check = (at, span, hz) => assert.ok(Math.abs(observedTone(signal, rate, at, span) - hz) < 2, 'tone at ' + at)
  check(0.01, 0.28, 1900)
  check(0.301, 0.008, 1200)
  check(0.32, 0.28, 1900)
  expectedVis.forEach((hz, bit) => check(0.613 + bit * 0.03, 0.024, hz))
  for (const row of [0, 73, 255]) {
    const offset = row * 0.446446
    check(0.9104 + offset, 0.004, 1200)
    check(firstChannel + 0.012 + offset, 0.12, 1500)
    check(firstChannel + 0.147004 + 0.012 + offset, 0.12, 1901.5686)
    check(firstChannel + 0.294008 + 0.012 + offset, 0.12, 2300)
  }
})

test('decode reconstructs individual adjacent pixels after 16-bit WAV and leading silence', () => {
  const image = makeImage()
  const encoded = codec.encode(image)
  const offset = 3857
  const padded = new Float32Array(offset + encoded.length)
  padded.set(encoded, offset)
  const { samples, rate } = codec.readWav(codec.wav(padded))
  const decoded = codec.decode(samples, rate)
  assert.ok(decoded instanceof Uint8ClampedArray)
  assert.equal(decoded.length, image.length)
  assert.ok(Math.abs(decoded.firstLineTime - (offset / rate + 0.91)) < 0.00015)
  assert.ok(Math.abs(decoded.measuredLineDuration - 0.446446) < 0.000005)
  let absoluteError = 0
  for (let i = 0; i < image.length; i++) {
    if (i % 4 === 3) assert.equal(decoded[i], 255)
    else absoluteError += Math.abs(decoded[i] - image[i])
  }
  const mae = absoluteError / (320 * 256 * 3)
  assert.ok(mae < 2, 'mean absolute channel error ' + mae)
})

// This independent signal generator integrates time continuously, changes frequency
// at fractional sample times, and has its own clock, phase and amplitude.
function independentTransmission(rate, visTones = expectedVis) {
  const silence = 0.08173
  const clockScale = 1.00012
  const samples = new Float32Array(Math.ceil((silence + 115.200176 * clockScale) * rate))
  let t = silence, n = Math.ceil(t * rate), phase = 0.273
  function tone(milliseconds, hz) {
    const duration = milliseconds / 1000 * clockScale
    const until = Math.ceil((t + duration) * rate)
    for (; n < until; n++) samples[n] = 0.52 * Math.sin(phase + 2 * Math.PI * hz * (n / rate - t))
    phase = (phase + 2 * Math.PI * hz * duration) % (2 * Math.PI)
    t += duration
  }
  tone(300,1900); tone(10,1200); tone(300,1900)
  for (const hz of visTones) tone(30,hz)
  for (let row = 0; row < 256; row++) {
    tone(4.862,1200); tone(0.572,1500)
    for (const value of [row, 191, 37]) {
      tone(scanMillis / 2, 1500 + 800 * value / 255)
      tone(scanMillis / 2, 2300 - 800 * value / 255)
      tone(0.572,1500)
    }
  }
  return samples
}

test('independent 44.1 kHz signal with fractional clock drift reconstructs both image halves', () => {
  const decoded = codec.decode(independentTransmission(44100), 44100)
  assert.ok(Math.abs(decoded.measuredLineDuration - 0.446446 * 1.00012) < 0.000005)
  for (const row of [0, 1, 128, 254, 255]) {
    for (const [x, rgb] of [[1,[37,row,191]], [159,[37,row,191]], [160,[218,255-row,64]], [318,[218,255-row,64]]]) {
      const i = 4 * (row * 320 + x)
      for (let c = 0; c < 3; c++) assert.ok(Math.abs(decoded[i + c] - rgb[c]) < 5, 'row ' + row + ' x ' + x + ' channel ' + c)
    }
  }
})

test('other VIS modes, incorrect parity, missing sync and cropped transmissions are rejected', () => {
  const correct = independentTransmission(11025)
  for (const [index, tone] of [[1,1100], [8,1300]]) {
    const modified = correct.slice()
    const start = Math.floor((0.08173 + (0.61 + index * 0.03) * 1.00012) * 11025)
    for (let i = 0; i < 330; i++) modified[start + i] = 0.52 * Math.sin(2 * Math.PI * tone * i / 11025)
    assert.throws(() => codec.decode(modified, 11025), /VIS|M1|校验/)
  }
  assert.throws(() => codec.decode(correct.slice(0, -1103), 11025), /不完整|截断|不足/)
  const interrupted = correct.slice()
  interrupted.fill(0, interrupted.length - 1103)
  assert.throws(() => codec.decode(interrupted, 11025), /不完整|中断|截断/)
  correct.fill(0, 22050)
  assert.throws(() => codec.decode(correct, 11025), /同步|信号/)
})

function fixtureWav(format, bits, audio, channels) {
  const fmt = Buffer.alloc(16)
  fmt.writeUInt16LE(format, 0)
  fmt.writeUInt16LE(channels, 2)
  fmt.writeUInt32LE(48000, 4)
  fmt.writeUInt32LE(48000 * channels * bits / 8, 8)
  fmt.writeUInt16LE(channels * bits / 8, 12)
  fmt.writeUInt16LE(bits, 14)
  function chunk(name, bytes) {
    const result = Buffer.alloc(8 + bytes.length + bytes.length % 2)
    result.write(name); result.writeUInt32LE(bytes.length, 4); bytes.copy(result, 8)
    return result
  }
  const payload = Buffer.concat([Buffer.from('WAVE'), chunk('JUNK', Buffer.from([19])), chunk('fmt ', fmt), chunk('data', audio)])
  const riff = Buffer.alloc(8)
  riff.write('RIFF'); riff.writeUInt32LE(payload.length,4)
  return Buffer.concat([riff,payload])
}

test('WAV parser reads padded chunks and downmixes common integer and float representations', () => {
  const cases = [
    [1,8,[128,192]], [1,16,[0,0,0,64]], [1,24,[0,0,0,0,0,64]], [1,32,[0,0,0,0,0,0,0,64]],
    [3,32,[0,0,0,0,0,0,0,63]], [3,64,[0,0,0,0,0,0,0,0,0,0,0,0,0,0,224,63]]
  ]
  for (const [type, bits, bytes] of cases) {
    const result = codec.readWav(fixtureWav(type, bits, Buffer.from(bytes), 2))
    assert.equal(result.rate,48000)
    assert.deepEqual(Array.from(result.samples), [0.25])
  }
})

test('16-bit writer clips at both rails and parser rejects truncated or inconsistent WAV data', () => {
  const result = codec.wav(new Float32Array([-2,0,0.5,3]), 8000)
  assert.ok(result instanceof Uint8Array)
  const { samples, rate } = codec.readWav(result.buffer)
  assert.equal(rate, 8000)
  assert.deepEqual(Array.from(samples), [-1,0,0.5,32767 / 32768])
  assert.throws(() => codec.readWav(result.slice(0,-1)), /截断|不完整|长度/)
  assert.throws(() => codec.readWav(new ArrayBuffer(16)), /WAV|RIFF/)
  const broken = result.slice()
  new DataView(broken.buffer).setUint16(32,3,true)
  assert.throws(() => codec.readWav(broken), /格式|对齐|参数/)
  assert.throws(() => codec.readWav(fixtureWav(6,8,Buffer.from([0]),1)), /格式|编码|支持/)
})

test('the codec installer works in an isolated worker without imports or CommonJS', () => {
  const { runInNewContext } = require('node:vm')
  assert.equal(typeof codec.install, 'function')
  const worker = {}
  runInNewContext('(' + codec.install.toString() + ')(globalThis)', worker)
  const wave = worker.SlowCodec.wav([0, 0.25, 0.5], 11025)
  const result = worker.SlowCodec.readWav(wave)
  assert.equal(result.rate, 11025)
  assert.deepEqual(Array.from(result.samples), [0, 0.25, 0.5])
})

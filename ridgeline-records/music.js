(function (root) {
  "use strict";

  const RATE = 32000;
  const STEP_COUNT = 32;
  const SCALES = {
    pentatonic: [0, 2, 4, 7, 9],
    minor: [0, 2, 3, 5, 7, 8, 10],
    lydian: [0, 2, 4, 6, 7, 9, 11]
  };
  const METER = [0.90, 0.30, 0.58, 0.38, 0.75, 0.32, 0.55, 0.43];
  const GATES = [1.3, 0.68, 1, 0.68, 1.3, 0.68, 1, 1];
  const clamp = (value, lo, hi) => Math.max(lo, Math.min(hi, value));

  function makeScore(model, route, scale) {
    const intervals = SCALES[scale] || SCALES.pentatonic;
    const samples = Array.from({ length: STEP_COUNT }, (_, i) => {
      const t = i / (STEP_COUNT - 1);
      const x = route.a.x + (route.b.x - route.a.x) * t;
      const y = route.a.y + (route.b.y - route.a.y) * t;
      return { x, y, height: model.sample(x, y) };
    });
    const heights = samples.map(point => point.height);
    const low = Math.min(...heights);
    const high = Math.max(...heights);
    const center = (high + low) / 2;
    // Bring out small ridges while keeping a high plateau in the upper register.
    const relief = Math.max(0.32, high - low);
    const phrase = 2 * intervals.length + Math.floor(intervals.length / 2);
    return samples.map((point, i) => {
      const h = point.height;
      const before = heights[Math.max(0, i - 1)];
      const after = heights[Math.min(STEP_COUNT - 1, i + 1)];
      const smoothed = h * 0.8 + (before + after) * 0.1;
      const level = 0.55 * smoothed + 0.45 * (0.5 + (smoothed - center) / relief);
      const degree = Math.round(clamp(level, 0, 1) * phrase);
      const midi = 50 + 12 * Math.floor(degree / intervals.length) + intervals[degree % intervals.length];
      const accent = clamp(METER[i % 8] + 0.35 * Math.abs(h - before) + (i % 16 === 0 ? 0.10 : 0), 0, 1);
      return { height: h, midi, x: point.x, y: point.y, accent };
    });
  }

  const sine = new Float32Array(8193);
  for (let i = 0; i < sine.length; i++) sine[i] = Math.sin(i * Math.PI / 4096);

  function osc(phase) {
    const i = phase | 0;
    const index = i & 8191;
    return sine[index] + (sine[index + 1] - sine[index]) * (phase - i);
  }

  // Each note includes the same short stereo reflections in playback and export.
  const toneCache = new Map();
  function tone(midi, gateSeconds, bass) {
    const gate = Math.round(gateSeconds * RATE);
    const key = [midi, gate, +bass].join("/");
    if (toneCache.has(key)) return toneCache.get(key);
    const frequency = 440 * Math.pow(2, (midi - 69) / 12);
    const release = bass ? 0.17 : 0.105;
    const dryLength = gate + Math.ceil(release * 7 * RATE);
    const left = new Float32Array(dryLength + Math.ceil(0.193 * RATE));
    const right = new Float32Array(left.length);
    const phaseStep = 8192 * frequency / RATE;
    const fundamentalDecay = Math.exp(-1 / ((bass ? 0.90 : 0.53) * RATE));
    const overtoneDecay = Math.exp(-1 / ((bass ? 0.27 : 0.24) * RATE));
    const strikeDecay = Math.exp(-1 / (0.066 * RATE));
    const attackDecay = Math.exp(-1 / ((bass ? 0.009 : 0.0038) * RATE));
    const damping = Math.exp(-1 / (release * RATE));
    const position = bass ? -0.12 : clamp((midi - 65) * 0.018, -0.32, 0.32);
    const lGain = Math.sqrt(0.5 * (1 - position));
    const rGain = Math.sqrt(0.5 * (1 + position));
    const tap1 = Math.round(RATE * 0.047);
    const tap2 = Math.round(RATE * 0.083);
    const tap3 = Math.round(RATE * 0.137);
    const tap4 = Math.round(RATE * 0.193);
    let body = bass ? 0.60 : 0.68;
    let harmonics = bass ? 0.17 : 0.29;
    let strike = bass ? 0.035 : 0.095;
    let attack = 1;
    let envelope = 1;
    let phase = 0;
    let reflected = 0;
    for (let i = 0; i < dryLength; i++) {
      const sound = body * osc(phase)
        + harmonics * (0.68 * osc(2.002 * phase) + 0.32 * osc(3.003 * phase))
        + strike * (0.75 * osc(4.017 * phase) + 0.25 * osc(6.23 * phase));
      const value = sound * (1 - attack) * envelope;
      left[i] += value * lGain;
      right[i] += value * rGain;
      reflected += 0.24 * (value - reflected);
      left[i + tap1] += reflected * 0.081;
      right[i + tap2] += reflected * 0.087;
      left[i + tap3] += reflected * 0.041;
      right[i + tap4] += reflected * 0.031;
      body *= fundamentalDecay;
      harmonics *= overtoneDecay;
      strike *= strikeDecay;
      attack *= attackDecay;
      if (i >= gate) envelope *= damping;
      phase += phaseStep;
    }
    const sample = { left, right };
    if (toneCache.size >= 72) toneCache.delete(toneCache.keys().next().value);
    toneCache.set(key, sample);
    return sample;
  }

  function arrangement(score, bpm) {
    const tempo = Number(bpm);
    if (!(tempo > 0 && Number.isFinite(tempo))) throw new RangeError("Choose a positive tempo.");
    const stepTime = 30 / tempo;
    const steps = score.map((step, i) => {
      const notes = [{
        sample: tone(step.midi, stepTime * GATES[i % 8], false),
        gain: 0.36 + 0.48 * step.accent
      }];
      // Low open fifths give the changing terrain melody a quiet point of reference.
      if (i % 4 === 0) {
        const root = i % 8 === 0 ? 38 : 45;
        notes.push({ sample: tone(root, stepTime * 2.6, true), gain: i % 8 === 0 ? 0.38 : 0.24 });
        if (i % 8 === 0) notes.push({ sample: tone(root + 7, stepTime * 2.6, true), gain: 0.13 });
      }
      return notes;
    });
    return { steps, stepTime };
  }

  function createPlayer() {
    let context;
    let active;
    let generation = 0;
    let looping = false;
    const buffers = new WeakMap();

    function bufferFor(sample) {
      if (buffers.has(sample)) return buffers.get(sample);
      const buffer = context.createBuffer(2, sample.left.length, RATE);
      buffer.getChannelData(0).set(sample.left);
      buffer.getChannelData(1).set(sample.right);
      buffers.set(sample, buffer);
      return buffer;
    }

    function stop() {
      generation++;
      const run = active;
      active = null;
      if (!run) return;
      clearInterval(run.timer);
      run.finished = true;
      const now = context.currentTime;
      run.bus.gain.cancelScheduledValues(now);
      run.bus.gain.setValueAtTime(run.bus.gain.value, now);
      run.bus.gain.linearRampToValueAtTime(0, now + 0.018);
      run.voices.forEach((gain, source) => source.stop(now + 0.020));
      // A suspended context can defer onended indefinitely.
      setTimeout(() => {
        run.voices.forEach((gain, source) => {
          source.disconnect();
          gain.disconnect();
        });
        run.voices.clear();
        run.bus.disconnect();
      }, 40);
    }

    async function play(score, bpm, options = {}) {
      stop();
      const ticket = generation;
      looping = Boolean(options.loop);
      if (!score.length) {
        if (options.onEnd) options.onEnd();
        return;
      }
      const Context = root.AudioContext || root.webkitAudioContext;
      if (!Context) throw new Error("This browser does not support Web Audio.");
      if (!context) context = new Context();
      if (context.state !== "running") await context.resume();
      if (ticket !== generation) return;
      const { steps, stepTime } = arrangement(score, bpm);
      // Prepare all buffers before starting the audio clock.
      steps.forEach(notes => notes.forEach(note => bufferFor(note.sample)));
      const bus = context.createGain();
      bus.connect(context.destination);
      const run = { bus, voices: new Map(), finished: false, timer: null };
      active = run;
      const pending = [];
      let index = clamp(Math.floor(Number(options.startIndex) || 0), 0, score.length - 1);
      let nextTime = context.currentTime + 0.022;

      function tick() {
        if (active !== run) return;
        const now = context.currentTime;
        while (pending.length && pending[0].time <= now) {
          const event = pending.shift();
          if (options.onStep) options.onStep(event.index);
          if (active !== run) return;
        }
        // Following a background-tab timer interruption, restart on the next unsounded step.
        if (index < steps.length && nextTime < now - stepTime) nextTime = now + 0.012;
        while (nextTime <= now + 0.13) {
          if (index === steps.length) {
            if (!looping) break;
            index = 0;
            if (nextTime < now) nextTime = now + 0.012;
          }
          steps[index].forEach(note => {
            const source = context.createBufferSource();
            source.buffer = bufferFor(note.sample);
            const gain = context.createGain();
            gain.gain.value = note.gain;
            source.connect(gain);
            gain.connect(bus);
            run.voices.set(source, gain);
            source.onended = () => {
              source.disconnect();
              gain.disconnect();
              run.voices.delete(source);
              if (run.finished && !run.voices.size) bus.disconnect();
            };
            source.start(nextTime);
          });
          pending.push({ time: nextTime, index });
          index++;
          nextTime += stepTime;
        }
        if (index === steps.length && !looping && now >= nextTime) {
          clearInterval(run.timer);
          run.finished = true;
          if (!run.voices.size) bus.disconnect();
          if (options.onEnd) options.onEnd();
        }
      }
      run.timer = setInterval(tick, 15);
      tick();
    }

    return { play, stop, setLoop(value) { looping = Boolean(value); } };
  }

  const MAX_RECORD_BYTES = 4096;
  const MAX_WAV_CHUNKS = 256;

  function validateRecord(record) {
    const bad = () => new Error("The composition settings are invalid.");
    if (!record || typeof record !== "object" || Array.isArray(record)) throw bad();
    if (record.version !== 1) throw new Error("This composition version is unsupported.");
    const { version, preset, seed, scale, bpm, route } = record;
    if (!["archipelago", "caldera", "ridge"].includes(preset)) throw bad();
    if (typeof scale !== "string" || !Object.hasOwn(SCALES, scale)) throw bad();
    if (!Number.isInteger(seed) || seed < 1 || seed > 999999) throw bad();
    if (!Number.isInteger(bpm) || bpm < 48 || bpm > 150) throw bad();

    function point(value) {
      const min = 0.075, max = 1 - min;
      const valid = n => Number.isFinite(n) && n >= min - Number.EPSILON && n <= max + Number.EPSILON;
      if (!value || !valid(value.x) || !valid(value.y)) throw bad();
      return { x: clamp(value.x, min, max), y: clamp(value.y, min, max) };
    }
    const a = point(route?.a), b = point(route?.b);
    if (Math.hypot(a.x - b.x, a.y - b.y) < 0.115) throw bad();
    return { version, preset, seed, bpm, scale, route: { a, b } };
  }

  function writeLabel(view, at, value) {
    for (let j = 0; j < value.length; j++) view.setUint8(at + j, value.charCodeAt(j));
  }

  function packRecord(record) {
    const content = new TextEncoder().encode(JSON.stringify(validateRecord(record)));
    const bytes = new Uint8Array(8 + content.length + (content.length % 2));
    const view = new DataView(bytes.buffer);
    writeLabel(view, 0, "rgln");
    view.setUint32(4, content.length, true);
    bytes.set(content, 8);
    return bytes;
  }

  async function readRecord(blob) {
    const invalid = () => new Error("This file is not a valid composition WAV.");
    if (!blob || typeof blob.slice !== "function" || !Number.isSafeInteger(blob.size) || blob.size < 12) {
      throw invalid();
    }
    const read = async (start, length) => new DataView(await blob.slice(start, start + length).arrayBuffer());
    const label = (view, at) => String.fromCharCode(...new Uint8Array(view.buffer, at, 4));
    const header = await read(0, 12);
    if (label(header, 0) !== "RIFF" || label(header, 8) !== "WAVE") throw invalid();
    const end = 8 + header.getUint32(4, true);
    if (end !== blob.size) throw invalid();
    let record, blockAlign = 0, hasAudio = false, chunks = 0;
    for (let position = 12; position < end;) {
      if (++chunks > MAX_WAV_CHUNKS || position + 8 > end) throw invalid();
      const chunk = await read(position, 8);
      const name = label(chunk, 0);
      const size = chunk.getUint32(4, true);
      const start = position + 8;
      position = start + size + (size % 2);
      if (position > end) throw invalid();
      if (name === "fmt ") {
        if (blockAlign || size < 16) throw invalid();
        const format = await read(start, 16);
        const channels = format.getUint16(2, true);
        const rate = format.getUint32(4, true);
        const bits = format.getUint16(14, true);
        blockAlign = format.getUint16(12, true);
        if (format.getUint16(0, true) !== 1 || !channels || !rate || ![8, 16, 24, 32].includes(bits)
          || blockAlign !== channels * bits / 8 || format.getUint32(8, true) !== rate * blockAlign) throw invalid();
      } else if (name === "data") {
        if (hasAudio || !blockAlign || size % blockAlign) throw invalid();
        hasAudio = true;
      } else if (name === "rgln") {
        if (record || !size || size > MAX_RECORD_BYTES) throw invalid();
        const metadata = await read(start, size);
        const json = new TextDecoder("utf-8", { fatal: true }).decode(metadata);
        record = validateRecord(JSON.parse(json));
      }
    }
    if (!hasAudio) throw invalid();
    if (!record) throw new Error("This WAV has no Ridgeline composition record.");
    return record;
  }

  async function renderWav(score, bpm, record) {
    const metadata = record === undefined ? null : packRecord(record);
    const { steps, stepTime } = arrangement(score, bpm);
    let frames = Math.ceil(steps.length * stepTime * RATE);
    steps.forEach((notes, i) => {
      const start = Math.round(i * stepTime * RATE);
      for (const note of notes) frames = Math.max(frames, start + note.sample.left.length);
    });
    const left = new Float32Array(frames);
    const right = new Float32Array(frames);
    steps.forEach((notes, i) => {
      const start = Math.round(i * stepTime * RATE);
      for (const { sample, gain } of notes) {
        for (let j = 0; j < sample.left.length; j++) {
          left[start + j] += sample.left[j] * gain;
          right[start + j] += sample.right[j] * gain;
        }
      }
    });
    const dataBytes = frames * 4;
    const buffer = new ArrayBuffer(44 + dataBytes);
    const view = new DataView(buffer);
    writeLabel(view, 0, "RIFF");
    view.setUint32(4, 36 + dataBytes + (metadata ? metadata.length : 0), true);
    writeLabel(view, 8, "WAVE");
    writeLabel(view, 12, "fmt ");
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, 2, true);
    view.setUint32(24, RATE, true);
    view.setUint32(28, RATE * 4, true);
    view.setUint16(32, 4, true);
    view.setUint16(34, 16, true);
    writeLabel(view, 36, "data");
    view.setUint32(40, dataBytes, true);
    for (let i = 0; i < frames; i++) {
      view.setInt16(44 + i * 4, Math.round(clamp(left[i], -1, 1) * 32767), true);
      view.setInt16(46 + i * 4, Math.round(clamp(right[i], -1, 1) * 32767), true);
    }
    return new Blob(metadata ? [buffer, metadata] : [buffer], { type: "audio/wav" });
  }

  const api = { makeScore, createPlayer, renderWav, readRecord };
  root.RidgeMusic = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window === "undefined" ? globalThis : window);

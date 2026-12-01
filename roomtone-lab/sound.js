// Roomtone Lab uses one mono recording surface for the receiver and for WAV export.
(() => {
  'use strict';

  const sampleRate = 44100;
  const masterGain = 2.1;
  const tau = 2 * Math.PI;
  const sources = new Map();

  function makeNoise(seed) {
    let state = seed;
    return () => {
      state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
      return state / 2147483648 - 1;
    };
  }

  function handClap() {
    const noise = makeNoise(61709);
    let treble = 0;
    let bass = 0;
    const contacts = [[0, 0.9], [0.0036, 1], [0.0081, 0.83], [0.0132, 0.46]];
    return t => {
      const n = noise();
      treble += 0.68 * (n - treble);
      bass += 0.14 * (n - bass);
      let envelope = 0;
      let palm = 0;
      for (const [start, strength] of contacts) {
        const age = t - start;
        if (age < 0) continue;
        envelope += strength * (1 - Math.exp(-age / 0.00025)) * Math.exp(-age / 0.0045);
        palm += strength * Math.exp(-age / 0.002) * Math.sin(tau * 710 * age);
      }
      const air = (1 - Math.exp(-t / 0.007)) * Math.exp(-t / 0.016);
      return (treble - bass) * (envelope + 0.42 * air) + 0.22 * palm;
    };
  }

  function woodKnock() {
    const noise = makeNoise(14957);
    return t => {
      const body = 0.92 * Math.exp(-t / 0.023) * Math.sin(tau * 356 * t)
        + 0.52 * Math.exp(-t / 0.011) * Math.sin(tau * 837 * t)
        + 0.26 * Math.exp(-t / 0.005) * Math.sin(tau * 1468 * t);
      const strike = 0.37 * noise() * Math.exp(-t / 0.0012);
      return (1 - Math.exp(-t / 0.00024)) * (body + strike);
    };
  }

  function switchClick() {
    const noise = makeNoise(83047);
    return t => {
      const snap = Math.exp(-t / 0.00064) * noise();
      const tick = Math.exp(-t / 0.00165) * Math.sin(tau * 2810 * t);
      const release = Math.max(0, t - 0.0022);
      const catchTick = Math.exp(-release / 0.0009) * Math.sin(tau * 4190 * release);
      return (1 - Math.exp(-t / 0.00008)) * (0.66 * snap + 0.64 * tick + 0.34 * catchTick);
    };
  }

  const instruments = {
    clap: { seconds: 0.11, create: handClap },
    knock: { seconds: 0.145, create: woodKnock },
    click: { seconds: 0.019, create: switchClick },
  };

  function sourceFor(kind) {
    if (!sources.has(kind)) {
      const { seconds, create } = instruments[kind];
      const synthesize = create();
      const samples = new Float32Array(Math.ceil(seconds * sampleRate));
      let peak = 0;
      for (let i = 0; i < samples.length; i++) {
        const fade = Math.min(1, (samples.length - 1 - i) / 64);
        samples[i] = synthesize(i / sampleRate) * fade;
        peak = Math.max(peak, Math.abs(samples[i]));
      }
      // Calibrate each isolated source once. Room geometry never changes this level.
      for (let i = 0; i < samples.length; i++) samples[i] *= 0.8 / peak;
      sources.set(kind, samples);
    }
    return sources.get(kind);
  }

  function render(paths, kind = 'clap', dry = false) {
    const source = sourceFor(kind);
    const arrivals = dry ? paths.filter(path => path.order === 0) : paths;
    const lastTime = arrivals.reduce((latest, path) => Math.max(latest, path.time), 0);
    const samples = new Float32Array(Math.ceil(lastTime * sampleRate) + source.length + 1);
    for (const path of arrivals) {
      const position = path.time * sampleRate;
      const offset = Math.floor(position);
      const fraction = position - offset;
      const gain = path.gain * masterGain;
      const startGain = gain * (1 - fraction);
      const nextGain = gain * fraction;
      for (let i = 0; i < source.length; i++) {
        samples[offset + i] += source[i] * startGain;
        samples[offset + i + 1] += source[i] * nextGain;
      }
    }
    // Linear below -1.5 dBFS. The smooth knee protects against coincident loud paths.
    const knee = 0.84;
    const headroom = 0.15;
    for (let i = 0; i < samples.length; i++) {
      const excess = Math.abs(samples[i]) - knee;
      if (excess > 0) {
        samples[i] = Math.sign(samples[i]) * (knee + headroom * excess / (headroom + excess));
      }
    }
    return { samples, sampleRate };
  }

  function wav({ samples, sampleRate }) {
    const pcmBytes = samples.length * 2;
    const bytes = new Uint8Array(44 + pcmBytes);
    const data = new DataView(bytes.buffer);
    function tag(offset, name) {
      for (let i = 0; i < name.length; i++) bytes[offset + i] = name.charCodeAt(i);
    }
    tag(0, 'RIFF');
    data.setUint32(4, 36 + pcmBytes, true);
    tag(8, 'WAVE');
    tag(12, 'fmt ');
    data.setUint32(16, 16, true);
    data.setUint16(20, 1, true);
    data.setUint16(22, 1, true);
    data.setUint32(24, sampleRate, true);
    data.setUint32(28, sampleRate * 2, true);
    data.setUint16(32, 2, true);
    data.setUint16(34, 16, true);
    tag(36, 'data');
    data.setUint32(40, pcmBytes, true);
    for (let i = 0; i < samples.length; i++) {
      const pcm = Math.min(32767, Math.max(-32768, Math.round(samples[i] * 32768)));
      data.setInt16(44 + 2 * i, pcm, true);
    }
    return bytes;
  }

  globalThis.RoomSound = { render, wav };
})();

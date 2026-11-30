(function (root) {
  'use strict';

  const pitches = ['C4', 'D4', 'E4', 'F4', 'G4', 'A4', 'B4', 'C5', 'D5', 'E5', 'F5', 'G5', 'A5', 'B5', 'C6'];
  const midi = [60, 62, 64, 65, 67, 69, 71, 72, 74, 76, 77, 79, 81, 83, 84];
  const songs = [
    {
      id: 'eaves', title: '雨落在檐口', description: '高处落下一滴雨，低处轻轻应一声。',
      bpm: 92, steps: 32,
      notes: [
        [0, 0], [0, 9], [2, 7], [3, 8], [4, 4], [5, 11], [7, 9],
        [8, 5], [8, 7], [10, 5], [11, 7], [12, 2], [13, 9], [15, 8],
        [16, 3], [16, 7], [18, 10], [19, 9], [20, 7], [21, 5], [23, 8],
        [24, 4], [24, 6], [26, 8], [27, 11], [28, 0], [28, 7]
      ]
    },
    {
      id: 'bird-post', title: '候鸟来信', description: '两只鸟隔着山谷交换短句，最后一起飞过山脊。',
      bpm: 108, steps: 64,
      notes: [
        [0, 4], [0, 8], [2, 11], [3, 12], [5, 11], [6, 8],
        [8, 2], [8, 9], [10, 7], [12, 4], [13, 7], [14, 8],
        [16, 0], [16, 9], [18, 12], [19, 14], [21, 12], [22, 9],
        [24, 4], [24, 11], [27, 8], [28, 6], [30, 4],
        [32, 5], [32, 7], [34, 9], [35, 12], [37, 11], [38, 9],
        [40, 0], [40, 7], [42, 5], [44, 2], [45, 5], [46, 7],
        [48, 1], [48, 8], [50, 11], [51, 12], [53, 14], [54, 12],
        [56, 4], [56, 11], [58, 9], [59, 8], [60, 4], [60, 11]
      ]
    },
    {
      id: 'midnight-local', title: '零点慢车', description: '窗外的灯一盏盏向后退，车轮低低打着拍子。',
      bpm: 76, steps: 32,
      notes: [
        [0, 5], [0, 9], [2, 2], [3, 8], [4, 5], [4, 7], [6, 2],
        [8, 3], [8, 5], [10, 0], [11, 7], [12, 3], [13, 9], [14, 0],
        [16, 4], [16, 8], [18, 1], [19, 6], [20, 4], [20, 8], [22, 1], [23, 11],
        [24, 2], [24, 9], [26, 4], [27, 8], [28, 5], [28, 7], [30, 2], [30, 5]
      ]
    }
  ];

  function stepSeconds(bpm) {
    if (!Number.isFinite(bpm) || bpm <= 0) throw new RangeError('Tempo must be positive.');
    return 30 / bpm;
  }

  const sampleRate = 32000;
  const samples = new Map();

  function validatePitch(pitch) {
    if (!Number.isInteger(pitch) || pitch < 0 || pitch >= pitches.length) {
      throw new RangeError('Pitch lies outside the 15 tines.');
    }
  }

  // Both Web Audio and the WAV writer play the same sampled tine resonance.
  function tineSample(pitch) {
    validatePitch(pitch);
    if (samples.has(pitch)) return samples.get(pitch);

    const frequency = 440 * 2 ** ((midi[pitch] - 69) / 12);
    const angularStep = 2 * Math.PI * frequency / sampleRate;
    const decay = 0.38 - 0.008 * pitch;
    const length = Math.ceil(6.5 * decay * sampleRate);
    const voice = new Float32Array(length);
    const releaseFrames = Math.round(0.045 * sampleRate);
    for (let i = 0; i < length; i++) {
      const seconds = i / sampleRate;
      const phase = i * angularStep;
      const body = Math.exp(-seconds / decay) * (Math.sin(phase) + 0.18 * Math.sin(phase * 2.003));
      const metal = 0.37 * Math.exp(-seconds / 0.095) * Math.sin(phase * 4.08);
      const attack = 0.14 * Math.exp(-seconds / 0.021) * Math.sin(phase * 6.21);
      const edge = Math.min(1, i / (0.0025 * sampleRate), (length - 1 - i) / releaseFrames);
      voice[i] = 0.19 * edge * (body + metal + attack);
    }
    samples.set(pitch, voice);
    return voice;
  }

  function shapePeak(value) {
    const knee = 0.62;
    const magnitude = Math.abs(value);
    if (magnitude <= knee) return value;
    const excess = magnitude - knee;
    const span = 0.98 - knee;
    return Math.sign(value) * (knee + excess / Math.sqrt(1 + (excess / span) ** 2));
  }

  function createInstrument() {
    let context;
    let mixBus;
    const buffers = new Map();
    const active = new Set();

    function audioContext() {
      if (!context) {
        const AudioContext = root.AudioContext || root.webkitAudioContext;
        if (!AudioContext) throw new Error('此浏览器无法播放网页音频。');
        context = new AudioContext();

        // Web Audio indexes a shaping curve over [-1, 1]. Scale the input
        // first so that even a chord above full scale reaches the soft knee.
        const inputRange = 8;
        mixBus = context.createGain();
        mixBus.gain.value = 1 / inputRange;
        const curve = new Float32Array(16385);
        for (let i = 0; i < curve.length; i++) {
          const value = (2 * i / (curve.length - 1) - 1) * inputRange;
          curve[i] = shapePeak(value);
        }
        const shaper = context.createWaveShaper();
        shaper.curve = curve;
        mixBus.connect(shaper);
        shaper.connect(context.destination);
      }
      return context;
    }

    return {
      async resume() {
        const audio = audioContext();
        if (audio.state !== 'running') await audio.resume();
      },
      now() { return context ? context.currentTime : 0; },
      strike(pitch, when) {
        validatePitch(pitch);
        const audio = audioContext();
        if (!buffers.has(pitch)) {
          const sample = tineSample(pitch);
          const buffer = audio.createBuffer(1, sample.length, sampleRate);
          buffer.getChannelData(0).set(sample);
          buffers.set(pitch, buffer);
        }
        const source = audio.createBufferSource();
        const gain = audio.createGain();
        source.buffer = buffers.get(pitch);
        source.connect(gain);
        gain.connect(mixBus);
        const voice = { source, gain };
        active.add(voice);
        source.onended = () => {
          active.delete(voice);
          source.disconnect();
          gain.disconnect();
        };
        source.start(Number.isFinite(when) ? Math.max(audio.currentTime, when) : audio.currentTime);
      },
      stop() {
        for (const { source, gain } of active) {
          const now = context.currentTime;
          gain.gain.setValueAtTime(1, now);
          gain.gain.linearRampToValueAtTime(0, now + 0.015);
          source.stop(now + 0.015);
        }
        active.clear();
      }
    };
  }

  function pcmHeader(view, frames) {
    function tag(offset, value) {
      for (let i = 0; i < value.length; i++) view.setUint8(offset + i, value.charCodeAt(i));
    }
    tag(0, 'RIFF');
    view.setUint32(4, 36 + frames * 2, true);
    tag(8, 'WAVE');
    tag(12, 'fmt ');
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, 1, true);
    view.setUint32(24, sampleRate, true);
    view.setUint32(28, sampleRate * 2, true);
    view.setUint16(32, 2, true);
    view.setUint16(34, 16, true);
    tag(36, 'data');
    view.setUint32(40, frames * 2, true);
  }

  function renderWav({ bpm, steps, notes }) {
    const framesPerStep = stepSeconds(bpm) * sampleRate;
    if (!Number.isSafeInteger(steps) || steps < 1) throw new RangeError('Invalid strip length.');
    let frames = Math.ceil(steps * framesPerStep);
    const punches = notes.map(([step, pitch]) => {
      if (!Number.isInteger(step) || step < 0 || step >= steps) {
        throw new RangeError('Punch lies outside the strip.');
      }
      const offset = Math.round(step * framesPerStep);
      const voice = tineSample(pitch);
      frames = Math.max(frames, offset + voice.length);
      return { offset, voice };
    });
    if (!Number.isSafeInteger(frames) || frames * 2 + 36 > 0xffffffff) {
      throw new RangeError('Strip exceeds WAV length limits.');
    }
    const mix = new Float32Array(frames);
    for (const { offset, voice } of punches) {
      for (let i = 0; i < voice.length; i++) mix[offset + i] += voice[i];
    }
    const bytes = new Uint8Array(44 + frames * 2);
    const view = new DataView(bytes.buffer);
    pcmHeader(view, frames);
    for (let i = 0; i < frames; i++) {
      const value = shapePeak(mix[i]);
      view.setInt16(44 + i * 2, Math.round(value * 32767), true);
    }
    return bytes;
  }

  const api = { pitches, songs, stepSeconds, createInstrument, renderWav };
  root.ChimeMusic = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(globalThis);

(function (root) {
  'use strict';

  const RATE = 44100;
  const STEPS = 8;
  const SCALES = {
    pentatonic: [0, 2, 4, 7, 9, 12, 14, 16],
    minor: [0, 2, 3, 5, 7, 8, 10, 12],
    dorian: [0, 2, 3, 5, 7, 9, 10, 12]
  };

  // Each partial has a frequency ratio, starting amplitude, and decay in seconds.
  const VOICES = {
    pluck: {
      attack: 0.003, duration: 1.20, spread: 0.004,
      partials: [[1, 0.68, 0.28], [2, 0.24, 0.16], [3, 0.16, 0.11],
        [4.004, 0.06, 0.075], [5.009, 0.05, 0.055], [7.02, 0.06, 0.032]]
    },
    mallet: {
      attack: 0.002, duration: 1.45, spread: 0.0025,
      partials: [[1, 0.82, 0.36], [3, 0.045, 0.16], [4.02, 0.25, 0.10],
        [9.88, 0.07, 0.037], [14.25, 0.027, 0.021]]
    },
    felt: {
      attack: 0.008, duration: 1.70, spread: 0.003,
      partials: [[1, 0.49, 0.44], [1.002, 0.25, 0.38], [2.001, 0.20, 0.25],
        [3.005, 0.105, 0.15], [4.011, 0.04, 0.085], [6.026, 0.018, 0.042]]
    }
  };

  const toneCache = new Map();

  function toneFor(midi, voiceName) {
    const key = voiceName + midi;
    if (toneCache.has(key)) return toneCache.get(key);
    const voice = VOICES[voiceName];
    const frequency = 440 * 2 ** ((midi - 69) / 12);
    const samples = new Float32Array(Math.ceil(voice.duration * RATE));

    // A damped sine recurrence keeps expensive trigonometry out of the audio loop.
    for (const [ratio, weight, decay] of voice.partials) {
      const radians = 2 * Math.PI * frequency * ratio / RATE;
      if (radians >= Math.PI) continue;
      const damping = Math.exp(-1 / (RATE * decay));
      const coefficient = 2 * damping * Math.cos(radians);
      const dampingSquared = damping * damping;
      let previous = -weight * Math.sin(radians) / damping;
      let current = 0;
      for (let i = 0; i < samples.length; i++) {
        samples[i] += current;
        const next = coefficient * current - dampingSquared * previous;
        previous = current;
        current = next;
      }
    }

    const attack = Math.ceil(voice.attack * RATE);
    const release = Math.ceil(0.055 * RATE);
    for (let i = 0; i < attack; i++) samples[i] *= i / attack;
    for (let i = 0; i < release; i++) samples[samples.length - 1 - i] *= i / release;
    toneCache.set(key, samples);
    return samples;
  }

  function readRow(pattern, index) {
    const voice = Object.hasOwn(VOICES, pattern.voice) ? pattern.voice : 'pluck';
    const scale = Object.hasOwn(SCALES, pattern.scale) ? pattern.scale : 'pentatonic';
    let mask = 0;
    const row = pattern.grid[index];
    for (let column = 0; column < STEPS; column++) {
      if (Number(row[column]) === 1) mask |= 1 << column;
    }
    return { index, mask, voice, scale };
  }

  function secondsPerStep(pattern) {
    const tempo = Math.min(160, Math.max(50, Number(pattern.tempo) || 100));
    return 30 / tempo;
  }

  // Playback and export use the same stereo chord, including strum, pan, and accents.
  function makeChord(row) {
    if (!row.mask) return null;
    const notes = [];
    for (let column = 0; column < STEPS; column++) {
      if (row.mask & (1 << column)) {
        const midi = 50 + SCALES[row.scale][column]; // D3 is the lowest thread.
        notes.push({ column, samples: toneFor(midi, row.voice) });
      }
    }
    const spread = Math.round(VOICES[row.voice].spread * RATE);
    const frames = notes[0].samples.length + (notes.length - 1) * spread;
    const left = new Float32Array(frames);
    const right = new Float32Array(frames);
    const accent = [1, 0.83, 0.91, 0.83, 0.96, 0.83, 0.91, 0.86][row.index];
    const gain = 0.55 * accent / (1 + 0.35 * (notes.length - 1));

    notes.forEach(({ column, samples }, order) => {
      const angle = Math.PI * (0.16 + 0.18 * column / 7);
      const leftGain = gain * Math.cos(angle);
      const rightGain = gain * Math.sin(angle);
      const offset = order * spread;
      for (let i = 0; i < samples.length; i++) {
        left[offset + i] += samples[i] * leftGain;
        right[offset + i] += samples[i] * rightGain;
      }
    });
    return { left, right };
  }

  function encodePcm(mix) {
    const buffer = new ArrayBuffer(44 + mix.length * 2);
    const view = new DataView(buffer);
    function tag(offset, value) {
      for (let i = 0; i < value.length; i++) view.setUint8(offset + i, value.charCodeAt(i));
    }
    tag(0, 'RIFF');
    view.setUint32(4, buffer.byteLength - 8, true);
    tag(8, 'WAVE');
    tag(12, 'fmt ');
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, 2, true);
    view.setUint32(24, RATE, true);
    view.setUint32(28, RATE * 4, true);
    view.setUint16(32, 4, true);
    view.setUint16(34, 16, true);
    tag(36, 'data');
    view.setUint32(40, mix.length * 2, true);
    for (let i = 0; i < mix.length; i++) {
      const value = Math.max(-1, Math.min(1, mix[i]));
      view.setInt16(44 + i * 2, Math.round(value * 32767), true);
    }
    return new Blob([buffer], { type: 'audio/wav' });
  }

  async function renderWav(pattern, cycles = 4) {
    const stepFrames = secondsPerStep(pattern) * RATE;
    const frames = Math.round(stepFrames * STEPS * cycles);
    if (!Number.isSafeInteger(cycles) || cycles < 1 || frames > (0xffffffff - 36) / 4) {
      throw new RangeError('Choose a positive cycle count that fits a PCM WAV file.');
    }
    const rows = Array.from({ length: STEPS }, (_, index) => readRow(pattern, index));
    await new Promise(resolve => setTimeout(resolve, 0));
    const chords = rows.map(makeChord);
    const mix = new Float32Array(frames * 2);
    for (let step = 0; step < STEPS * cycles; step++) {
      const chord = chords[step % STEPS];
      if (!chord) continue;
      let frame = Math.round(step * stepFrames);
      for (let i = 0; i < chord.left.length; i++) {
        if (frame === frames) frame = 0; // Carry the final release across the loop seam.
        mix[frame * 2] += chord.left[i];
        mix[frame * 2 + 1] += chord.right[i];
        frame++;
      }
    }
    return encodePcm(mix);
  }

  function createPlayer({ getPattern, onStep, onError }) {
    let active = null;

    function stop() {
      if (!active) return;
      const session = active;
      active = null;
      clearInterval(session.timer);
      for (const timer of session.cues) clearTimeout(timer);
      const { context, output } = session;
      const end = context.currentTime + 0.018;
      if (output) {
        output.gain.setValueAtTime(1, context.currentTime);
        output.gain.linearRampToValueAtTime(0, end);
      }
      for (const source of session.sources) source.stop(end);
      // Let the short fade reach the speakers before releasing the device.
      setTimeout(() => {
        if (context.state !== 'closed') context.close().catch(() => {});
      }, 30);
    }

    function bufferFor(session, row) {
      const key = row.mask + '/' + row.scale + '/' + row.voice;
      const cached = session.buffers[row.index];
      if (cached && cached.key === key) return cached.buffer;
      const chord = makeChord(row);
      let buffer = null;
      if (chord) {
        buffer = session.context.createBuffer(2, chord.left.length, RATE);
        buffer.getChannelData(0).set(chord.left);
        buffer.getChannelData(1).set(chord.right);
      }
      session.buffers[row.index] = { key, buffer };
      return buffer;
    }

    function schedule(session) {
      const context = session.context;
      const now = context.currentTime;
      if (context.state !== 'running' || session.nextTime > now + 0.085) return;
      const pattern = getPattern();
      const duration = secondsPerStep(pattern);
      if (session.nextTime < now - duration) {
        const missed = Math.ceil((now - session.nextTime) / duration);
        session.nextTime += duration * missed;
        session.index = (session.index + missed) % STEPS;
      }

      const index = session.index;
      const buffer = bufferFor(session, readRow(pattern, index));
      const start = Math.max(session.nextTime, context.currentTime + 0.002);
      if (buffer) {
        const source = context.createBufferSource();
        source.buffer = buffer;
        source.connect(session.output);
        source.onended = () => {
          source.disconnect();
          session.sources.delete(source);
        };
        source.start(start);
        session.sources.add(source);
      }
      const timer = setTimeout(() => {
        session.cues.delete(timer);
        if (active === session && onStep) onStep(index);
      }, Math.max(0, (start - context.currentTime) * 1000));
      session.cues.add(timer);
      session.nextTime = start + duration;
      session.index = (index + 1) % STEPS;
    }

    async function play() {
      if (active) return active.ready;
      const AudioContext = root.AudioContext || root.webkitAudioContext;
      if (!AudioContext) throw new Error('This browser does not support Web Audio playback.');
      const context = new AudioContext();
      const session = {
        context, output: null, sources: new Set(), cues: new Set(),
        buffers: [], index: 0, timer: null, nextTime: 0
      };
      active = session;
      session.ready = (async () => {
        try {
          if (context.state !== 'running') await context.resume();
          if (active !== session) return;
          session.output = context.createGain();
          session.output.connect(context.destination);
          session.nextTime = context.currentTime + 0.025;
          schedule(session);
          session.timer = setInterval(() => {
            try {
              if (active === session) schedule(session);
            } catch (error) {
              stop();
              if (onError) onError(error);
            }
          }, 22);
        } catch (error) {
          if (active !== session) return;
          stop();
          throw error;
        }
      })();
      return session.ready;
    }

    return { play, stop, isPlaying: () => active !== null };
  }

  root.LoomAudio = { createPlayer, renderWav };
})(globalThis);

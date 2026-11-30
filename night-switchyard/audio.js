/* Short, locally synthesized sounds for the yard controls. */
(() => {
  'use strict';

  let enabled = false;
  let context;
  let master;
  let noise;
  let generation = 0;
  const sources = new Set();
  const lastPlayed = new Map();

  function prepare() {
    if (context) return true;
    const Audio = globalThis.AudioContext || globalThis.webkitAudioContext;
    if (!Audio) return false;
    context = new Audio();
    master = context.createGain();
    master.gain.value = 0.32;
    master.connect(context.destination);
    noise = context.createBuffer(1, Math.ceil(context.sampleRate * 0.6), context.sampleRate);
    const samples = noise.getChannelData(0);
    for (let i = 0; i < samples.length; i++) samples[i] = Math.random() * 2 - 1;
    return true;
  }

  function sound(source, filter, start, duration, level, attack) {
    const envelope = context.createGain();
    envelope.gain.setValueAtTime(0.0001, start);
    envelope.gain.exponentialRampToValueAtTime(level, start + attack);
    envelope.gain.exponentialRampToValueAtTime(0.0001, start + duration);
    if (filter) {
      source.connect(filter);
      filter.connect(envelope);
    } else {
      source.connect(envelope);
    }
    envelope.connect(master);
    sources.add(source);
    source.onended = () => {
      sources.delete(source);
      source.disconnect();
      if (filter) filter.disconnect();
      envelope.disconnect();
    };
    source.start(start);
    source.stop(start + duration + 0.003);
  }

  function tone(start, from, to, duration, level, waveform = 'sine', attack = 0.004) {
    const oscillator = context.createOscillator();
    oscillator.type = waveform;
    oscillator.frequency.setValueAtTime(from, start);
    oscillator.frequency.exponentialRampToValueAtTime(to, start + duration);
    sound(oscillator, null, start, duration, level, attack);
  }

  function friction(start, frequency, duration, level, attack = 0.002) {
    const source = context.createBufferSource();
    source.buffer = noise;
    const filter = context.createBiquadFilter();
    filter.type = 'bandpass';
    filter.frequency.value = frequency;
    filter.Q.value = 0.7;
    sound(source, filter, start, duration, level, attack);
  }

  function latch(start, level = 1) {
    friction(start, 1650, 0.032, 0.22 * level);
    tone(start + 0.006, 520, 250, 0.055, 0.17 * level, 'triangle');
  }

  function shunt(start, pulling) {
    const couple = pulling ? start + 0.035 : start + 0.34;
    friction(start + 0.025, 310, 0.43, 0.35, 0.055);
    tone(start + 0.015, pulling ? 62 : 90, pulling ? 92 : 58, 0.42, 0.24, 'triangle', 0.045);
    for (let i = 0; i < 3; i++) friction(start + 0.1 + i * 0.079, 1050, 0.028, 0.075);
    latch(couple, 1.15);
    tone(couple + 0.016, 215, 76, 0.17, 0.26);
  }

  const cues = {
    select: start => latch(start, 0.68),
    pull: start => shunt(start, true),
    push: start => shunt(start, false),
    undo(start) {
      latch(start, 0.6);
      tone(start + 0.06, 295, 160, 0.09, 0.15, 'triangle');
    },
    complete(start) {
      // Two station bell strikes with a quiet, inharmonic upper partial.
      for (const [delay, pitch] of [[0, 523.25], [0.17, 783.99]]) {
        tone(start + delay, pitch, pitch, 0.47, 0.19);
        tone(start + delay, pitch * 2.68, pitch * 2.68, 0.12, 0.035);
      }
    }
  };

  function setEnabled(value) {
    const next = Boolean(value);
    if (next === enabled) return enabled;
    generation++;
    lastPlayed.clear();
    try {
      if (next) {
        enabled = prepare();
        if (enabled) {
          master.gain.value = 0.32;
          // Resume during the click, while browser user activation is available.
          context.resume().catch(() => {});
        }
      } else {
        enabled = false;
        master.gain.value = 0;
        for (const source of sources) {
          try { source.stop(); } catch { /* Already finished. */ }
        }
        context.suspend().catch(() => {});
      }
    } catch {
      enabled = false;
    }
    return enabled;
  }

  function play(type) {
    if (!enabled || !Object.hasOwn(cues, type)) return;
    const now = performance.now();
    const minimumGap = type === 'complete' ? 800 : 45;
    if (now - (lastPlayed.get(type) ?? -Infinity) < minimumGap) return;
    lastPlayed.set(type, now);
    const token = generation;
    function emit() {
      if (!enabled || token !== generation || context.state !== 'running' || performance.now() - now > 250) return;
      cues[type](context.currentTime + 0.008);
    }
    try {
      if (context.state === 'running') emit();
      else context.resume().then(emit).catch(() => {});
    } catch { /* Audio device changes must not interrupt a move. */ }
  }

  globalThis.YardAudio = { setEnabled, play, get enabled() { return enabled; } };
})();

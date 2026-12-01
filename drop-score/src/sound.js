(function () {
  'use strict';

  const rate = 44100;
  const maxSeconds = 60;
  const tailFrames = Math.round(1.8 * rate);
  const pitches = Object.freeze(['C4', 'D4', 'E4', 'G4', 'A4', 'C5', 'D5', 'E5']);
  const midi = [60, 62, 64, 67, 69, 72, 74, 76];
  const voices = [];

  // A damped resonator obeys a two-sample recurrence. Its phase starts at
  // zero at contact. Upper bending modes lose energy faster than the body.
  function addMode(target, frequency, seconds, amplitude) {
    const angle = 2 * Math.PI * frequency / rate;
    const decay = Math.exp(-1 / (seconds * rate));
    const feedback = 2 * decay * Math.cos(angle);
    const damping = decay * decay;
    let previous = 0;
    let current = amplitude * decay * Math.sin(angle);
    for (let i = 1; i < target.length; i++) {
      target[i] += current;
      const next = feedback * current - damping * previous;
      previous = current;
      current = next;
    }
  }

  function getVoice(pitch) {
    if (voices[pitch]) return voices[pitch];
    const frequency = 440 * 2 ** ((midi[pitch] - 69) / 12);
    const body = new Float32Array(tailFrames);
    const upper = new Float32Array(tailFrames);
    const sustain = (440 / frequency) ** 0.25;
    addMode(body, frequency, 0.29 * sustain, 0.83);
    addMode(body, frequency * 1.005, 0.18 * sustain, 0.17);
    addMode(upper, frequency * 3.96, 0.12 * sustain, 0.44);
    addMode(upper, frequency * 9.17, 0.042 * sustain, 0.17);

    const attack = Math.round(rate * 0.0023);
    const release = Math.round(rate * 0.024);
    for (let i = 0; i < attack; i++) {
      const gain = 0.5 - 0.5 * Math.cos(Math.PI * i / attack);
      body[i] *= gain;
      upper[i] *= gain;
    }
    for (let i = 0; i < release; i++) {
      const index = tailFrames - 1 - i;
      const gain = 0.5 - 0.5 * Math.cos(Math.PI * i / release);
      body[index] *= gain;
      upper[index] *= gain;
    }
    voices[pitch] = { body, upper };
    return voices[pitch];
  }

  function audible(hit) {
    return hit && Number.isFinite(hit.t) && hit.t >= 0 && hit.t <= maxSeconds &&
      Number.isInteger(hit.pitch) && hit.pitch >= 0 && hit.pitch < pitches.length &&
      Number.isFinite(hit.strength) && hit.strength > 0;
  }

  // Use the same sample boundaries for the score ruler, player and file.
  function frameCount(hits = [], duration = 0) {
    const seconds = Number.isFinite(duration) ? Math.min(maxSeconds, Math.max(0, duration)) : 0;
    let frames = Math.ceil(seconds * rate);
    for (const hit of hits) {
      if (audible(hit)) frames = Math.max(frames, Math.round(hit.t * rate) + tailFrames);
    }
    return frames;
  }

  function render(hits = [], duration = 0) {
    const frames = frameCount(hits, duration);
    const samples = new Float32Array(frames);
    for (const hit of hits) {
      if (!audible(hit)) continue;
      const start = Math.round(hit.t * rate);
      const pitch = hit.pitch;
      const strength = Math.min(1, hit.strength);
      const { body, upper } = getVoice(pitch);
      const volume = 0.4 * strength ** 0.77;
      const brightness = volume * (0.1 + 0.9 * strength);
      for (let i = 0; i < tailFrames; i++) {
        samples[start + i] += body[i] * volume + upper[i] * brightness;
      }
    }

    // Leave a quiet note's waveform intact. Compress only peaks created
    // by overlapping bars, with a continuous slope at the knee.
    for (let i = 0; i < frames; i++) {
      const excess = Math.abs(samples[i]) - 0.68;
      if (excess > 0) samples[i] = Math.sign(samples[i]) * (0.68 + 0.30 * excess / (0.30 + excess));
    }
    return samples;
  }

  function toWav(samples) {
    if (!Number.isSafeInteger(samples.length) || samples.length < 0 || samples.length > rate * maxSeconds + tailFrames) {
      throw new RangeError('PCM exceeds the maximum score length');
    }
    const dataSize = samples.length * 2;
    const bytes = new Uint8Array(44 + dataSize);
    const view = new DataView(bytes.buffer);
    function tag(offset, value) {
      for (let i = 0; i < value.length; i++) bytes[offset + i] = value.charCodeAt(i);
    }
    tag(0, 'RIFF');
    view.setUint32(4, 36 + dataSize, true);
    tag(8, 'WAVEfmt ');
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, 1, true);
    view.setUint32(24, rate, true);
    view.setUint32(28, rate * 2, true);
    view.setUint16(32, 2, true);
    view.setUint16(34, 16, true);
    tag(36, 'data');
    view.setUint32(40, dataSize, true);
    for (let i = 0; i < samples.length; i++) {
      const sample = Math.max(-1, Math.min(1, samples[i]));
      view.setInt16(44 + i * 2, Math.round(sample * (sample < 0 ? 32768 : 32767)), true);
    }
    return bytes;
  }

  const sound = Object.freeze({ rate, pitches, frameCount, render, toWav });
  if (typeof module !== 'undefined' && module.exports) module.exports = sound;
  else globalThis.DropSound = sound;
})();

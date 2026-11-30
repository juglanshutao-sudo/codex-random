(() => {
  "use strict";

  const stations = [
    { pitch: 180, calls: [[0, 1.04]] },
    { pitch: 240, calls: [[0, 0.30], [0.62, 0.30]] },
    { pitch: 320, calls: [[0, 0.30], [0.62, 1.04]] }
  ];
  const voices = new Set();
  let context;
  let muted = false;
  let active;
  let revision = 0;

  function dispose(voice) {
    if (!voices.delete(voice)) return;
    if (active === voice) active = null;
    clearTimeout(voice.timer);
    for (const source of voice.sources) {
      source.onended = null;
      try { source.stop(); } catch { /* Source already ended. */ }
    }
    for (const node of voice.nodes) node.disconnect();
  }

  function stop() {
    revision++;
    if (!active) return;
    const voice = active;
    active = null;
    if (context.state !== "running") {
      dispose(voice);
      return;
    }
    const now = context.currentTime;
    voice.output.gain.setValueAtTime(voice.output.gain.value, now);
    voice.output.gain.linearRampToValueAtTime(0, now + 0.014);
    voice.timer = setTimeout(() => dispose(voice), 40);
  }

  function silence() {
    revision++;
    for (const voice of voices) dispose(voice);
  }

  async function enable() {
    const Audio = window.AudioContext || window.webkitAudioContext;
    if (!Audio || document.hidden) return false;
    try {
      if (!context || context.state === "closed") {
        context = new Audio();
        context.onstatechange = () => {
          if (context.state !== "running") silence();
        };
      }
      if (context.state !== "running") await context.resume();
      return context.state === "running" && !document.hidden;
    } catch {
      return false;
    }
  }

  function suspend() {
    silence();
    if (context && context.state === "running") {
      context.suspend().catch(() => {});
    }
  }

  document.addEventListener("visibilitychange", () => {
    if (document.hidden) suspend();
  });
  window.addEventListener("pagehide", suspend);

  function setMuted(value) {
    muted = Boolean(value);
    if (muted) stop();
  }

  function keep(voice, node) {
    voice.nodes.push(node);
    return node;
  }

  function gain(voice, value) {
    const node = keep(voice, context.createGain());
    node.gain.value = value;
    return node;
  }

  function spatialize(voice, input, pan) {
    if (context.createStereoPanner) {
      const panner = keep(voice, context.createStereoPanner());
      panner.pan.value = pan;
      input.connect(panner);
      panner.connect(voice.output);
      return;
    }
    const merger = keep(voice, context.createChannelMerger(2));
    const angle = (pan + 1) * Math.PI / 4;
    [Math.cos(angle), Math.sin(angle)].forEach((level, channel) => {
      const speaker = gain(voice, level);
      input.connect(speaker);
      speaker.connect(merger, 0, channel);
    });
    merger.connect(voice.output);
  }

  function oscillator(voice, target, type, from, to, at, settle, end) {
    const source = keep(voice, context.createOscillator());
    source.type = type;
    source.frequency.setValueAtTime(from, at);
    source.frequency.exponentialRampToValueAtTime(to, at + settle);
    source.connect(target);
    voice.sources.push(source);
    source.start(at);
    source.stop(end);
    return source;
  }

  function playHorn(voice, station, relative, distance) {
    const near = Math.exp(-Math.max(distance, 0) / 475);
    const front = (1 + Math.cos(relative)) / 2;
    const volume = (0.20 + 0.26 * near) * (0.61 + 0.39 * front);
    const filter = keep(voice, context.createBiquadFilter());
    filter.type = "lowpass";
    filter.frequency.value = (620 + 1250 * near) * (0.36 + 0.64 * front);
    filter.Q.value = 0.56;
    const mix = gain(voice, volume);
    filter.connect(mix);

    // One soft reflection gives the horn a finite tail and preserves its bearing.
    const reflection = keep(voice, context.createDelay(0.3));
    reflection.delayTime.value = 0.158;
    const echoLevel = gain(voice, 0.095);
    filter.connect(reflection);
    reflection.connect(echoLevel);
    echoLevel.connect(mix);
    spatialize(voice, mix, Math.sin(relative) * 0.91);

    const start = context.currentTime + 0.012;
    for (const [offset, duration] of station.calls) {
      const at = start + offset;
      const release = at + duration;
      const tail = release + 0.14;
      const envelope = gain(voice, 0);
      envelope.gain.setValueAtTime(0, at);
      envelope.gain.linearRampToValueAtTime(0.88, at + 0.061);
      envelope.gain.linearRampToValueAtTime(1, at + 0.13);
      envelope.gain.linearRampToValueAtTime(0.89, release);
      envelope.gain.exponentialRampToValueAtTime(0.001, tail);
      envelope.gain.linearRampToValueAtTime(0, tail + 0.006);
      envelope.connect(filter);
      const partials = [
        ["triangle", 1, 0.58],
        ["sawtooth", 1.003, 0.26],
        ["sine", 2, 0.16]
      ];
      for (const [type, ratio, level] of partials) {
        const partial = gain(voice, level);
        partial.connect(envelope);
        const pitch = station.pitch * ratio;
        oscillator(voice, partial, type, pitch * 0.982, pitch, at, 0.13, tail + 0.18);
      }
    }
  }

  function arrival(voice, station) {
    const start = context.currentTime + 0.012;
    const bus = gain(voice, 0.20);
    spatialize(voice, bus, 0);
    [1, 1.25, 1.5].forEach((ratio, i) => {
      const at = start + i * 0.17;
      const end = at + 0.72;
      const envelope = gain(voice, 0);
      envelope.gain.setValueAtTime(0, at);
      envelope.gain.linearRampToValueAtTime(0.76, at + 0.014);
      envelope.gain.exponentialRampToValueAtTime(0.001, end);
      envelope.gain.linearRampToValueAtTime(0, end + 0.008);
      envelope.connect(bus);
      const pitch = station.pitch * 2 * ratio;
      oscillator(voice, envelope, "sine", pitch * 1.004, pitch, at, 0.075, end + 0.009);
      const overtone = gain(voice, 0.09);
      overtone.connect(envelope);
      oscillator(voice, overtone, "sine", pitch * 2, pitch * 2, at, 0.01, end + 0.009);
    });
  }

  async function perform(schedule) {
    stop();
    const id = revision;
    if (!context || muted || document.hidden) return false;
    let voice;
    try {
      if (context.state !== "running" && !(await enable())) return false;
      if (revision !== id || document.hidden || muted) return false;
      voice = { sources: [], nodes: [], timer: null };
      voices.add(voice);
      active = voice;
      voice.output = gain(voice, 1);
      voice.output.connect(context.destination);
      schedule(voice);
      const last = voice.sources[voice.sources.length - 1];
      last.onended = () => dispose(voice);
      return true;
    } catch {
      if (voice) dispose(voice);
      return false;
    }
  }

  function playSignal({stationIndex, bearing = 0, heading = 0, distance = 0} = {}) {
    const station = stations[stationIndex];
    if (!station || ![bearing, heading, distance].every(Number.isFinite)) return false;
    const relative = (bearing - heading) * Math.PI / 180;
    return perform(voice => playHorn(voice, station, relative, distance));
  }

  function discover(stationIndex) {
    const station = stations[stationIndex];
    return station ? perform(voice => arrival(voice, station)) : false;
  }

  window.FogRadio = Object.freeze({ enable, setMuted, playSignal, discover, stop });
})();

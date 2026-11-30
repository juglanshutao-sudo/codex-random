/* A punched column sounds a chord on the fifteen tines, from C4 to C6. */
(function (root) {
  'use strict';

  const RATE = 44100;
  const MIDI_PITCHES = [60, 62, 64, 65, 67, 69, 71, 72, 74, 76, 77, 79, 81, 83, 84];
  const SAMPLES = new Map();
  const STRUM_FRAMES = Math.round(0.0012 * RATE);
  const TAU = Math.PI * 2;

  function pitchesInColumn(pitches) {
    if (!Array.isArray(pitches)) return [];
    return [...new Set(pitches.filter(row => Number.isInteger(row) && row >= 0 && row < MIDI_PITCHES.length))]
      .sort((a, b) => a - b);
  }

  function readScore(score) {
    const bpm = Number(score.bpm);
    return {
      title: String(score.title || '未命名纸带'),
      bpm: Number.isFinite(bpm) ? Math.max(30, Math.min(300, bpm)) : 100,
      steps: Array.from({ length: 32 }, (_, index) => pitchesInColumn(score.steps?.[index]))
    };
  }

  // A damped oscillator recurrence avoids trigonometry in the sample loop.
  function addMode(signal, hz, amplitude, decay) {
    if (hz >= RATE * 0.46) return;
    const omega = TAU * hz / RATE;
    const radius = Math.exp(-1 / (RATE * decay));
    const previousFactor = radius * radius;
    const currentFactor = 2 * radius * Math.cos(omega);
    const end = Math.min(signal.length, Math.ceil(decay * 10 * RATE));
    let previous = 0;
    let current = amplitude * Math.sin(omega) * radius;
    for (let i = 1; i < end; i++) {
      signal[i] += current;
      const next = current * currentFactor - previous * previousFactor;
      previous = current;
      current = next;
    }
  }

  function tine(row) {
    if (SAMPLES.has(row)) return SAMPLES.get(row);
    const position = row / 14;
    const tuningCents = 1.7 * Math.sin(row * 2.4 + 0.5);
    const hz = 440 * Math.pow(2, (MIDI_PITCHES[row] - 69 + tuningCents / 100) / 12);
    const decay = 0.60 - 0.23 * position;
    const frames = Math.ceil((7 * decay + 0.12) * RATE);
    const dry = new Float32Array(frames);

    // The tine flexes against the comb. Its brighter bending mode near 6.27f
    // dies out quickly, while weak coupling gives the sustained tone a beat.
    addMode(dry, hz, 0.31, decay);
    addMode(dry, hz * (1.0022 + 0.0009 * position), 0.075, decay * 0.82);
    addMode(dry, hz * 1.999, 0.043, 0.18);
    addMode(dry, hz * 3.012, 0.049, 0.15);
    addMode(dry, hz * 6.269, 0.105 - 0.033 * position, 0.105);
    addMode(dry, hz * 6.307, 0.033, 0.083);
    addMode(dry, hz * 17.54, 0.014, 0.026);
    addMode(dry, 611 + 29 * position, 0.022, 0.026);
    addMode(dry, 1126 - 24 * position, 0.013, 0.018);

    // The pin releases the tine with a brief, reproducible contact noise.
    let seed = (row + 1) * 1973;
    let previousNoise = 0;
    const clickEnd = Math.ceil(RATE * 0.035);
    const attackFrames = Math.ceil(RATE * 0.003);
    for (let i = 0; i < clickEnd; i++) {
      seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
      const noise = seed / 2147483648 - 1;
      const click = (noise - previousNoise) * 0.029 * Math.exp(-i / (0.0035 * RATE));
      dry[i] = dry[i] * Math.min(1, i / attackFrames) + click * Math.min(1, i / 12);
      previousNoise = noise;
    }

    const left = new Float32Array(frames);
    const right = new Float32Array(frames);
    const leftGain = Math.cos((0.37 + 0.26 * position) * Math.PI / 2);
    const rightGain = Math.sin((0.37 + 0.26 * position) * Math.PI / 2);
    // Low-level reflections from the case give the compact soundboard a width.
    const leftDelay = Math.round(0.017 * RATE);
    const rightDelay = Math.round(0.023 * RATE);
    const lastDelay = Math.round(0.041 * RATE);
    for (let i = 0; i < frames; i++) {
      const late = i >= lastDelay ? dry[i - lastDelay] * 0.034 : 0;
      const fade = Math.min(1, (frames - 1 - i) / 300);
      left[i] = (dry[i] * leftGain + (i >= leftDelay ? dry[i - leftDelay] * 0.069 : 0) + late) * fade;
      right[i] = (dry[i] * rightGain + (i >= rightDelay ? dry[i - rightDelay] * 0.073 : 0) + late) * fade;
    }
    const sample = { left, right, frames };
    SAMPLES.set(row, sample);
    return sample;
  }

  function softLimit(value) {
    return value / Math.sqrt(1 + value * value);
  }

  function createPlayer() {
    let context;
    let mix;
    const buffers = new Map();
    const active = new Set();

    function open() {
      if (context) return;
      const Context = root.AudioContext || root.webkitAudioContext;
      if (!Context) throw new Error('此浏览器不支持 Web Audio');
      context = new Context();
      mix = context.createGain();
      mix.gain.value = 0.125;
      const limiter = context.createWaveShaper();
      const curve = new Float32Array(8193);
      for (let i = 0; i < curve.length; i++) {
        curve[i] = softLimit((2 * i / (curve.length - 1) - 1) * 8);
      }
      limiter.curve = curve;
      mix.connect(limiter);
      limiter.connect(context.destination);
    }

    function bufferFor(row) {
      if (buffers.has(row)) return buffers.get(row);
      const sample = tine(row);
      const buffer = context.createBuffer(2, sample.frames, RATE);
      buffer.getChannelData(0).set(sample.left);
      buffer.getChannelData(1).set(sample.right);
      buffers.set(row, buffer);
      return buffer;
    }

    return {
      async resume() {
        open();
        if (context.state !== 'running') await context.resume();
      },
      now() { return context?.currentTime || 0; },
      play(pitches, when, strength = 1) {
        const chord = pitchesInColumn(pitches);
        if (!chord.length) return;
        open();
        // Finish first-use synthesis before setting the chord's attack time.
        const sounds = chord.map(bufferFor);
        const start = Math.max(context.currentTime, Number.isFinite(when) ? when : 0);
        const level = Number.isFinite(strength) ? Math.max(0, Math.min(2, strength)) : 1;
        sounds.forEach((buffer, index) => {
          const source = context.createBufferSource();
          const gain = context.createGain();
          gain.gain.value = level;
          source.buffer = buffer;
          source.connect(gain);
          gain.connect(mix);
          const voice = { source, gain, level };
          active.add(voice);
          source.onended = () => {
            active.delete(voice);
            source.disconnect();
            gain.disconnect();
          };
          source.start(start + index * STRUM_FRAMES / RATE);
        });
      },
      stop() {
        for (const voice of active) {
          const now = context.currentTime;
          voice.gain.gain.setValueAtTime(voice.level, now);
          voice.gain.gain.linearRampToValueAtTime(0, now + 0.012);
          voice.source.stop(now + 0.012);
        }
        active.clear();
      }
    };
  }

  function makeWav(score) {
    const { bpm, steps } = readScore(score);
    const secondsPerColumn = 30 / bpm;
    const events = [];
    let frames = Math.ceil(steps.length * secondsPerColumn * RATE);
    steps.forEach((chord, column) => {
      chord.forEach((row, index) => {
        const start = Math.round(column * secondsPerColumn * RATE) + index * STRUM_FRAMES;
        const sample = tine(row);
        events.push({ start, sample });
        frames = Math.max(frames, start + sample.frames);
      });
    });
    const left = new Float32Array(frames);
    const right = new Float32Array(frames);
    for (const { start, sample } of events) {
      for (let i = 0; i < sample.frames; i++) {
        left[start + i] += sample.left[i];
        right[start + i] += sample.right[i];
      }
    }

    const buffer = new ArrayBuffer(44 + 4 * frames);
    const view = new DataView(buffer);
    const bytes = new Uint8Array(buffer);
    bytes.set([82, 73, 70, 70], 0); // RIFF
    view.setUint32(4, buffer.byteLength - 8, true);
    bytes.set([87, 65, 86, 69, 102, 109, 116, 32], 8); // WAVE + fmt
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, 2, true);
    view.setUint32(24, RATE, true);
    view.setUint32(28, RATE * 4, true);
    view.setUint16(32, 4, true);
    view.setUint16(34, 16, true);
    bytes.set([100, 97, 116, 97], 36); // data
    view.setUint32(40, 4 * frames, true);
    for (let i = 0; i < frames; i++) {
      view.setInt16(44 + 4 * i, Math.round(32767 * softLimit(left[i])), true);
      view.setInt16(46 + 4 * i, Math.round(32767 * softLimit(right[i])), true);
    }
    return new Blob([buffer], { type: 'audio/wav' });
  }

  function variableLength(value) {
    const bytes = [value & 127];
    while ((value >>>= 7) > 0) bytes.unshift((value & 127) | 128);
    return bytes;
  }

  function makeMidi(score) {
    const { title, bpm, steps } = readScore(score);
    const quarter = 480;
    const eighth = quarter / 2;
    const micros = Math.round(60000000 / bpm);
    const name = new TextEncoder().encode(title.slice(0, 256));
    const track = [];
    let lastTick = 0;
    function writeAt(tick, ...message) {
      track.push(...variableLength(tick - lastTick), ...message);
      lastTick = tick;
    }
    writeAt(0, 0xff, 3, ...variableLength(name.length), ...name);
    writeAt(0, 0xff, 0x51, 3, micros >> 16, (micros >> 8) & 255, micros & 255);
    writeAt(0, 0xff, 0x58, 4, 4, 2, 24, 8);
    writeAt(0, 0xc0, 10); // General MIDI music box, zero-based program 10.
    steps.forEach((chord, column) => {
      const tick = column * eighth;
      for (const row of chord) writeAt(tick, 0x90, MIDI_PITCHES[row], 88);
      for (const row of chord) writeAt(tick + 210, 0x80, MIDI_PITCHES[row], 0);
    });
    writeAt(steps.length * eighth, 0xff, 0x2f, 0);
    const header = new Uint8Array([
      77, 84, 104, 100, 0, 0, 0, 6, 0, 0, 0, 1, quarter >> 8, quarter & 255,
      77, 84, 114, 107, track.length >>> 24, track.length >>> 16, track.length >>> 8, track.length
    ]);
    return new Blob([header, new Uint8Array(track)], { type: 'audio/midi' });
  }

  function makeStrip(input) {
    const score = readScore(input);
    const notes = ['C4', 'D4', 'E4', 'F4', 'G4', 'A4', 'B4', 'C5', 'D5', 'E5', 'F5', 'G5', 'A5', 'B5', 'C6'];
    const xmlEntities = {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&apos;'};
    const safeTitle = Array.from(score.title || '未命名乐曲').filter(character => {
      const code = character.codePointAt(0);
      return (code >= 32 && code <= 0xd7ff) || (code >= 0xe000 && code <= 0xfffd) || code >= 0x10000;
    }).join('');
    const escapeText = text => text.replace(/[&<>"']/g, character => xmlEntities[character]);
    let shortTitle = '';
    let titleWidth = 0;
    for (const character of safeTitle) {
      titleWidth += character.codePointAt(0) < 256 ? 0.68 : 1;
      if (titleWidth > 26) {
        shortTitle += '…';
        break;
      }
      shortTitle += character;
    }

    const stripLeft = 39;
    const columnWidth = 14;
    const stripWidth = 16 * columnWidth;
    const rowY = pitch => (17 + (14 - pitch) * 3.45).toFixed(2);

    function renderHalf(half) {
      const parts = [`<g transform="translate(0 ${half ? 112 : 33})" aria-label="第 ${half + 1} 段纸带">
        <text x="12" y="6" class="serial">0${half + 1}</text>
        <text x="12" y="11" class="small">纸带</text>
        <path class="cut" d="M39 6 H263 V70 H39 Z"/>
        <path class="accent-rule" d="M39 4.2 h112 M151 4.2 h112"/>
        <text x="270" y="10" class="small">行进</text>
        <path class="arrow" d="M270 13.2 h12 m-3 -1.8 3 1.8 -3 1.8"/>
      `];

      for (let bar = 0; bar < 2; bar++) {
        parts.push(`<text x="${stripLeft + bar * 8 * columnWidth}" y="2.6" class="bar">第 ${half * 2 + bar + 1} 小节</text>`);
      }
      for (let pitch = 0; pitch < 15; pitch++) {
        const y = rowY(pitch);
        const isC = pitch % 7 === 0;
        parts.push(`<path d="M${stripLeft} ${y} h${stripWidth}" class="${isC ? 'octave-rule' : 'row-rule'}"/>
          <text x="36.6" y="${y}" dy=".87" text-anchor="end" class="pitch${isC ? ' octave' : ''}">${notes[pitch]}</text>`);
      }
      for (let column = 0; column < 16; column++) {
        const x = stripLeft + columnWidth * (column + 0.5);
        const barStart = column % 8 === 0;
        const onBeat = column % 2 === 0;
        if (column > 0 && onBeat) {
          parts.push(`<path d="M${x - columnWidth / 2} 7.3 v61.4" class="${barStart ? 'bar-rule' : 'beat-rule'}"/>`);
        }
        parts.push(`<path d="M${x} 13.7 v53.1" class="center-rule"/>
          <text x="${x}" y="11.2" text-anchor="middle" class="${onBeat ? 'count' : 'subcount'}">${onBeat ? column / 2 % 4 + 1 : '+'}</text>`);
        for (const pitch of score.steps[half * 16 + column]) {
          parts.push(`<circle class="hole" cx="${x}" cy="${rowY(pitch)}" r="1.14"/>`);
        }
      }
      parts.push('</g>');
      return parts.join('\n');
    }

    const svg = `<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" xml:lang="zh-CN" width="297mm" height="210mm" viewBox="0 0 297 210" role="img" aria-labelledby="strip-title strip-desc">
  <title id="strip-title">${escapeText(safeTitle)} · 自制纸带</title>
  <desc id="strip-desc">十五音音乐盒纸带。两段各十六格，由左至右，每格为八分音符。实心圆表示打孔位置。</desc>
  <style>
    text {font-family:"Noto Sans CJK SC","PingFang SC","Microsoft YaHei",sans-serif;fill:#302f29}
    path {fill:none}
    .title,.serial {font-family:"Noto Serif CJK SC","Songti SC","SimSun",serif}
    .title {font-size:6.5px;font-weight:600}
    .serial {font-size:6px;fill:#8c5636}
    .kicker,.bar {font-size:2.8px;font-weight:600}
    .kicker {letter-spacing:.5px;fill:#835031}
    .small,.footer {font-size:2.7px}
    .small,.subcount {fill:#625d53}
    .pitch,.count,.subcount,.meta {font-family:"DejaVu Sans Mono","Courier New",monospace}
    .pitch {font-size:2.45px}
    .octave,.count {font-weight:700}
    .count,.subcount {font-size:2.65px}
    .meta {font-size:3.2px}
    .rule {stroke:#373b34;stroke-width:.32}
    .arrow,.accent-rule {stroke:#8b5737;stroke-width:.32}
    .cut {stroke:#403e35;stroke-width:.32;stroke-dasharray:2 1.1}
    .row-rule {stroke:#c5c2b8;stroke-width:.18}
    .octave-rule {stroke:#8f8d81;stroke-width:.22}
    .beat-rule {stroke:#b6b1a3;stroke-width:.22}
    .bar-rule {stroke:#7d7866;stroke-width:.38}
    .center-rule {stroke:#c8c6bd;stroke-width:.18;stroke-dasharray:.35 1}
    .hole {fill:#242b26}
    @page {size:A4 landscape;margin:0}
  </style>
  <rect width="297" height="210" fill="white"/>
  <g transform="translate(16.5 16)" aria-hidden="true">
    <circle r="5.4" fill="none" stroke="#8b5737" stroke-width=".4"/>
    <circle r="4.5" fill="none" stroke="#8b5737" stroke-width=".17"/>
    <path d="M-2.7 1.9 v-3.8 M-1.35 2.5 v-5 M0 3.1 v-6.2 M1.35 2.5 v-5 M2.7 1.9 v-3.8" stroke="#8b5737" stroke-width=".58" stroke-linecap="round"/>
  </g>
  <text x="25" y="12.4" class="kicker">纸带乐谱</text>
  <text x="25" y="21.1" class="title">${escapeText(shortTitle)}</text>
  <text x="284" y="13.8" text-anchor="end" class="bar">15 音自然音阶 · 自制纸带</text>
  <text x="284" y="20.7" text-anchor="end" class="meta">4/4  ·  ${Number(score.bpm)} BPM</text>
  <path class="rule" d="M11 26 H286"/>
  ${renderHalf(0)}
  ${renderHalf(1)}
  <path class="rule" d="M11 187.5 H286"/>
  <circle cx="13" cy="193.4" r="1.14" class="hole-key"/>
  <text x="16.3" y="194.3" class="footer">圆点打孔</text>
  <path class="cut" d="M43 193.4 h9"/>
  <text x="55" y="194.3" class="footer">沿虚线裁切，依次拼接两段。每格为八分音符。</text>
  <text x="12" y="201" class="small">A4 横向 · 按实际大小打印</text>
  <path class="rule" d="M263 191.5 v3 m0 -1.5 h20 m0 -1.5 v3"/>
  <text x="273" y="200.2" text-anchor="middle" class="meta">20 mm</text>
</svg>`;
    return new Blob([svg], {type: 'image/svg+xml;charset=utf-8'});
  }

  const instrument = { createPlayer, makeWav, makeMidi, makeStrip };
  if (typeof module === 'object' && module.exports) module.exports = instrument;
  else root.PianolaInstrument = instrument;
})(typeof window === 'object' ? window : globalThis);

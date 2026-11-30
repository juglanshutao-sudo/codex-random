(() => {
  'use strict';

  const cues = {
    ferry: [
      { id: 'horn', target: 'B', description: '一声低沉的长鸣慢慢远去，底下有水声。', duration: 2.5 },
      { id: 'punch', target: 'F', description: '纸窸窣了一下，紧接着咔嗒两声，一重一轻。', duration: 1.55 },
    ],
    cinema: [
      { id: 'tins', target: 'V', description: '几声钝响由远到近，上面叠着空铁皮的叮当声。', duration: 2.1 },
      {
        id: 'flap',
        target: 'D',
        description: '细细的嗡声里啪地一响，接着一阵轻快的扑棱声。',
        duration: 2.25,
      },
    ],
    press: [
      {
        id: 'rollers',
        target: 'J',
        description: '低处轰隆隆作响，一串有节奏的哐当声从中滚过。',
        duration: 2.45,
      },
      {
        id: 'pencil',
        target: 'W',
        description: '几下短短的沙沙声，绕了一个长圈，末尾轻轻一点。',
        duration: 1.85,
      },
    ],
  };

  let active = null;

  // A short repeatable noise recording supplies the grain for the six textures.
  function makeNoise(context) {
    const buffer = context.createBuffer(1, context.sampleRate, context.sampleRate);
    const samples = buffer.getChannelData(0);
    let seed = 41537;
    for (let index = 0; index < samples.length; index += 1) {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      samples[index] = seed / 2147483648 - 1;
    }
    return buffer;
  }

  function instruments(context, output) {
    const start = context.currentTime + 0.025;
    const noiseBuffer = makeNoise(context);

    function envelope(source, at, length, level, attack, hold, tail) {
      const gain = context.createGain();
      const time = start + at;
      gain.gain.setValueAtTime(0, time);
      gain.gain.linearRampToValueAtTime(level, time + attack);
      gain.gain.setValueAtTime(level, time + attack + hold);
      gain.gain.exponentialRampToValueAtTime(level * tail, time + length - 0.003);
      gain.gain.linearRampToValueAtTime(0, time + length);
      source.connect(gain);
      gain.connect(output);
    }

    function tone(at, length, from, to, level, type = 'sine', attack = 0.003, hold = 0, tail = 0.009) {
      const oscillator = context.createOscillator();
      oscillator.type = type;
      oscillator.frequency.setValueAtTime(from, start + at);
      oscillator.frequency.exponentialRampToValueAtTime(to, start + at + length);
      envelope(oscillator, at, length, level, attack, hold, tail);
      oscillator.start(start + at);
      oscillator.stop(start + at + length);
    }

    function hiss(at, length, from, to, level, attack = 0.004, hold = 0, tail = 0.02, q = 0.8) {
      const source = context.createBufferSource();
      source.buffer = noiseBuffer;
      source.loop = true;
      const filter = context.createBiquadFilter();
      filter.type = 'bandpass';
      filter.Q.value = q;
      filter.frequency.setValueAtTime(from, start + at);
      filter.frequency.exponentialRampToValueAtTime(to, start + at + length);
      source.connect(filter);
      envelope(filter, at, length, level, attack, hold, tail);
      source.start(start + at, (at * 0.79) % 1);
      source.stop(start + at + length);
    }

    return { tone, hiss };
  }

  const scores = {
    horn({ tone, hiss }) {
      hiss(0, 2.46, 780, 410, 0.17, 0.32, 1.02, 0.11, 0.5);
      hiss(0.74, 1.36, 1550, 680, 0.11, 0.29, 0.12);
      tone(0.16, 1.98, 147, 133, 0.26, 'triangle', 0.13, 0.63, 0.05);
      tone(0.21, 1.93, 184, 169, 0.18, 'sine', 0.13, 0.56, 0.04);
      tone(0.17, 1.57, 292, 271, 0.07, 'sine', 0.08, 0.37);
      tone(0.58, 1.83, 145, 132, 0.047, 'triangle', 0.15, 0.25);
    },
    punch({ tone, hiss }) {
      hiss(0.04, 0.4, 2700, 4100, 0.24, 0.08, 0.06);
      hiss(0.27, 0.26, 3400, 1500, 0.15, 0.04, 0.02);
      tone(0.64, 0.1, 400, 165, 0.37, 'triangle');
      hiss(0.64, 0.075, 4400, 1600, 0.64);
      tone(0.644, 0.16, 2050, 1980, 0.1);
      tone(0.88, 0.13, 790, 510, 0.15, 'triangle');
      hiss(0.88, 0.08, 3600, 2450, 0.36);
      hiss(1.04, 0.43, 2200, 3700, 0.16, 0.06, 0.03);
    },
    tins({ tone, hiss }) {
      [0.07, 0.58, 1.13, 1.61].forEach((at, index) => {
        const level = 0.1 + index * 0.041;
        tone(at, 0.19, 125, 64, level * 1.3, 'triangle');
        hiss(at, 0.12, 520, 180, level * 0.68);
        tone(at + 0.048, 0.29, 583, 572, level);
        tone(at + 0.051, 0.24, 917, 904, level * 0.62);
        tone(at + 0.068, 0.16, 1421, 1413, level * 0.32);
        hiss(at + 0.05, 0.087, 3200, 1880, level * 0.81);
      });
    },
    flap({ tone, hiss }) {
      tone(0, 2.18, 118, 103, 0.077, 'triangle', 0.09, 1.78, 0.2);
      hiss(0, 2.17, 650, 520, 0.095, 0.09, 1.69);
      hiss(0.46, 0.1, 5900, 2100, 0.53);
      tone(0.46, 0.1, 570, 210, 0.15, 'triangle');
      [0.61, 0.74, 0.87, 1.01, 1.15, 1.3, 1.46, 1.63, 1.82, 2.02].forEach((at, index) => {
        const level = 0.33 - index * 0.016;
        hiss(at, 0.071, 2700, 760, level);
        hiss(at + 0.025, 0.062, 1600, 4100, level * 0.56);
        tone(at, 0.052, 320, 151, level * 0.46, 'triangle');
      });
    },
    rollers({ tone, hiss }) {
      tone(0, 2.41, 78, 82, 0.21, 'triangle', 0.14, 1.87, 0.08);
      tone(0.04, 2.34, 156, 164, 0.05, 'sine', 0.13, 1.82);
      hiss(0.01, 2.37, 380, 580, 0.24, 0.14, 1.81);
      for (let turn = 0; turn < 8; turn += 1) {
        const at = 0.105 + turn * 0.279;
        tone(at, 0.14, 196, 82, 0.26, 'triangle');
        hiss(at + 0.052, 0.14, 1230, 520, 0.26);
        tone(at + 0.157, 0.075, 403, 203, 0.12, 'triangle');
      }
    },
    pencil({ tone, hiss }) {
      [0.06, 0.3, 0.49].forEach((at, index) => {
        hiss(at, 0.15, 1800 + index * 180, 3600, 0.35, 0.025, 0.025, 0.16);
        hiss(at + 0.017, 0.105, 4900, 2400, 0.14, 0.019, 0.01);
      });
      hiss(0.78, 0.35, 1500, 3450, 0.36, 0.042, 0.1, 0.24);
      hiss(1.05, 0.35, 3900, 1690, 0.35, 0.044, 0.09, 0.13);
      tone(1.56, 0.065, 840, 370, 0.14, 'triangle');
      hiss(1.56, 0.071, 3000, 1030, 0.22);
    },
  };

  function stop() {
    if (!active) return;
    const session = active;
    active = null;
    clearTimeout(session.timeout);
    session.cancel(false);
    session.output.disconnect();
    if (session.context.state !== 'closed') {
      session.context.close().catch(() => {});
    }
  }

  async function play(caseId, cueIndex) {
    stop();
    const cue = cues[caseId]?.[cueIndex];
    const AudioContext = window.AudioContext || window.webkitAudioContext;
    if (!cue || !AudioContext) return false;

    let session;
    try {
      const context = new AudioContext();
      const output = context.createGain();
      output.gain.value = 0.77;
      output.connect(context.destination);
      let cancel;
      const cancelled = new Promise((resolve) => {
        cancel = resolve;
      });
      session = { context, output, cancel, timeout: null };
      active = session;
      if (context.state !== 'running') {
        const resumed = await Promise.race([context.resume().then(() => true), cancelled]);
        if (!resumed || active !== session) return false;
      }
      scores[cue.id](instruments(context, output));
      session.timeout = setTimeout(
        () => {
          if (active === session) stop();
        },
        cue.duration * 1000 + 70,
      );
      return true;
    } catch {
      if (session && active === session) stop();
      return false;
    }
  }

  window.CutbackFoley = { cues, play, stop };
})();

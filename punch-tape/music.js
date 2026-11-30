// Browser-only music-box engine. One step is an eighth note in 4/4.
(() => {
  'use strict';

  const notes = ['C4', 'D4', 'E4', 'F4', 'G4', 'A4', 'B4',
    'C5', 'D5', 'E5', 'F5', 'G5', 'A5', 'B5', 'C6'];
  const midiPitches = [60, 62, 64, 65, 67, 69, 71, 72, 74, 76, 77, 79, 81, 83, 84];

  // Each row is a complete bar. A slash lets the bass and tune sound together.
  function piece(id, title, titleEn, bpm, bars) {
    const cells = bars.flatMap(bar => bar.trim().split(/\s+/));
    const events = cells.flatMap((cell, step) => cell === '-' ? [] :
      cell.split('/').map(name => ({ step, pitch: notes.indexOf(name) })));
    return { id, title, titleEn, bpm, steps: cells.length, notes: events };
  }
  const presets = [
    piece('rain', '雨停以后', 'After the Rain', 78, [
      'C4/E5 - G4 D5 C5 - E4 G4',
      'A4/C5 - E5 - G5 E5 D5 -',
      'F4/A4 - C5 E5 D5 - A4 F4',
      'G4/D5 B4 G4 - C4/C5 - - -',
    ]),
    piece('ferry', '末班渡船', 'The Last Ferry', 66, [
      'A4/E5 - - C5 E4 - B4 C5',
      'F4/A4 - C5 - E5 - D5 -',
      'C4/G4 - E4 G4 C5 E5 - G5',
      'G4/D5 - - B4 D4 - A4 B4',
      'F4/C5 A4 - C5 E5 D5 C5 -',
      'A4/E5 - C5 - A4/E4 - - -',
    ]),
    piece('stars', '星图', 'Star Map', 104, [
      'C4 G4 E5 - C5 G5 - E5',
      'D4 A4 F5 - D5 A5 F5 -',
      'E4 B4 G5 D5 - B5 A5 -',
      'F4 C5 A5 - G5 E5 D5 -',
      'A4 E5 C6 - B5 G5 E5 -',
      'F4 A4 C5 G5 A5 - F5 D5',
      'G4 D5 B5 - A5 F5 D5 B4',
      'C4/G4 C5 E5 - G5 - C6 -',
    ]),
  ];

  function tempo(value) {
    return Math.min(300, Math.max(20, Number(value) || 78));
  }

  function voicesByStep(score) {
    const beats = Array.from({ length: score.steps }, () => new Set());
    for (const { step, pitch } of score.notes) {
      if (Number.isInteger(step) && beats[step] && Number.isInteger(pitch) &&
          pitch >= 0 && pitch < notes.length) beats[step].add(pitch);
    }
    return beats;
  }

  // The off-harmonic modes die first. The quiet detuned fundamental adds a
  // beating tail, like a metal tongue heard through a wooden sounding board.
  function pluck(ctx, bus, pitch, when, accent) {
    const hz = 440 * 2 ** ((midiPitches[pitch] - 69) / 12);
    const decay = 1.55 - 0.032 * pitch;
    const noteGain = ctx.createGain();
    noteGain.gain.value = accent;
    const pan = ctx.createStereoPanner();
    pan.pan.value = (pitch - 7) * 0.045;
    noteGain.connect(pan).connect(bus);
    const modes = [[1, 0.158, decay], [1.002, 0.035, decay * 0.82],
      [2.73, 0.068, decay * 0.22], [5.46, 0.028, decay * 0.095]];
    let remaining = modes.length;
    const sources = modes.map(([ratio, level, length]) => {
      const oscillator = ctx.createOscillator();
      const envelope = ctx.createGain();
      oscillator.frequency.value = hz * ratio;
      envelope.gain.setValueAtTime(0, when);
      envelope.gain.linearRampToValueAtTime(level, when + 0.0038);
      envelope.gain.exponentialRampToValueAtTime(0.00006, when + length);
      oscillator.connect(envelope).connect(noteGain);
      oscillator.onended = () => {
        oscillator.disconnect();
        envelope.disconnect();
        if (--remaining === 0) {
          noteGain.disconnect();
          pan.disconnect();
        }
      };
      oscillator.start(when);
      oscillator.stop(when + length + 0.006);
      return oscillator;
    });
    // Called only for scheduled notes whose edits precede their attack.
    return () => sources.forEach(source => source.stop(when));
  }

  function createPlayer({ onStep = () => {}, onEnd = () => {}, onError = () => {} } = {}) {
    let ctx;
    let output;
    let transport;
    let generation = 0;
    let starting = false;

    async function sound() {
      if (!ctx) {
        const Audio = window.AudioContext || window.webkitAudioContext;
        if (!Audio) throw new Error('此浏览器未提供 Web Audio。');
        ctx = new Audio();
        output = ctx.createDynamicsCompressor();
        output.threshold.value = -14;
        output.knee.value = 12;
        output.ratio.value = 3;
        output.connect(ctx.destination);
      }
      if (ctx.state !== 'running') await ctx.resume();
    }

    function retire(run, release) {
      clearInterval(run.timer);
      const now = ctx.currentTime;
      if (!release) {
        run.bus.gain.cancelScheduledValues(now);
        run.bus.gain.setTargetAtTime(0, now, 0.005);
      }
      window.setTimeout(() => run.bus.disconnect(), release ? 1800 : 60);
    }

    function pause() {
      ++generation;
      starting = false;
      if (!transport) return;
      retire(transport, false);
      transport = null;
    }

    function pump(run) {
      if (transport !== run) return;
      const now = ctx.currentTime;
      // Publish playhead events on the audio clock, after their scheduled attacks.
      while (run.pending.length && run.pending[0].at <= now) {
        const event = run.pending.shift();
        if (event.end) {
          transport = null;
          retire(run, true);
          onEnd();
          return;
        }
        run.heard = event.step;
        onStep(event.step);
        if (transport !== run) return;
      }
      if (run.ending) return;
      // After a throttled tab wakes, resume in time rather than bursting through old notes.
      if (run.nextAt < now - 0.025) run.nextAt = now + 0.005;
      while (run.nextAt <= now + 0.115) {
        const raw = run.nextStep;
        const at = run.nextAt;
        if (raw >= run.steps && !run.loop) {
          run.pending.push({ end: true, raw, at, cancel: [] });
          run.ending = true;
          break;
        }
        const step = raw % run.steps;
        const accent = step % 8 === 0 ? 1 : step % 2 === 0 ? 0.94 : 0.85;
        const cancel = Array.from(run.beats[step], pitch => pluck(ctx, run.bus, pitch, at, accent));
        run.pending.push({ step, raw, at, cancel });
        run.nextStep = step + 1;
        run.nextAt += 30 / run.bpm;
      }
    }

    async function play(score, startStep = 0, loop = false) {
      pause();
      const token = generation;
      starting = true;
      try {
        await sound();
        if (token !== generation) return false;
        const bus = ctx.createGain();
        bus.connect(output);
        const step = Math.min(score.steps - 1, Math.max(0, Math.trunc(startStep) || 0));
        const run = { bus, beats: voicesByStep(score), steps: score.steps, bpm: tempo(score.bpm),
          loop: Boolean(loop), nextStep: step, nextAt: ctx.currentTime + 0.022,
          heard: null, pending: [], ending: false };
        transport = run;
        starting = false;
        pump(run);
        run.timer = window.setInterval(() => pump(run), 15);
        return true;
      } catch (error) {
        if (token === generation) {
          pause();
          onError(error);
        }
        return false;
      }
    }

    // Rewind only the look-ahead window when a live edit changes future events.
    // Already sounding tines continue to ring.
    function change(update) {
      const run = transport;
      if (!run) return;
      pump(run);
      if (transport !== run) return;
      const first = run.pending[0];
      if (first) {
        run.nextStep = first.raw;
        run.nextAt = first.at;
      }
      for (const event of run.pending) event.cancel.forEach(cancel => cancel());
      run.pending = [];
      run.ending = false;
      const oldTempo = run.bpm;
      update(run);
      if (oldTempo !== run.bpm && run.heard !== null) {
        const left = Math.max(0, run.nextAt - ctx.currentTime);
        run.nextAt = ctx.currentTime + left * oldTempo / run.bpm;
      }
      pump(run);
    }

    async function audition(pitch) {
      if (!Number.isInteger(pitch) || pitch < 0 || pitch >= notes.length) return false;
      try {
        await sound();
        pluck(ctx, output, pitch, ctx.currentTime + 0.004, 0.95);
        return true;
      } catch (error) {
        onError(error);
        return false;
      }
    }

    return {
      play, pause, audition,
      isPlaying: () => Boolean(transport || starting),
      setLoop: loop => change(run => { run.loop = Boolean(loop); }),
      setTempo: bpm => change(run => { run.bpm = tempo(bpm); }),
      setScore: score => change(run => {
        run.beats = voicesByStep(score);
        run.steps = score.steps;
        run.bpm = tempo(score.bpm);
      }),
    };
  }

  function variableLength(value) {
    const bytes = [value & 127];
    while ((value = Math.floor(value / 128)) > 0) bytes.unshift(128 | (value & 127));
    return bytes;
  }

  // Format 0, one eighth note per grid step, 480 ticks per quarter note.
  function midi(score) {
    const track = [];
    let tick = 0;
    function event(at, data) {
      track.push(...variableLength(at - tick), ...data);
      tick = at;
    }
    const title = new TextEncoder().encode(String(score.title || '').slice(0, 128));
    const micros = Math.round(60000000 / tempo(score.bpm));
    event(0, [255, 3, ...variableLength(title.length), ...title]);
    event(0, [255, 81, 3, (micros >> 16) & 255, (micros >> 8) & 255, micros & 255]);
    event(0, [255, 88, 4, 4, 2, 24, 8]);
    event(0, [192, 10]); // General MIDI Music Box.
    voicesByStep(score).forEach((pitches, step) => {
      for (const pitch of pitches) event(step * 240, [144, midiPitches[pitch], step % 2 === 0 ? 89 : 76]);
      for (const pitch of pitches) event(step * 240 + 208, [128, midiPitches[pitch], 0]);
    });
    event(score.steps * 240, [255, 47, 0]);
    const len = track.length;
    return Uint8Array.from([77, 84, 104, 100, 0, 0, 0, 6, 0, 0, 0, 1, 1, 224,
      77, 84, 114, 107, len >>> 24, (len >>> 16) & 255, (len >>> 8) & 255, len & 255, ...track]);
  }
  function stripSVG(score, {fromStep = 0, toStep = score.steps} = {}) {
    if (!Number.isInteger(fromStep) || !Number.isInteger(toStep) ||
        fromStep < 0 || toStep > score.steps || fromStep >= toStep) {
      throw new RangeError("Invalid paper strip range");
    }
    const first = fromStep === 0;
    const last = toStep === score.steps;
    const lead = first ? 32 : 0;
    const end = lead + 8 * (toStep - fromStep);
    const width = end + (last ? 16 : 0);
    const escape = value => String(value)
      .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, "")
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    const name = escape(score.title || "Punch Tape");
    const yOf = pitch => 34.5 - 2 * pitch;
    const xOf = step => lead + (step - fromStep) * 8 + 4;
    const parts = [
      `<svg xmlns="http://www.w3.org/2000/svg" width="${width}mm" height="41mm" viewBox="0 0 ${width} 41" role="img">`,
      `<title>${name} · ${fromStep + 1}–${toStep}</title>`,
      '<desc>41 mm wide music-box strip. Print at 100%. Feed the marked leader first. The outer rectangle is the cut line. Butt edges with matching J numbers and tape on the reverse. Check pitch orientation and spacing against your mechanism.</desc>',
      `<rect x="0.12" y="0.12" width="${width - 0.24}" height="40.76" fill="white" stroke="#45403a" stroke-width="0.24"/>`,
      '<g font-family="Arial, sans-serif" fill="#322d29">',
    ];

    notes.forEach((label, pitch) => {
      const y = yOf(pitch);
      parts.push(`<path d="M${lead} ${y}H${end}" stroke="#bab4ab" stroke-width="0.13"/>`);
      if (first) {
        parts.push(`<text x="30.8" y="${y + 0.56}" text-anchor="end" font-size="1.65">${escape(label)}</text>`);
      }
    });

    for (let step = fromStep; step < toStep; step++) {
      const x = xOf(step);
      const bar = step % 8 === 0;
      parts.push(`<path d="M${x} 5.8V35.2" stroke="${bar ? "#908981" : "#d7d3cc"}" stroke-width="${bar ? 0.22 : 0.12}"/>`);
      if (bar) {
        parts.push(`<text x="${x}" y="38.7" text-anchor="middle" font-size="1.95">${step / 8 + 1}</text>`);
      }
    }
    for (const {step, pitch} of score.notes) {
      if (step < fromStep || step >= toStep) continue;
      const x = xOf(step), y = yOf(pitch);
      parts.push(`<circle cx="${x}" cy="${y}" r="0.85" fill="white" stroke="#181614" stroke-width="0.25"/>`,
        `<circle cx="${x}" cy="${y}" r="0.21" fill="#181614"/>`);
    }
    if (first) {
      parts.push(
        `<svg x="2" y="0.8" width="29.4" height="4.3"><text y="3.1" font-size="2.5" font-weight="bold">${name}</text></svg>`,
        '<path d="M22 14H4.5m2.5-1.8L4.5 14l2.5 1.8" fill="none" stroke="#322d29" stroke-width="0.45"/>',
        '<text x="3" y="20.1" font-size="2.3" font-weight="bold">FEED FIRST</text>',
        '<text x="3" y="23.9" font-size="1.9">15 NOTE · C MAJOR</text>',
        '<path d="M3 32v3m0-1.5h20m0-1.5v3" fill="none" stroke="#322d29" stroke-width="0.25"/>',
        '<text x="13" y="38.2" text-anchor="middle" font-size="2">20 mm · 100%</text>'
      );
    }
    if (!first) {
      parts.push(`<text x="1.5" y="4" font-size="2">J${fromStep}</text>`);
    }
    if (!last) {
      parts.push(`<text x="${width - 1.5}" y="4" text-anchor="end" font-size="2">J${toStep}</text>`);
    } else {
      parts.push(`<text x="${end + 8}" y="21.4" text-anchor="middle" font-size="2.2">END</text>`);
    }
    parts.push('</g></svg>');
    return parts.join('');
  }

  function printSegments(score, maxWidth = 265) {
    // Leave a 32 mm feed leader and a 16 mm tail. Splices fall halfway
    // between two punch columns, preferably at the beginning of a bar.
    if (!Number.isFinite(maxWidth) || maxWidth < 40) {
      throw new RangeError("Paper segment width must be at least 40 mm");
    }
    const result = [];
    let fromStep = 0;
    while (fromStep < score.steps) {
      const lead = fromStep === 0 ? 32 : 0;
      const remainingWidth = lead + (score.steps - fromStep) * 8 + 16;
      let toStep = score.steps;
      if (remainingWidth > maxWidth) {
        const limit = Math.min(score.steps - 1, fromStep + Math.floor((maxWidth - lead) / 8));
        const bar = Math.floor(limit / 8) * 8;
        toStep = bar > fromStep ? bar : limit;
        if (toStep <= fromStep) throw new RangeError("Paper segment is too narrow");
      }
      result.push(stripSVG(score, {fromStep, toStep}));
      fromStep = toStep;
    }
    return result;
  }

  window.PunchMusic = { notes, presets, createPlayer, midi, stripSVG, printSegments };
})();

// Standard MIDI Files use quarter-note ticks. The paper always has two columns per quarter.
(() => {
  'use strict';

  const maxBytes = 4 * 1024 * 1024;
  const maxBars = 4096;
  const pitches = [60, 62, 64, 65, 67, 69, 71, 72, 74, 76, 77, 79, 81, 83, 84];
  const scale = new Set(pitches.map(pitch => pitch % 12));
  const quantize = (tick, ppq) => Math.round(tick * 2 / ppq);

  function check(condition, message) {
    if (!condition) throw new Error(message);
  }

  function cleanTitle(value) {
    return String(value || '').replace(/[\u0000-\u001f\u007f]/g, ' ').trim()
      .slice(0, 60).replace(/[\ud800-\udbff]$/, '');
  }

  function read(input) {
    const type = Object.prototype.toString.call(input);
    check(type === '[object Uint8Array]' || type === '[object ArrayBuffer]', '请选择 MIDI 文件。');
    check(input.byteLength <= maxBytes, '文件超过 4 MiB，请先导出较短的 MIDI 片段。');
    const bytes = type === '[object ArrayBuffer]' ? new Uint8Array(input) : input;
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    const decoder = new TextDecoder();
    let pos = 0;
    let limit = bytes.length;

    function take(count) {
      check(count <= limit - pos, 'MIDI 文件或音轨被截断，请重新导出。');
      const start = pos;
      pos += count;
      return start;
    }
    const byte = () => view.getUint8(take(1));
    const uint16 = () => view.getUint16(take(2));
    const uint32 = () => view.getUint32(take(4));
    function tag() {
      const start = take(4);
      return String.fromCharCode(...bytes.subarray(start, start + 4));
    }
    function variableLength() {
      let value = 0;
      for (let i = 0; i < 4; i++) {
        const digit = byte();
        value = value * 128 + (digit & 127);
        if (digit < 128) return value;
      }
      throw new Error('MIDI 变长数值超过四个字节。');
    }

    check(tag() === 'MThd', '文件缺少标准 MIDI 文件头（MThd）。');
    const headerLength = uint32();
    check(headerLength >= 6, 'MIDI 文件头长度无效。');
    const format = uint16();
    const trackCount = uint16();
    const ppq = uint16();
    check(format === 0 || format === 1, '支持标准 MIDI 类型 0 和 1，分段类型 2 请先另存为类型 1。');
    check(trackCount >= 1 && trackCount <= 128 && (format !== 0 || trackCount === 1),
      'MIDI 音轨数无效，最多支持 128 轨。');
    check(!(ppq & 0x8000), '此文件使用 SMPTE 时间码，请按每四分音符脉冲数（PPQ）导出。');
    check(ppq > 0, 'MIDI 文件的每拍脉冲数（PPQ）为零。');
    take(headerLength - 6);

    let events = 0;
    let noteCount = 0;
    let bars = 1;
    const tracks = [];
    const tempos = new Map();
    const meters = new Map();
    // An SMF type 1 normally carries conductor data in track zero. When a
    // file supplies conflicting metadata at one tick, prefer the earlier track.
    function mark(map, value, index) {
      const old = map.get(value.tick);
      if (!old || old.index === index) map.set(value.tick, {index, ...value});
    }

    while (tracks.length < trackCount) {
      const id = tag();
      const size = uint32();
      check(size <= bytes.length - pos, 'MIDI 数据块不完整。');
      if (id !== 'MTrk') {
        take(size); // Standards-compliant readers skip unfamiliar ancillary chunks.
        continue;
      }
      const index = tracks.length;
      limit = pos + size;
      let tick = 0;
      let running = 0;
      let name = '';
      let ended = false;
      const notes = [];

      while (pos < limit) {
        check(++events <= 400000, 'MIDI 事件超过 40 万个，请先截取片段。');
        tick += variableLength();
        check(tick <= ppq * 4 * maxBars, 'MIDI 时间线超过 4096 小节，请先截取片段。');
        let status = bytes[pos];
        if (status >= 0x80) {
          take(1);
        } else {
          check(running, 'MIDI 缺少有效的通道事件状态字节。');
          status = running;
        }

        if (status < 0xf0) {
          running = status;
          const kind = status >> 4;
          const a = byte();
          const b = kind === 0xc || kind === 0xd ? 0 : byte();
          check(a < 128 && b < 128, 'MIDI 通道事件的数据字节无效。');
          if (kind === 9 && (status & 15) !== 9 && b > 0) {
            check(++noteCount <= 100000, 'MIDI 音符超过 10 万个，请先截取片段。');
            notes.push({tick, midi:a});
            bars = Math.max(bars, 1 + Math.floor(quantize(tick, ppq) / 8));
          }
          continue;
        }

        running = 0;
        if (status === 0xf0 || status === 0xf7) {
          take(variableLength());
          continue;
        }
        check(status === 0xff, 'MIDI 音轨含有不支持的系统事件。');
        const meta = byte();
        check(meta < 128, 'MIDI 元事件类型无效。');
        const length = variableLength();
        const start = take(length);
        if (meta === 0x2f) {
          check(length === 0 && pos === limit, 'MIDI 音轨结束标记或尾部数据无效。');
          ended = true;
        } else if (meta === 3 && !name) {
          name = cleanTitle(decoder.decode(bytes.subarray(start, start + Math.min(length, 512))));
        } else if (meta === 0x51) {
          check(length === 3, 'MIDI 速度事件的长度无效。');
          const micros = (bytes[start] << 16) | (bytes[start + 1] << 8) | bytes[start + 2];
          check(micros > 0, 'MIDI 速度事件的拍长为零。');
          mark(tempos, {tick, micros}, index);
        } else if (meta === 0x58) {
          check(length === 4 && bytes[start] > 0, 'MIDI 拍号事件无效。');
          mark(meters, {tick, numerator:bytes[start], denominator:2 ** bytes[start + 1]}, index);
        }
      }
      check(ended, 'MIDI 音轨缺少结束标记，文件可能被截断。');
      tracks.push({index, name:name || ('音轨 ' + (index + 1)), notes, endTick:tick});
      bars = Math.max(bars, Math.ceil(tick / (4 * ppq)));
      limit = bytes.length;
    }
    check(pos === bytes.length, '最后一轨之后存在额外的 MIDI 数据。');
    check(bars <= maxBars, '量化后超过 4096 小节，请先截取片段。');
    if (!tempos.has(0)) tempos.set(0, {tick:0, micros:500000});
    if (!meters.has(0)) meters.set(0, {tick:0, numerator:4, denominator:4});
    const byTick = (a, b) => a.tick - b.tick;
    const tempoMap = [...tempos.values()].sort(byTick)
      .filter((item, i, array) => !i || item.micros !== array[i - 1].micros);
    return {format, ppq, tracks, bars, tempoMap, timeSignatures:[...meters.values()].sort(byTick)};
  }

  function autoTranspose(histogram) {
    let best = 0;
    let highest = -1;
    // Prefer no change, then the smallest move. Equal up/down choices go down.
    for (const shift of [0, -1, 1, -2, 2, -3, 3, -4, 4, -5, 5, -6, 6]) {
      let fit = 0;
      for (let pc = 0; pc < 12; pc++) {
        if (scale.has((pc + shift + 12) % 12)) fit += histogram[pc];
      }
      if (fit > highest) { highest = fit; best = shift; }
    }
    return best;
  }

  function fitPitch(midi, shift) {
    const shifted = midi + shift;
    let folded = shifted;
    if (shifted < 60) folded += 12 * Math.ceil((60 - shifted) / 12);
    if (shifted > 84) folded -= 12 * Math.ceil((shifted - 84) / 12);
    // All missing chromatic pitches are exactly one semitone above a tine.
    const natural = scale.has(folded % 12) ? folded : folded - 1;
    return {pitch:pitches.indexOf(natural), folded:folded !== shifted, snapped:natural !== folded};
  }

  function arrange(parsed, {track = 'all', startBar = 1, transpose = 'auto', title} = {}) {
    check(parsed && Array.isArray(parsed.tracks) && parsed.tempoMap?.length,
      '请先读取 MIDI 文件。');
    check(Number.isInteger(startBar) && startBar >= 1 && startBar <= parsed.bars,
      '起始小节超出 MIDI 时间线范围。');
    check(transpose === 'auto' || (Number.isInteger(transpose) && Math.abs(transpose) <= 127),
      '请使用整数半音移调。');
    const tracks = track === 'all' ? parsed.tracks : parsed.tracks.filter(item => item.index === track);
    check(tracks.length, '未找到所选 MIDI 音轨。');
    const endBar = Math.min(parsed.bars, startBar + 15);
    const firstStep = (startBar - 1) * 8;
    const lastStep = endBar * 8;
    const selection = [];
    const histogram = Array(12).fill(0);
    for (const source of tracks) {
      for (const note of source.notes) {
        const absolute = quantize(note.tick, parsed.ppq);
        if (absolute < firstStep) continue;
        if (absolute >= lastStep) break;
        selection.push({step:absolute - firstStep, midi:note.midi});
        histogram[note.midi % 12]++;
      }
    }
    const semitones = transpose === 'auto' ? autoTranspose(histogram) : transpose;
    const cells = new Set();
    let folded = 0;
    let snapped = 0;
    const mapping = new Map();
    for (const note of selection) {
      if (!mapping.has(note.midi)) mapping.set(note.midi, fitPitch(note.midi, semitones));
      const fit = mapping.get(note.midi);
      if (fit.folded) folded++;
      if (fit.snapped) snapped++;
      cells.add(note.step * 15 + fit.pitch);
    }
    const notes = [...cells].sort((a, b) => a - b)
      .map(cell => ({step:Math.floor(cell / 15), pitch:cell % 15}));
    const firstTick = (startBar - 1) * 4 * parsed.ppq;
    const endTick = endBar * 4 * parsed.ppq;
    let micros = 500000;
    let tempoChanges = 0;
    for (const event of parsed.tempoMap) {
      if (event.tick <= firstTick) micros = event.micros;
      else if (event.tick < endTick) tempoChanges++;
      else break;
    }
    const exactBpm = 60000000 / micros;
    const bpm = Math.min(200, Math.max(40, Math.round(exactBpm)));
    return {
      score:{title:cleanTitle(title) || tracks[0].name, titleEn:'', steps:lastStep - firstStep, bpm, notes},
      stats:{
        semitones, folded, snapped, merged:selection.length - cells.size, total:selection.length,
        output:cells.size, bars:parsed.bars, startBar, endBar, sourceBpm:Number(exactBpm.toFixed(2)),
        tempoClamped:exactBpm < 40 || exactBpm > 200, tempoChanges,
      },
    };
  }

  window.PunchMidi = {read, arrange};
})();

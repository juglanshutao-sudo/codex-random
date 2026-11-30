(function () {
  'use strict';

  const SHAFTS = 4;
  const MAX_THREADS = 32;
  const OXBLOOD = '#80372e';
  const FLAX = '#e8d4b1';
  const straight = [0, 1, 2, 3];
  const point = [0, 1, 2, 3, 2, 1];
  const twillTies = [[0, 1], [1, 2], [2, 3], [3, 0]];
  const plainTies = [[0, 2], [1, 3], [0, 2], [1, 3]];

  const repeat = (unit, count) => Array.from({length: count}, (_, i) => unit[i % unit.length]);
  const matrix = rows => Array.from({length: SHAFTS}, (_, t) =>
    Array.from({length: SHAFTS}, (_, s) => rows[t]?.includes(s) || false));

  function sample(threads, picks, ties, warp, weft, ends, rows) {
    return {
      threading: repeat(threads, ends), treadling: repeat(picks, rows),
      tieup: matrix(ties), warpColors: repeat(warp, ends), weftColors: repeat(weft, rows)
    };
  }

  const pied = [OXBLOOD, OXBLOOD, OXBLOOD, OXBLOOD, FLAX, FLAX, FLAX, FLAX];
  const PRESETS = [
    {
      id: 'houndstooth', title: '千鸟格', english: 'Houndstooth',
      description: '深浅两色经纬纱各以四根为一组，在二上二下的斜纹中织出鸟足形格纹。',
      draft: sample(straight, straight, twillTies, pied, pied, 8, 8)
    },
    {
      id: 'herringbone', title: '人字纹', english: 'Herringbone',
      description: '穿综方向在两组斜纹之间折返并错位，让左右斜线在交界处形成鱼骨纹。',
      draft: sample([0, 1, 2, 3, 0, 1, 2, 3, 1, 0, 3, 2, 1, 0, 3, 2],
        straight, twillTies, ['#4e6051'], ['#d3cbb3'], 16, 8)
    },
    {
      id: 'diamond', title: '菱形斜纹', english: 'Diamond Twill',
      description: '穿综与踏序同时往返，两个方向的斜线相遇，围出一圈圈菱形。',
      draft: sample(point, point, twillTies, ['#43556c'], ['#e2d8bd'], 12, 12)
    },
    {
      id: 'plain', title: '平纹', english: 'Plain Weave',
      description: '经纱和纬纱一上一下交替，下一纬再错开一根，织面均匀紧密。',
      draft: sample(straight, straight, plainTies, ['#947756'], ['#ecdfc7'], 8, 8)
    },
    {
      id: 'basket', title: '方平纹', english: 'Basket Weave',
      description: '相邻两根经纱和两根纬纱成组交织，在布面形成小方格。',
      draft: sample([0, 0, 1, 1, 2, 2, 3, 3], [0, 0, 1, 1, 2, 2, 3, 3],
        plainTies, ['#8f6050'], ['#dfc4a4'], 8, 8)
    },
    {
      id: 'twill', title: '单向斜纹', english: 'Straight Twill',
      description: '每投一纬，二上二下的交织点就移动一格，连成同向延伸的斜纹。',
      draft: sample(straight, straight, twillTies, ['#566b72'], ['#d4d3bc'], 8, 8)
    }
  ];

  function validList(list, length, accepts) {
    return Array.isArray(list) && list.length === length && Array.from(list).every(accepts);
  }

  function validateDraft(draft) {
    if (!draft || typeof draft !== 'object') return false;
    const index = n => Number.isInteger(n) && n >= 0 && n < SHAFTS;
    const color = value => typeof value === 'string' && /^#[\da-f]{6}$/i.test(value);
    const validDirection = (sequence, colors) => Array.isArray(sequence) && sequence.length >= 1 &&
      sequence.length <= MAX_THREADS && validList(sequence, sequence.length, index) &&
      validList(colors, sequence.length, color);
    return validDirection(draft.threading, draft.warpColors) &&
      validDirection(draft.treadling, draft.weftColors) &&
      validList(draft.tieup, SHAFTS, row => validList(row, SHAFTS, cell => typeof cell === 'boolean'));
  }

  function wrap(index, size) {
    const remainder = index % size;
    return remainder < 0 ? remainder + size : remainder;
  }

  function isWarpUp(draft, x, y) {
    const shaft = draft.threading[wrap(x, draft.threading.length)];
    const treadle = draft.treadling[wrap(y, draft.treadling.length)];
    return draft.tieup[treadle][shaft];
  }

  function circularFloat(length, onTop) {
    let current = 0;
    let longest = 0;
    for (let i = 0; i < 2 * length; i++) {
      current = onTop(i % length) ? current + 1 : 0;
      if (current === length) return Infinity;
      longest = Math.max(longest, current);
    }
    return longest;
  }

  function stats(draft) {
    const width = draft.threading.length;
    const height = draft.treadling.length;
    const warpFloat = Math.max(...draft.threading.map((_, x) =>
      circularFloat(height, y => isWarpUp(draft, x, y))));
    const weftFloat = Math.max(...draft.treadling.map((_, y) =>
      circularFloat(width, x => !isWarpUp(draft, x, y))));
    return {warpFloat, weftFloat};
  }

  function toWIF(draft, title = '未命名织谱') {
    if (!validateDraft(draft)) throw new Error('织谱数据有误，请检查经纬数量、颜色和提综表。');
    const warp = draft.warpColors.map(c => c.toLowerCase());
    const weft = draft.weftColors.map(c => c.toLowerCase());
    const palette = Array.from(new Set([...warp, ...weft]));
    const colorNumber = color => palette.indexOf(color) + 1;
    const numbered = list => list.map((value, i) => (i + 1) + '=' + value);
    const rows = {
      TEXT: ['Title=' + String(title).replace(/[\r\n]+/g, ' ').trim()],
      WEAVING: ['Shafts=4', 'Treadles=4', 'Rising Shed=true'],
      WARP: ['Threads=' + warp.length, 'Color=' + colorNumber(warp[0])],
      WEFT: ['Threads=' + weft.length, 'Color=' + colorNumber(weft[0])],
      'COLOR PALETTE': ['Entries=' + palette.length, 'Range=0,255'],
      'COLOR TABLE': numbered(palette.map(color =>
        color.slice(1).match(/../g).map(channel => parseInt(channel, 16)).join(','))),
      THREADING: numbered(draft.threading.map(shaft => shaft + 1)),
      TIEUP: numbered(draft.tieup.map(row => row.flatMap((up, s) => up ? [s + 1] : []).join(',') || '0')),
      TREADLING: numbered(draft.treadling.map(treadle => treadle + 1)),
      'WARP COLORS': numbered(warp.map(colorNumber)),
      'WEFT COLORS': numbered(weft.map(colorNumber))
    };
    const sections = {
      WIF: ['Version=1.1', 'Date=April 20, 1997', 'Developers=wif@mhsoft.com', 'Source Program=Shuttle Atlas'],
      CONTENTS: Object.keys(rows).map(key => key + '=true'),
      ...rows
    };
    return Object.entries(sections).map(([key, values]) =>
      ['[' + key + ']', ...values].join('\r\n')).join('\r\n\r\n') + '\r\n';
  }

  function readSections(text) {
    if (typeof text !== 'string') throw new Error('请选择 WIF 文本文件。');
    const sections = new Map();
    let current;
    for (const raw of text.replace(/^\uFEFF/, '').split(/\r\n?|\n/)) {
      const line = raw.trim();
      if (!line || line.startsWith(';')) continue;
      const header = /^\[([^\]]+)\](?:\s*;.*)?$/.exec(line);
      if (header) {
        current = header[1].trim().toUpperCase();
        if (!sections.has(current)) sections.set(current, new Map());
        continue;
      }
      if (!current) throw new Error('未找到有效的 WIF 文件头。');
      const equals = line.indexOf('=');
      if (equals < 0) continue;
      const key = line.slice(0, equals).trim().toUpperCase();
      let value = line.slice(equals + 1).trim();
      if (current !== 'TEXT' && current !== 'NOTES') value = value.split(';')[0].trim();
      sections.get(current).set(key, value);
    }
    if (!sections.has('WIF')) throw new Error('未找到 [WIF] 文件头。');
    return sections;
  }

  function integer(value) {
    return /^\d+$/.test(value) && Number.isSafeInteger(Number(value)) ? Number(value) : NaN;
  }

  function bounded(value, min, max, error) {
    const number = integer(value);
    if (!(number >= min && number <= max)) throw new Error(error);
    return number;
  }

  function indexedRows(sections, name, length) {
    const values = Array(length).fill(undefined);
    for (const [key, value] of sections.get(name) || []) {
      const row = bounded(key, 1, length, '[' + name + '] 的序号超出声明的数量范围。');
      values[row - 1] = value;
    }
    return values;
  }

  function singleSeries(sections, name, count, upper, message) {
    return indexedRows(sections, name, count).map(value => bounded(value, 1, upper, message) - 1);
  }

  function shaftList(value, shafts) {
    if (value === undefined || value === '0' || value === '') return [];
    return value.split(',').map(token => bounded(token.trim(), 1, shafts, '提综表中的综框编号超出范围。') - 1);
  }

  function controls(sections, shafts, treadles, picks) {
    const direct = sections.has('LIFTPLAN') && (!sections.has('TREADLING') || treadles === 0);
    if (direct) {
      // Each distinct lift can be tied to one treadle without altering the cloth.
      const ties = [];
      const treadling = indexedRows(sections, 'LIFTPLAN', picks).map(value => {
        const raised = Array.from(new Set(shaftList(value, shafts))).sort((a, b) => a - b);
        const key = raised.join(',');
        let treadle = ties.findIndex(row => row.join(',') === key);
        if (treadle < 0) {
          if (ties.length === SHAFTS) throw new Error('这份提综计划需要超过四种踏板联结，无法导入四踏板织机。');
          treadle = ties.push(raised) - 1;
        }
        return treadle;
      });
      return {tieup: matrix(ties), treadling};
    }
    if (!sections.has('TIEUP') || !sections.has('TREADLING') || treadles === 0) {
      throw new Error('织谱需要踏板联结表 [TIEUP] 与踏序 [TREADLING]，或提综计划 [LIFTPLAN]。');
    }
    const ties = indexedRows(sections, 'TIEUP', treadles).map(value => shaftList(value, shafts));
    const treadling = singleSeries(sections, 'TREADLING', picks, treadles, '每一纬须指定一个有效的踏板编号。');
    return {tieup: matrix(ties), treadling};
  }

  function yarnColors(sections, ends, picks) {
    const range = (sections.get('COLOR PALETTE')?.get('RANGE') || '0,255').split(',').map(s => integer(s.trim()));
    const [min, max] = range;
    if (range.length !== 2 || !(max > min)) throw new Error('调色表的颜色范围有误。');
    function rgb(values) {
      if (values.length !== 3 || values.some(v => !Number.isFinite(v) || v < min || v > max)) {
        throw new Error('调色表中的 RGB 颜色数值超出范围。');
      }
      return '#' + values.map(v => Math.round((v - min) / (max - min) * 255).toString(16).padStart(2, '0')).join('');
    }
    const palette = new Map();
    for (const [key, entry] of sections.get('COLOR TABLE') || []) {
      const id = bounded(key, 1, Number.MAX_SAFE_INTEGER, '调色表含有无效的色号。');
      palette.set(id, rgb(entry.split(',').map(s => integer(s.trim()))));
    }
    function lookup(entry, fallback) {
      if (entry === undefined || entry === '0') return fallback;
      const [id, ...channels] = entry.split(',').map(s => integer(s.trim()));
      if (palette.has(id)) return palette.get(id);
      if (Number.isFinite(id) && channels.length === 3) return rgb(channels);
      throw new Error('织谱引用了调色表中缺失的色号。');
    }
    function colors(name, length, fallback) {
      const base = lookup(sections.get(name)?.get('COLOR'), fallback);
      return indexedRows(sections, name + ' COLORS', length).map(value => lookup(value, base));
    }
    return {warpColors: colors('WARP', ends, OXBLOOD), weftColors: colors('WEFT', picks, FLAX)};
  }

  function fromWIF(text) {
    const sections = readSections(text);
    const version = sections.get('WIF').get('VERSION');
    if (version !== '1.1' && version !== '1.0') throw new Error('请选择 WIF 1.0 或 1.1 格式的织谱。');
    const weaving = sections.get('WEAVING');
    const rising = (weaving?.get('RISING SHED') ?? 'true').toLowerCase();
    if (!['true', 'yes', 'on', '1'].includes(rising)) throw new Error('此织谱须使用升综方式（Rising Shed=true）。');
    const shafts = bounded(weaving?.get('SHAFTS'), 1, SHAFTS, '支持一至四片综框，请检查 [WEAVING] 中的 Shafts。');
    const treadles = bounded(weaving?.get('TREADLES'), 0, SHAFTS, '这份织谱超出四踏板范围。');
    const threadCount = name => bounded(sections.get(name)?.get('THREADS'), 1, MAX_THREADS,
      '经线与纬线的数量各须为 1 至 32 根。');
    const ends = threadCount('WARP');
    const picks = threadCount('WEFT');
    const threading = singleSeries(sections, 'THREADING', ends, shafts, '每根经线须穿过一片有效综框，请检查穿综表。');
    const draft = {threading, ...controls(sections, shafts, treadles, picks), ...yarnColors(sections, ends, picks)};
    return {draft, title: sections.get('TEXT')?.get('TITLE') || '导入织谱'};
  }

  const api = {PRESETS, isWarpUp, validateDraft, toWIF, fromWIF, stats};
  globalThis.Loom = api;
  if (typeof module === 'object' && module.exports) module.exports = api;
})();

/* Loom Study · Four-shaft rising-shed drawdown and WIF 1.1 interchange. */
(function (scope) {
  'use strict';

  const size = 16;
  const presets = [
    { id: 'houndstooth', zh: '千鸟格', en: 'Houndstooth' },
    { id: 'herringbone', zh: '人字纹', en: 'Herringbone' },
    { id: 'diamond', zh: '菱形斜纹', en: 'Diamond twill' },
    { id: 'basket', zh: '方平纹', en: 'Basket weave' },
  ];

  const repeat = seq => Array.from({ length: size }, (_, i) => seq[i % seq.length]);
  const straight = [0, 1, 2, 3];
  const point = [0, 1, 2, 3, 3, 2, 1, 0];

  function makeDraft(id = 'houndstooth') {
    // Each tie-up column names the shafts lifted by that treadle.
    const tieup = straight.map(t => straight.map(s => (s === t || s === (t + 1) % 4)));
    const draft = { threading: repeat(straight), treadling: repeat(straight),
      tieup, warp: repeat([0]), weft: repeat([1]) };
    switch (id) {
      case 'houndstooth':
        // Accent the second dark stripe while keeping the four-and-four figure.
        draft.warp = [0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 0, 0, 1, 1, 1, 1];
        draft.weft = [...draft.warp];
        break;
      case 'herringbone':
        // Offset the change of direction to create the characteristic broken twill.
        draft.threading = [0, 1, 2, 3, 0, 1, 2, 3, 1, 0, 3, 2, 1, 0, 3, 2];
        break;
      case 'diamond':
        // Duplicated turning ends close the extended point repeat on an 8×8 tile.
        draft.threading = repeat(point);
        draft.treadling = repeat(point);
        break;
      case 'basket':
        draft.tieup = straight.map(t => straight.map(s => (t >> 1) === (s >> 1)));
        break;
      default: throw new Error('未知织纹样本');
    }
    return draft;
  }

  function warpUp(draft, x, y) {
    const column = ((x % size) + size) % size;
    const row = ((y % size) + size) % size;
    return draft.tieup[draft.treadling[row]][draft.threading[column]];
  }

  // Inspect the face side across the repeat seam. A yarn which never binds
  // occupies all 16 cells of the repeat; the UI can flag that special case.
  function floats(draft) {
    let warp = 0, weft = 0;
    for (let yarn = 0; yarn < size; yarn++) {
      let warpRun = 0, weftRun = 0;
      for (let i = 0; i < 2 * size; i++) {
        warpRun = warpUp(draft, yarn, i) ? warpRun + 1 : 0;
        weftRun = warpUp(draft, i, yarn) ? 0 : weftRun + 1;
        warp = Math.max(warp, Math.min(size, warpRun));
        weft = Math.max(weft, Math.min(size, weftRun));
      }
    }
    return { warp, weft };
  }

  function check(condition, message) {
    if (!condition) throw new Error(message);
  }

  function validIndices(seq, count, limit) {
    return Array.isArray(seq) && seq.length === count && Array.from(seq).every(
      n => Number.isInteger(n) && n >= 0 && n < limit);
  }

  function exportWIF(draft, palette, name = 'Loom Study') {
    check(draft && validIndices(draft.threading, size, 4) && validIndices(draft.treadling, size, 4),
      '穿综和踏序各须有 16 项，编号范围为 1–4');
    check(Array.isArray(draft.tieup) && draft.tieup.length === 4 && Array.from(draft.tieup).every(
      row => Array.isArray(row) && row.length === 4 && Array.from(row).every(v => typeof v === 'boolean')),
      '系结矩阵须为 4 × 4');
    check(Array.isArray(palette) && palette.length === 3 && Array.from(palette).every(
      hex => typeof hex === 'string' && /^#[a-f0-9]{6}$/i.test(hex)),
      '色卡须有三种六位十六进制颜色');
    check(validIndices(draft.warp, size, 3) && validIndices(draft.weft, size, 3), '经纬纱配色编号无效');
    const sections = [];
    const section = (heading, lines) => sections.push('[' + heading + ']\n' + lines.join('\n'));
    const entries = (values, convert) => values.map((v, i) => (i + 1) + '=' + convert(v));
    const oneBased = v => v + 1;
    section('WIF', ['Version=1.1', 'Date=April 20, 1997', 'Developers=wif@mhsoft.com', 'Source Program=Loom Study']);
    const names = ['TEXT', 'WEAVING', 'WARP', 'WEFT', 'COLOR PALETTE', 'COLOR TABLE',
      'THREADING', 'TREADLING', 'TIEUP', 'WARP COLORS', 'WEFT COLORS'];
    section('CONTENTS', names.map(v => v + '=true'));
    const title = String(name).replace(/[\x00-\x1f\x7f]+/g, ' ').trim() || 'Loom Study';
    section('TEXT', ['Title=' + title]);
    section('WEAVING', ['Shafts=4', 'Treadles=4', 'Rising Shed=true']);
    section('WARP', ['Threads=16', 'Color=1']);
    section('WEFT', ['Threads=16', 'Color=2']);
    section('COLOR PALETTE', ['Entries=3', 'Range=0,255']);
    section('COLOR TABLE', entries(palette, hex => hex.slice(1).match(/../g).map(s => parseInt(s, 16)).join(',')));
    section('THREADING', entries(draft.threading, oneBased));
    section('TREADLING', entries(draft.treadling, oneBased));
    const treadles = draft.tieup.map(row => straight.filter(s => row[s]).map(oneBased).join(','));
    section('TIEUP', entries(treadles, v => v || '0'));
    section('WARP COLORS', entries(draft.warp, oneBased));
    section('WEFT COLORS', entries(draft.weft, oneBased));
    return sections.join('\n\n') + '\n';
  }

  function parseSections(text) {
    check(typeof text === 'string' && text.length <= 512 * 1024, '织谱文件过大或内容无效');
    const sections = new Map();
    let section;
    for (const raw of text.replace(/^\uFEFF/, '').split(/\r\n|\n|\r/)) {
      const line = raw.trim();
      if (!line || line.startsWith(';')) continue;
      const heading = /^\[([^\][\r\n]+)\]$/.exec(line);
      if (heading) {
        const key = heading[1].trim().toUpperCase();
        check(!sections.has(key), '织谱中有重复分节 ' + key);
        section = new Map();
        sections.set(key, section);
        continue;
      }
      const pos = line.indexOf('=');
      check(section && pos > 0, '织谱行格式无效');
      const key = line.slice(0, pos).trim().toUpperCase();
      check(key && !section.has(key), '织谱中有重复或空白键 ' + key);
      section.set(key, line.slice(pos + 1).trim());
    }
    return sections;
  }

  function integer(value, min, max, field) {
    check(typeof value === 'string' && /^\d+$/.test(value), field + ' 需要整数');
    const n = Number(value);
    check(Number.isSafeInteger(n) && n >= min && n <= max, field + ' 超出范围');
    return n;
  }

  function importWIF(text) {
    const sections = parseSections(text);
    function section(name) {
      const data = sections.get(name);
      check(data, '织谱缺少 ' + name + ' 分节');
      return data;
    }
    check(section('WIF').get('VERSION') === '1.1', '支持 WIF 1.1 版织谱');
    check(!sections.has('LIFTPLAN'), '此织谱使用提综表，需要踏板系结式织谱');
    const weaving = section('WEAVING');
    check(weaving.get('SHAFTS') === '4' && weaving.get('TREADLES') === '4', '需要四综四踏板织谱');
    check(/^(true|yes|on|1)$/i.test(weaving.get('RISING SHED') ?? 'true'), '需要上开口织机的织谱');
    check(section('WARP').get('THREADS') === '16' && section('WEFT').get('THREADS') === '16', '经纱与纬纱各须有 16 根');
    const colors = section('COLOR PALETTE');
    const colorCount = integer(colors.get('ENTRIES'), 1, 3, '色卡颜色数');
    const channelRange = (colors.get('RANGE') || '').split(',').map(s => integer(s.trim(), 0, 65535, '颜色范围'));
    check(channelRange.length === 2 && channelRange[0] < channelRange[1], '颜色范围无效');

    function indexed(name, count, decode, defaults) {
      const data = defaults || new Array(count);
      const seen = new Set();
      for (const [key, value] of section(name)) {
        const index = integer(key, 1, count, name) - 1;
        check(!seen.has(index), name + ' 编号重复');
        seen.add(index);
        data[index] = decode(value);
      }
      check(defaults || seen.size === count, name + ' 数据不完整');
      return data;
    }
    function rgb(channels) {
      const [lo, hi] = channelRange;
      check(channels.length === 3, 'RGB 颜色需要三个通道');
      const values = channels.map(s => integer(s.trim(), lo, hi, 'RGB'));
      return '#' + values.map(n => Math.round((n - lo) * 255 / (hi - lo)).toString(16).padStart(2, '0')).join('');
    }
    const palette = indexed('COLOR TABLE', colorCount, s => rgb(s.split(',')));
    const shaftOrTreadle = s => integer(s, 1, 4, '综框或踏板编号') - 1;
    const threading = indexed('THREADING', size, shaftOrTreadle);
    const treadling = indexed('TREADLING', size, shaftOrTreadle);
    const emptyTieup = () => Array(4).fill(false);
    const tieup = indexed('TIEUP', 4, value => {
      const shafts = value && value !== '0' ? value.split(',').map(s => shaftOrTreadle(s.trim())) : [];
      check(new Set(shafts).size === shafts.length, '同一踏板重复连接了综框');
      const lifts = emptyTieup();
      for (const s of shafts) lifts[s] = true;
      return lifts;
    }, Array.from({ length: 4 }, emptyTieup));
    function yarnColors(axis) {
      const color = s => integer(s, 1, colorCount, axis + ' 颜色编号') - 1;
      const base = section(axis).get('COLOR');
      const overrides = axis + ' COLORS';
      if (base === undefined) return indexed(overrides, size, color);
      const [index, ...channels] = base.split(',');
      // The palette index sets the yarn colour; the optional RGB triplet is redundant.
      if (channels.length) rgb(channels);
      const defaults = Array(size).fill(color(index.trim()));
      return sections.has(overrides) ? indexed(overrides, size, color, defaults) : defaults;
    }
    const draft = { threading, treadling, tieup, warp: yarnColors('WARP'), weft: yarnColors('WEFT') };
    while (palette.length < 3) palette.push(palette[palette.length - 1]);
    const name = sections.get('TEXT')?.get('TITLE')?.trim() || 'WIF 织谱';
    return { draft, palette, name };
  }

  const api = { presets, makeDraft, warpUp, floats, exportWIF, importWIF };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else scope.LoomWeave = api;
})(globalThis);

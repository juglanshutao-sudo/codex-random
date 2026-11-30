(() => {
  'use strict';

  const loom = globalThis.Loom || (typeof require === 'function' && require('./loom.js'));
  const yes = /^(true|on|yes|1)$/i;
  const sectionsUsed = new Set([
    'WIF', 'CONTENTS', 'TEXT', 'COLOR PALETTE', 'COLOR TABLE', 'WEAVING', 'WARP', 'WEFT',
    'THREADING', 'TIEUP', 'TREADLING', 'WARP COLORS', 'WEFT COLORS', 'LIFTPLAN',
  ]);

  function fail(message) {
    throw new Error(message);
  }

  function stringify(draft) {
    if (!loom.validate(draft)) fail('织样格式有误，请检查名称、经纬颜色和织谱后再导出。');
    const colors = [...new Set([draft.warp.toLowerCase(), draft.weft.toLowerCase()])];
    const yarn = (steps, color) => [`Threads=${steps.length}`, `Color=${colors.indexOf(color.toLowerCase()) + 1}`];
    const steps = (list) => list.map((value, i) => `${i + 1}=${value + 1}`);
    const palette = colors.map((hex, i) => {
      const rgb = hex.slice(1).match(/../g).map(pair => parseInt(pair, 16));
      return `${i + 1}=${rgb.join(',')}`;
    });
    const ties = draft.tieup.flatMap((row, i) => {
      const shafts = row.flatMap((tied, shaft) => tied ? [shaft + 1] : []);
      // A missing row denotes an unused treadle. Some readers reject a literal shaft 0.
      return shafts.length ? [`${i + 1}=${shafts.join(',')}`] : [];
    });
    const sections = {
      TEXT: [`Title=${draft.name}`],
      'COLOR PALETTE': [`Entries=${colors.length}`, 'Range=0,255'],
      WEAVING: ['Shafts=4', 'Treadles=4', 'Rising Shed=true'],
      WARP: yarn(draft.threading, draft.warp),
      WEFT: yarn(draft.treadling, draft.weft),
      'COLOR TABLE': palette,
      // In our top-right tie-up view, warp end 1 is at the right and pick 1 at the top.
      THREADING: steps(draft.threading.slice().reverse()),
      TIEUP: ties,
      TREADLING: steps(draft.treadling),
    };
    const lines = [
      '[WIF]', 'Version=1.1', 'Date=April 20, 1997', 'Developers=wif@mhsoft.com',
      'Source Program=Shuttle Loom', '', '[CONTENTS]', ...Object.keys(sections).map(key => `${key}=true`),
    ];
    for (const [key, data] of Object.entries(sections)) lines.push('', `[${key}]`, ...data);
    return lines.join('\r\n') + '\r\n';
  }

  function readSections(text) {
    if (typeof text !== 'string') fail('请选择 UTF-8 编码的 WIF 文本文件。');
    const sections = new Map();
    let section;
    let sectionName;
    for (const [lineNumber, raw] of text.replace(/^\uFEFF/, '').split(/\r\n|\r|\n/).entries()) {
      const line = raw.trim();
      if (!line || line.startsWith(';')) continue;
      const header = /^\[([^\]]+)\]\s*(?:;.*)?$/.exec(line);
      if (header) {
        sectionName = header[1].trim().toUpperCase();
        section = undefined;
        if (sectionsUsed.has(sectionName)) {
          section = sections.get(sectionName) || new Map();
          sections.set(sectionName, section);
        }
        continue;
      }
      if (!sectionName) fail(`第 ${lineNumber + 1} 行缺少 WIF 段落标题，请检查文件格式。`);
      if (!section) continue; // Private extensions and yarn metadata may use their own syntax.
      const separator = raw.indexOf('=');
      if (separator < 1) fail(`第 ${lineNumber + 1} 行缺少“键=值”，请检查 [${sectionName}]。`);
      const key = raw.slice(0, separator).trim().toUpperCase();
      const rest = raw.slice(separator + 1);
      const value = sectionName === 'TEXT' ? rest : rest.split(';', 1)[0].trim();
      if (section.has(key) && section.get(key) !== value) fail(`[${sectionName}] 中的 ${key} 重复且数值不同，请保留一个值。`);
      section.set(key, value);
    }
    return sections;
  }

  function integer(value, min, max, label) {
    const number = Number(value);
    if (!/^\d+$/.test(value) || !Number.isSafeInteger(number) || number < min || number > max) {
      fail(`${label}应为 ${min} 至 ${max} 的整数，请检查织谱。`);
    }
    return number;
  }

  function indexed(entries, count, label) {
    const rows = new Map();
    for (const [key, value] of entries || []) {
      const number = integer(key, 1, count, `${label}编号`);
      if (rows.has(number)) fail(`${label}编号 ${number} 重复，请保留一行。`);
      rows.set(number, value);
    }
    return rows;
  }

  function readSteps(section, count, limit, label) {
    const entries = indexed(section, count, label);
    return Array.from({ length: count }, (_, i) => {
      const value = entries.get(i + 1);
      if (!value || value.includes(',') || value === '0') fail(`${label}第 ${i + 1} 项需要指定一个编号，请检查织谱。`);
      return integer(value, 1, limit, label) - 1;
    });
  }

  function readTieup(section, shafts, treadles) {
    if (!section) fail('缺少 [TIEUP] 绑综表，请从原软件导出踏板织谱。');
    const ties = Array.from({ length: 4 }, () => Array(4).fill(false));
    for (const [treadle, value] of indexed(section, treadles, '绑综踏板')) {
      if (value === '0' || value === '') continue;
      for (const token of value.split(',')) {
        const shaft = integer(token.trim(), 1, shafts, '绑综综框编号');
        ties[treadle - 1][shaft - 1] = true;
      }
    }
    return ties;
  }

  function readColors(sections, warpCount, weftCount) {
    const palette = sections.get('COLOR PALETTE');
    if (palette?.has('FORM') && palette.get('FORM').toUpperCase() !== 'RGB') fail('请将调色板转换为 RGB 后导出。');
    const rawRange = palette?.get('RANGE') ?? '0,255';
    const range = rawRange.split(',').map(Number);
    if (!/^\d+\s*,\s*\d+$/.test(rawRange) || !range.every(Number.isSafeInteger) || range[1] <= range[0]) {
      fail('调色板 Range 需要两个递增的非负整数，例如 0,255。');
    }
    const [low, high] = range;
    const toHex = (tokens) => {
      if (tokens.length !== 3) fail('RGB 颜色需要三个分量，请检查 [COLOR TABLE]。');
      return '#' + tokens.map(token => {
        const channel = integer(token.trim(), low, high, 'RGB 颜色分量');
        return Math.round((channel - low) * 255 / (high - low)).toString(16).padStart(2, '0');
      }).join('');
    };
    const table = new Map();
    const entries = palette?.get('ENTRIES');
    const limit = entries === undefined ? Number.MAX_SAFE_INTEGER : integer(entries, 1, Number.MAX_SAFE_INTEGER, '调色板大小');
    for (const [key, value] of indexed(sections.get('COLOR TABLE'), limit, '颜色')) table.set(key, toHex(value.split(',')));
    function resolve(value, fallback) {
      if (value === undefined) return fallback;
      const [key, ...rgb] = value.split(',');
      const index = integer(key.trim(), 0, limit, '纱线颜色编号');
      // Older writers append an obsolete RGB tuple. The palette index takes precedence.
      if (rgb.length && (rgb.length !== 3 || rgb.some(c => !/^\d+$/.test(c.trim())))) fail('纱线颜色应为调色板编号或编号加三个 RGB 分量。');
      if (table.has(index)) return table.get(index);
      if (index === 0 && rgb.length) return toHex(rgb);
      if (index === 0) return fallback;
      fail(`调色板中缺少颜色 ${index}，请从原软件连同调色板一起导出。`);
    }
    const yarn = (section, count, label, fallback) => {
      const base = resolve(sections.get(section)?.get('COLOR'), fallback);
      const overrides = indexed(sections.get(`${section} COLORS`), count, `${label}颜色`);
      const colors = new Set();
      for (let i = 1; i <= count; i++) colors.add(resolve(overrides.get(i), base));
      if (colors.size !== 1) fail(`${label}使用了多色纱线，请在原软件中将${label}设为一种颜色后导入。`);
      return colors.values().next().value;
    };
    // A structure-only WIF specifies no yarn colors. Use the traditional black/white diagram.
    return { warp: yarn('WARP', warpCount, '经线', '#000000'), weft: yarn('WEFT', weftCount, '纬线', '#ffffff') };
  }

  function parse(text) {
    const sections = readSections(text);
    if (sections.get('WIF')?.get('VERSION') !== '1.1') fail('请选择 Version=1.1 的 WIF 织谱。');
    const contents = sections.get('CONTENTS');
    if (sections.has('LIFTPLAN') || yes.test(contents?.get('LIFTPLAN'))) {
      fail('这是提综计划（LIFTPLAN）。请从原软件导出包含绑综和踩踏顺序的踏板织谱。');
    }
    for (const [key, value] of contents || []) {
      if (sectionsUsed.has(key) && yes.test(value) && !sections.has(key)) fail(`目录列出的 [${key}] 段缺失，请重新导出完整的 WIF 文件。`);
    }
    const weaving = sections.get('WEAVING');
    const shed = weaving?.get('RISING SHED');
    if (shed !== undefined && !yes.test(shed)) fail('仅支持上开口织谱，请检查 [WEAVING] 的 Rising Shed。');
    const shafts = integer(weaving?.get('SHAFTS'), 1, 4, '综框数');
    const treadles = integer(weaving?.get('TREADLES'), 1, 4, '踏板数');
    const warpCount = integer(sections.get('WARP')?.get('THREADS'), 1, 64, '经线数');
    const weftCount = integer(sections.get('WEFT')?.get('THREADS'), 1, 64, '纬线数');
    const title = sections.get('TEXT')?.get('TITLE');
    const draft = {
      name: title?.trim() ? title : '导入织样',
      threading: readSteps(sections.get('THREADING'), warpCount, shafts, '穿综').reverse(),
      treadling: readSteps(sections.get('TREADLING'), weftCount, treadles, '踩踏'),
      tieup: readTieup(sections.get('TIEUP'), shafts, treadles),
      ...readColors(sections, warpCount, weftCount),
    };
    if (!loom.validate(draft)) fail('请将 [TEXT] 中的标题改为 1 至 40 个可打印字符后导入。');
    return draft;
  }

  const wif = { stringify, parse };
  globalThis.Wif = wif;
  if (typeof module !== 'undefined' && module.exports) module.exports = wif;
})();

(function () {
  'use strict';

  // Number the shafts and treadles from zero inside the studio.
  // Each tie-up row lists the shafts lifted by one treadle, left to right.
  const straight = [0, 1, 2, 3, 0, 1, 2, 3];
  const point = [0, 1, 2, 3, 3, 2, 1, 0];
  const twill = ['1100', '0110', '0011', '1001'];
  const balanced = [0, 0, 0, 0, 1, 1, 1, 1];

  function makePreset(id, name, en, description, threading, treadling, lifts,
                      warpColors, weftColors, warpOrder, weftOrder) {
    return {
      id, name, en, description, threading: [...threading], treadling: [...treadling],
      tieup: lifts.map(row => Array.from(row, bit => bit === '1')),
      warpColors, weftColors, warpOrder: [...warpOrder], weftOrder: [...weftOrder],
    };
  }

  const presets = [
    makePreset(
      'ridge-herringbone', '山脊斜纹', 'Ridge Herringbone',
      '四根经线走一道斜坡，再错开两综折返，靛蓝与米白交织出一列列人字纹。',
      [0, 1, 2, 3, 1, 0, 3, 2], straight, twill,
      ['#294a82', '#36528a'], ['#eadfc5', '#f1e7d2'],
      [0, 0, 0, 1, 0, 0, 0, 1], [0, 0, 1, 0, 0, 0, 1, 0]
    ),
    makePreset(
      'field-windowpane', '林地窗格', 'Field Windowpane',
      '深绿平纹中，经纬每八根各掺入一根浅纱。两道细线相遇，就框出一个小窗格。',
      straight, straight, ['1010', '0101', '1010', '0101'],
      ['#304f42', '#dbd1a9'], ['#54705a', '#e7dbb8'],
      [0, 0, 0, 0, 0, 0, 0, 1], [0, 0, 0, 0, 0, 0, 0, 1]
    ),
    makePreset(
      'clay-houndstooth', '赤陶千鸟', 'Clay Houndstooth',
      '四根深色、四根浅色的纱轮换铺开。二上二下的斜纹把方格拉出尖角。',
      straight, straight, twill,
      ['#a44737', '#f2dfbb'], ['#a44737', '#f2dfbb'], balanced, balanced
    ),
    makePreset(
      'plum-diamond', '梅紫菱纹', 'Plum Diamond',
      '穿综与踩踏同时在两端回折，尖端各停两步。梅紫色的斜线合拢成菱形。',
      point, point, twill,
      ['#633650', '#75405a'], ['#ebbbc0', '#e0a8b1'],
      [0, 0, 0, 1, 1, 0, 0, 0], [0, 0, 0, 1, 1, 0, 0, 0]
    ),
    makePreset(
      'dusk-basket', '暮色方平', 'Dusk Basket',
      '两根经线并行，两根纬线同行，成对交错成篮筐般的方格。',
      straight, straight, ['1100', '1100', '0011', '0011'],
      ['#1c515d', '#27626a'], ['#a7c6c7', '#b9d3ca'],
      balanced, balanced
    ),
    makePreset(
      'ochre-twill', '赭金斜纹', 'Ochre Twill',
      '每根经线浮过三根纬线，再沉入一根。金赭经纱铺满正面，深褐纬纱沿斜线露出。',
      straight, straight, ['1110', '0111', '1011', '1101'],
      ['#d7a44e', '#f0c97a'], ['#694332', '#8d6042'],
      [0, 0, 0, 1, 0, 0, 0, 1], balanced
    ),
  ];

  function cloneDraft(draft) {
    return {
      id: draft.id, name: draft.name, en: draft.en, description: draft.description,
      threading: [...draft.threading], treadling: [...draft.treadling],
      tieup: draft.tieup.map(row => [...row]),
      warpColors: [...draft.warpColors], weftColors: [...draft.weftColors],
      warpOrder: [...draft.warpOrder], weftOrder: [...draft.weftOrder],
    };
  }

  // Array.prototype.every skips holes, which must count as invalid yarns.
  function listOf(value, length, accepts) {
    return Array.isArray(value) && value.length === length && [...value].every(accepts);
  }

  function indexes(value, limit) {
    return listOf(value, 8, i => Number.isInteger(i) && i >= 0 && i < limit);
  }

  function palette(value) {
    return Array.isArray(value) && value.length > 0 && value.length <= 16 &&
      [...value].every(color => typeof color === 'string' && /^#[0-9a-f]{6}$/i.test(color));
  }

  function validDraft(draft) {
    if (!draft || typeof draft !== 'object') return false;
    const labels = [draft.id, draft.name, draft.en, draft.description];
    return labels.every(s => typeof s === 'string' && s.trim().length > 0) &&
      indexes(draft.threading, 4) && indexes(draft.treadling, 4) &&
      listOf(draft.tieup, 4, row => listOf(row, 4, cell => typeof cell === 'boolean')) &&
      palette(draft.warpColors) && palette(draft.weftColors) &&
      indexes(draft.warpOrder, draft.warpColors.length) &&
      indexes(draft.weftOrder, draft.weftColors.length);
  }

  function warpOnTop(draft, end, pick) {
    const shaft = draft.threading[((end % 8) + 8) % 8];
    const treadle = draft.treadling[((pick % 8) + 8) % 8];
    return draft.tieup[treadle][shaft];
  }

  function longestCircularRun(line) {
    const gap = line.indexOf(false);
    if (gap === -1) return Infinity;
    let best = 0;
    let run = 0;
    for (let step = 1; step <= line.length; step++) {
      run = line[(gap + step) % line.length] ? run + 1 : 0;
      best = Math.max(best, run);
    }
    return best;
  }

  // Front-face floats in ends/picks. A fully exposed yarn spans infinite repeats.
  function floatStats(draft) {
    let warp = 0;
    let weft = 0;
    for (let i = 0; i < 8; i++) {
      const column = Array.from({length: 8}, (_, pick) => warpOnTop(draft, i, pick));
      const row = Array.from({length: 8}, (_, end) => !warpOnTop(draft, end, i));
      warp = Math.max(warp, longestCircularRun(column));
      weft = Math.max(weft, longestCircularRun(row));
    }
    return {warp, weft};
  }

  // WIF numbers shafts, treadles, yarns and palette entries starting at one.
  function toWif(draft) {
    if (!validDraft(draft)) throw new TypeError('Invalid weaving draft');
    const colors = [...new Set([...draft.warpColors, ...draft.weftColors].map(c => c.toLowerCase()))];
    const colorIndex = color => colors.indexOf(color.toLowerCase()) + 1;
    const numbered = values => values.map((value, i) => (i + 1) + '=' + value);
    const warp = draft.warpOrder.map(i => colorIndex(draft.warpColors[i]));
    const weft = draft.weftOrder.map(i => colorIndex(draft.weftColors[i]));
    const colorRows = colors.map(color =>
      [1, 3, 5].map(start => parseInt(color.slice(start, start + 2), 16)).join(',')
    );
    const lifts = draft.tieup.map(row => {
      const shafts = row.flatMap((raised, i) => raised ? [i + 1] : []);
      return shafts.join(',') || '0';
    });

    const sections = {
      'WEAVING': ['Shafts=4', 'Treadles=4', 'Rising Shed=true'],
      'WARP': ['Threads=8', 'Color=' + warp[0], 'Units=Centimeters'],
      'WEFT': ['Threads=8', 'Color=' + weft[0], 'Units=Centimeters'],
      'COLOR PALETTE': ['Entries=' + colors.length, 'Range=0,255'],
      'COLOR TABLE': numbered(colorRows),
      'THREADING': numbered(draft.threading.map(i => i + 1)),
      'TIEUP': numbered(lifts),
      'TREADLING': numbered(draft.treadling.map(i => i + 1)),
      'WARP COLORS': numbered(warp),
      'WEFT COLORS': numbered(weft),
    };
    const lines = [
      '[WIF]', 'Version=1.1', 'Date=April 20, 1997', 'Developers=wif@mhsoft.com',
      'Source Program=Selvedge Studio', 'Source Version=1.0', '', '[CONTENTS]',
      ...Object.keys(sections).map(name => name + '=true'),
    ];
    for (const [name, entries] of Object.entries(sections)) {
      lines.push('', '[' + name + ']', ...entries);
    }
    return lines.join('\r\n') + '\r\n';
  }

  const api = {presets, cloneDraft, validDraft, warpOnTop, floatStats, toWif};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (typeof window !== 'undefined') window.Weave = api;
})();

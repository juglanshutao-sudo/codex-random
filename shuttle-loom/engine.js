/* Four-shaft, rising-shed loom. All draft indices are zero based. */
(() => {
  'use strict';

  const straight = [0, 1, 2, 3];
  const pointed = [0, 1, 2, 3, 2, 1];
  const twill = [[0, 1], [1, 2], [2, 3], [3, 0]];

  function sample(id, name, english, threading, treadling, ties, warpColors, weftColors, warpOrder, weftOrder) {
    const tieup = ties.map(shafts => straight.map(shaft => shafts.includes(shaft)));
    return { id, name, english, draft: {
      threading: [...threading], treadling: [...treadling], tieup,
      warpColors, weftColors, warpOrder, weftOrder,
    }};
  }

  const presets = [
    sample('vermilion', '朱砂斜纹', 'Vermilion Twill', straight, straight, twill,
      ['#b94432', '#742e28', '#edd4a9', '#d9826a'],
      ['#ba4c38', '#f1d7b8', '#8e382d', '#d48776'],
      [0,0,0,0,0,0,0,0,0,0,3,3,0,0,0,0,1,1,2,2,1,1,0,0],
      [0,0,0,0,0,0,0,0,0,0,3,3,3,3,0,0,2,2,1,1,1,1,2,2]),
    sample('indigo', '靛蓝折纹', 'Indigo Herringbone', [0,1,2,3,1,0,3,2], straight, twill,
      ['#284a75', '#456b8b', '#233951', '#cbc8a6'],
      ['#b3b9ab', '#718c9b', '#f0d7b0', '#546c82'],
      [0,0,0,0,0,0,0,0,1,1,1,1,2,2,3,2],
      [0,0,0,0,0,0,0,0,1,1,2,2,1,1,3,3]),
    sample('moss', '苔绿菱纹', 'Moss Diamond', pointed, pointed, twill,
      ['#546747', '#7a8961', '#d8c477', '#394b3b'],
      ['#b5ad83', '#8b996c', '#ddce9b', '#516545'],
      [0,0,0,0,0,3,3,0,0,1,2,1], [0,0,0,0,0,1,1,0,0,2,3,2]),
    sample('ochre', '赭石方平', 'Ochre Basketweave', straight, straight, [[0,1],[0,1],[2,3],[2,3]],
      ['#ad753b', '#745338', '#e3c389', '#bd935f'],
      ['#ddc29b', '#9b754c', '#c49352', '#785940'],
      [0,0,0,0,2,2,2,2,2,2,2,2,1,1,3,3], [0,0,0,0,0,0,0,0,2,2,2,2,1,1,3,3]),
  ];

  function clone(draft) {
    return {
      threading: [...draft.threading], treadling: [...draft.treadling],
      tieup: draft.tieup.map(row => [...row]),
      warpColors: [...draft.warpColors], weftColors: [...draft.weftColors],
      warpOrder: [...draft.warpOrder], weftOrder: [...draft.weftOrder],
    };
  }

  function series(value, min, max, accepts) {
    if (!Array.isArray(value) || value.length < min || value.length > max) return false;
    // Array#every skips holes, which would let undefined positions through.
    for (const entry of value) if (!accepts(entry)) return false;
    return true;
  }

  function validate(draft) {
    if (!draft || typeof draft !== 'object') return false;
    const index = value => Number.isInteger(value) && value >= 0 && value < 4;
    const color = value => typeof value === 'string' && /^#[0-9a-f]{6}$/i.test(value);
    const tie = row => series(row, 4, 4, value => typeof value === 'boolean');
    return series(draft.threading, 4, 32, index) && series(draft.treadling, 4, 32, index) &&
      series(draft.tieup, 4, 4, tie) && series(draft.warpColors, 4, 4, color) &&
      series(draft.weftColors, 4, 4, color) && series(draft.warpOrder, 1, 32, index) &&
      series(draft.weftOrder, 1, 32, index);
  }

  function at(sequence, position) {
    const index = position % sequence.length;
    return sequence[index < 0 ? index + sequence.length : index];
  }

  function isWarpUp(draft, x, y) {
    return draft.tieup[at(draft.treadling, y)][at(draft.threading, x)];
  }

  function yarnAt(draft, x, y) {
    return isWarpUp(draft, x, y) ? draft.warpColors[at(draft.warpOrder, x)] :
      draft.weftColors[at(draft.weftOrder, y)];
  }

  function commonRepeat(a, b) {
    let x = a, y = b;
    while (y) [x, y] = [y, x % y];
    return a / x * b;
  }

  // A float may cross the join between two repeats, or run along the reverse.
  function longestFloat(faces) {
    if (faces.every(face => face === faces[0])) return Infinity;
    let longest = 1;
    let run = 1;
    for (let i = 1; i < faces.length * 2; i++) {
      run = faces[i % faces.length] === faces[(i - 1) % faces.length] ? run + 1 : 1;
      longest = Math.max(longest, run);
    }
    return longest;
  }

  function stats(draft) {
    const warpFloats = Array.from(new Set(draft.threading), shaft =>
      longestFloat(draft.treadling.map(pedal => draft.tieup[pedal][shaft])));
    const weftFloats = Array.from(new Set(draft.treadling), pedal =>
      longestFloat(draft.threading.map(shaft => draft.tieup[pedal][shaft])));
    return {
      maxWarpFloat: Math.max(...warpFloats), maxWeftFloat: Math.max(...weftFloats),
      warpPeriod: commonRepeat(draft.threading.length, draft.warpOrder.length),
      weftPeriod: commonRepeat(draft.treadling.length, draft.weftOrder.length),
    };
  }

  function toWIF(draft, title = 'Shuttle Loom') {
    if (!validate(draft)) throw new TypeError('Invalid weaving draft');
    const {warpPeriod, weftPeriod} = stats(draft);
    const colors = [...new Set([...draft.warpColors, ...draft.weftColors].map(color => color.toLowerCase()))];
    const rgb = hex => [1,3,5].map(start => parseInt(hex.slice(start, start + 2), 16)).join(',');
    const colorIndex = hex => colors.indexOf(hex.toLowerCase()) + 1;
    const liftedShafts = draft.tieup.map(ties =>
      straight.filter(shaft => ties[shaft]).map(shaft => shaft + 1).join(',') || '0');
    const lines = (n, getValue) => Array.from({length:n}, (_, i) => (i + 1) + '=' + getValue(i));
    const safeTitle = String(title).replace(/[\u0000-\u001f\u007f\u2028\u2029]+/g, ' ').trim() || 'Shuttle Loom';
    const sections = {
      TEXT: ['Title=' + safeTitle],
      WEAVING: ['Shafts=4', 'Treadles=4', 'Rising Shed=true'],
      WARP: ['Threads=' + warpPeriod, 'Color=' + colorIndex(draft.warpColors[draft.warpOrder[0]])],
      WEFT: ['Threads=' + weftPeriod, 'Color=' + colorIndex(draft.weftColors[draft.weftOrder[0]])],
      'COLOR PALETTE': ['Entries=' + colors.length, 'Range=0,255'],
      'COLOR TABLE': lines(colors.length, i => rgb(colors[i])),
      THREADING: lines(warpPeriod, i => at(draft.threading, i) + 1),
      TIEUP: lines(4, pedal => liftedShafts[pedal]),
      TREADLING: lines(weftPeriod, i => at(draft.treadling, i) + 1),
      LIFTPLAN: lines(weftPeriod, i => liftedShafts[at(draft.treadling, i)]),
      'WARP COLORS': lines(warpPeriod, i => colorIndex(draft.warpColors[at(draft.warpOrder, i)])),
      'WEFT COLORS': lines(weftPeriod, i => colorIndex(draft.weftColors[at(draft.weftOrder, i)])),
    };
    // Use the historical revision date in the WIF 1.1 header.
    const blocks = [
      ['[WIF]', 'Version=1.1', 'Date=April 20, 1997', 'Developers=Shuttle Loom', 'Source Program=Shuttle Loom', 'Source Version=1.0'],
      ['[CONTENTS]', ...Object.keys(sections).map(name => name + '=true')],
      ...Object.entries(sections).map(([name, values]) => ['[' + name + ']', ...values]),
    ];
    return blocks.map(block => block.join('\r\n')).join('\r\n\r\n') + '\r\n';
  }

  const engine = {presets, clone, validate, isWarpUp, yarnAt, stats, toWIF};
  if (typeof module !== 'undefined' && module.exports) module.exports = engine;
  else globalThis.LoomEngine = engine;
})();

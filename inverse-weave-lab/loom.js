(() => {
  "use strict";

  const straight = [0, 1, 2, 3];
  const point = [0, 1, 2, 3, 2, 1];
  const pairs = [0, 0, 1, 1, 2, 2, 3, 3];
  const twill = [
    [true, true, false, false],
    [false, true, true, false],
    [false, false, true, true],
    [true, false, false, true]
  ];
  const tabby = [
    [true, false, true, false],
    [false, true, false, true],
    [true, false, true, false],
    [false, true, false, true]
  ];

  function clone(draft) {
    return {
      name: draft.name,
      threading: draft.threading.slice(),
      treadling: draft.treadling.slice(),
      tieup: draft.tieup.map(row => row.slice()),
      warp: draft.warp,
      weft: draft.weft
    };
  }

  function preset(id, english, name, warp, weft, threading, treadling, tieup) {
    return { id, english, draft: clone({ name, warp, weft, threading, treadling, tieup }) };
  }

  const presets = [
    preset("chevron", "Chevron Twill", "山形斜纹", "#263f69", "#eee0bf", point, straight, twill),
    preset("straight", "Straight Twill", "直斜纹", "#a64c39", "#f0dbc2", straight, straight, twill),
    preset("diamond", "Diamond Twill", "菱形斜纹", "#375b54", "#dbe1c7", point, point, twill),
    preset("basket", "Basketweave", "篮纹", "#997043", "#ede0ba", pairs, pairs, tabby),
    preset(
      "monks-belt", "Monk’s Belt", "僧带纹", "#664858", "#efc8b0",
      [0, 1, 0, 1, 0, 1, 2, 3, 2, 3, 2, 3],
      [0, 2, 1, 2, 0, 2, 1, 3, 0, 3, 1, 3],
      [tabby[0], tabby[1], [true, true, false, false], [false, false, true, true]]
    ),
    preset("plain", "Plain Weave", "平纹", "#4d6772", "#e5dfd1", straight, straight, tabby)
  ];

  const keys = ["name", "warp", "weft", "threading", "treadling", "tieup"];
  const hexColor = /^#[0-9a-f]{6}$/i;

  function validList(value, min, max, validItem) {
    if (!Array.isArray(value) || value.length < min || value.length > max) return false;
    for (let index = 0; index < value.length; index++) {
      if (!Object.hasOwn(value, index) || !validItem(value[index])) return false;
    }
    return true;
  }

  function validStep(step) {
    return Number.isInteger(step) && step >= 0 && step < 4;
  }

  function validRow(row) {
    return validList(row, 4, 4, cell => typeof cell === "boolean");
  }

  function validate(value) {
    if (!value || typeof value !== "object" || Array.isArray(value)) return false;
    if (Object.keys(value).length !== keys.length || !keys.every(key => Object.hasOwn(value, key))) return false;
    return typeof value.name === "string" && value.name.trim().length > 0 &&
      Array.from(value.name).length <= 40 && !/[\p{C}\p{Zl}\p{Zp}]/u.test(value.name) &&
      typeof value.warp === "string" && hexColor.test(value.warp) &&
      typeof value.weft === "string" && hexColor.test(value.weft) &&
      validList(value.threading, 1, 64, validStep) &&
      validList(value.treadling, 1, 64, validStep) &&
      validList(value.tieup, 4, 4, validRow);
  }

  function repeatIndex(index, length) {
    const remainder = index % length;
    return remainder < 0 ? remainder + length : remainder;
  }

  function warpOnTop(draft, x, y) {
    const shaft = draft.threading[repeatIndex(x, draft.threading.length)];
    const treadle = draft.treadling[repeatIndex(y, draft.treadling.length)];
    return draft.tieup[treadle][shaft];
  }

  // Start at a binding point so a float spanning the seam counts as one run.
  function longestFloat(strand) {
    const start = strand.findIndex(cell => cell !== strand[0]);
    if (start === -1) return Infinity;
    let longest = 0;
    let run = 0;
    let previous = strand[0];
    for (let offset = 0; offset < strand.length; offset++) {
      const current = strand[(start + offset) % strand.length];
      run = current === previous ? run + 1 : 1;
      longest = Math.max(longest, run);
      previous = current;
    }
    return longest;
  }

  function analyze(draft) {
    const rows = draft.treadling.map(treadle => draft.threading.map(shaft => draft.tieup[treadle][shaft]));
    const columns = draft.threading.map((_, x) => rows.map(row => row[x]));
    let visibleWarp = 0;
    for (const row of rows) {
      for (const cell of row) visibleWarp += Number(cell);
    }
    return {
      warpFloat: Math.max(...columns.map(longestFloat)),
      weftFloat: Math.max(...rows.map(longestFloat)),
      warpShare: visibleWarp / (draft.threading.length * draft.treadling.length)
    };
  }

  const loom = { presets, warpOnTop, validate, clone, analyze };
  globalThis.Loom = loom;
  if (typeof module !== "undefined" && module.exports) module.exports = loom;
})();

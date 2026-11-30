(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory(require("./loom.js"));
  else root.InverseLoom = factory(root.Loom);
})(globalThis, function (Loom) {
  "use strict";

  function fromDraft(draft) {
    if (!Loom.validateDraft(draft)) throw new Error("无法读取织样，请检查穿综、踏序和纱线数据。");
    return draft.treadling.map(treadle => draft.threading.map(shaft => draft.tieUp[treadle][shaft]));
  }

  function validateMatrix(matrix) {
    const width = matrix?.[0]?.length;
    if (!Array.isArray(matrix) || matrix.length < 1 || matrix.length > 24 ||
        !Number.isInteger(width) || width < 1 || width > 24) {
      throw new Error("浮沉图的经线、纬线各须有 1 至 24 根。");
    }
    for (const row of matrix) {
      if (!Array.isArray(row) || row.length !== width ||
          Array.from(row).some(value => typeof value !== "boolean")) {
        throw new Error("浮沉图须为完整的矩形，每一个交点都需指定经浮或纬浮。");
      }
    }
  }

  function groupSignatures(signatures) {
    const groups = new Map();
    signatures.forEach((bits, index) => {
      // Each signature contains at most 24 bits; its length is fixed along this axis.
      const key = bits.reduce((mask, up) => (mask << 1) | Number(up), 0);
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(index);
    });
    return Array.from(groups.values());
  }

  function analyze(matrix) {
    validateMatrix(matrix);
    // Ends sharing a shaft must rise together on every pick. With one treadle
    // per pick the same argument applies across rows. Grouping by equality
    // attains both lower bounds simultaneously; no search is necessary.
    const columns = matrix[0].map((_, x) => matrix.map(row => row[x]));
    const warpGroups = groupSignatures(columns);
    const pickGroups = groupSignatures(matrix);
    const shafts = warpGroups.length;
    const treadles = pickGroups.length;
    return { shafts, treadles, warpGroups, pickGroups, feasible: shafts <= 4 && treadles <= 4 };
  }

  function assignments(groups, length) {
    const slots = Array(length);
    groups.forEach((indices, slot) => {
      for (const index of indices) slots[index] = slot;
    });
    return slots;
  }

  function yarns(colors, length, fallback) {
    const valid = Array.isArray(colors) && colors.length === length
      && Array.from(colors).every(color => typeof color === "string" && /^#[0-9a-f]{6}$/i.test(color));
    return valid ? colors.slice() : Array(length).fill(fallback);
  }

  function synthesize(matrix, options = {}) {
    const { shafts, treadles, warpGroups, pickGroups, feasible } = analyze(matrix);
    if (!feasible) throw new Error("此图至少需要 " + shafts + " 片综框和 " + treadles + " 个踏板，超出四综四踏板的范围。");

    const width = matrix[0].length;
    const height = matrix.length;
    const tieUp = Array.from({ length: 4 }, () => Array(4).fill(false));
    pickGroups.forEach((picks, treadle) => {
      warpGroups.forEach((ends, shaft) => {
        tieUp[treadle][shaft] = matrix[picks[0]][ends[0]];
      });
    });
    const draft = {
      name: options?.name ?? "反推织样",
      threading: assignments(warpGroups, width),
      treadling: assignments(pickGroups, height),
      tieUp,
      warpColors: yarns(options?.warpColors, width, "#243149"),
      weftColors: yarns(options?.weftColors, height, "#e9d9b6")
    };
    // Keep externally supplied names subject to the same limits as WIF drafts.
    if (!Loom.validateDraft(draft)) draft.name = "反推织样";
    return draft;
  }

  return { fromDraft, analyze, synthesize };
});

(() => {
  "use strict";

  function checkMatrix(matrix) {
    if (!Array.isArray(matrix) || matrix.length < 1 || matrix.length > 64) {
      throw new TypeError("读布图的纬向行数须在 1 至 64 之间。");
    }
    const width = Array.isArray(matrix[0]) ? matrix[0].length : 0;
    if (width < 1 || width > 64) {
      throw new TypeError("读布图的经向列数须在 1 至 64 之间。");
    }
    for (let y = 0; y < matrix.length; y++) {
      const row = matrix[y];
      if (!Object.hasOwn(matrix, y) || !Array.isArray(row) || row.length !== width) {
        throw new TypeError(`第 ${y + 1} 行的格数与首行不一致。`);
      }
      for (let x = 0; x < width; x++) {
        if (!Object.hasOwn(row, x) || typeof row[x] !== "boolean") {
          throw new TypeError(`第 ${y + 1} 行、第 ${x + 1} 列须以布尔值表示经线是否在上。`);
        }
      }
    }
  }

  function readOptions(options) {
    if (Object.prototype.toString.call(options) !== "[object Object]" ||
        Object.keys(options).some(key => !["name", "warp", "weft"].includes(key))) {
      throw new TypeError("织样选项仅接受名称、经线颜色和纬线颜色。");
    }
    const { name = "反推织样", warp = "#263f69", weft = "#eee0bf" } = options;
    if (typeof name !== "string" || !name.trim() ||
        Array.from(name).length > 40 || /[\p{C}\p{Zl}\p{Zp}]/u.test(name)) {
      throw new TypeError("织样名称须为 1 至 40 个可显示字符。");
    }
    for (const [label, color] of [["经线", warp], ["纬线", weft]]) {
      if (typeof color !== "string" || !/^#[0-9a-f]{6}$/i.test(color)) {
        throw new TypeError(`${label}颜色须为六位十六进制色值，例如 #263f69。`);
      }
    }
    return { name, warp, weft };
  }

  // Identical strands share a loom control. The first strand in each group
  // supplies the face readings for that control's tie-up entries.
  function groupStrands(strands) {
    const signatures = new Map();
    const representatives = [];
    const groups = strands.map((strand, index) => {
      const signature = strand.map(Number).join("");
      if (!signatures.has(signature)) {
        signatures.set(signature, representatives.length);
        representatives.push(index);
      }
      return signatures.get(signature);
    });
    return { groups, representatives };
  }

  function compile(matrix, options = {}) {
    checkMatrix(matrix);
    const yarns = readOptions(options);
    const columns = matrix[0].map((_, x) => matrix.map(row => row[x]));
    const warp = groupStrands(columns);
    const weft = groupStrands(matrix);
    const shafts = warp.representatives.length;
    const treadles = weft.representatives.length;
    let draft = null;

    if (shafts <= 4 && treadles <= 4) {
      const tieup = Array.from({ length: 4 }, () => Array(4).fill(false));
      weft.representatives.forEach((y, treadle) => {
        warp.representatives.forEach((x, shaft) => {
          tieup[treadle][shaft] = matrix[y][x];
        });
      });
      draft = { ...yarns, threading: warp.groups.slice(), treadling: weft.groups.slice(), tieup };
    }

    return { shafts, treadles, draft, shaftGroups: warp.groups, treadleGroups: weft.groups };
  }

  const compiler = { compile };
  globalThis.WeaveCompiler = compiler;
  if (typeof module !== "undefined" && module.exports) module.exports = compiler;
})();

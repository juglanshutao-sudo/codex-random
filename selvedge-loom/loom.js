/* Four-shaft, rising-shed drawdowns. Array positions count from zero; WIF counts from one. */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.Loom = factory();
})(globalThis, function () {
  "use strict";

  const limit = 24;
  const ink = "#243149";
  const cream = "#e9d9b6";
  const twill = [[0, 1], [1, 2], [2, 3], [0, 3]];
  const tabby = [[0, 2], [1, 3], [0, 2], [1, 3]];
  const straight = [0, 1, 2, 3];

  function repeat(sequence, count) {
    return Array.from({ length: count }, (_, i) => sequence[i % sequence.length]);
  }

  function bands(...pairs) {
    return pairs.flatMap(([color, width]) => Array(width).fill(color));
  }

  // Warp and weft stripe sequences repeat independently of the shaft sequence.
  function sample(id, name, description, threading, treadling, lifts, warp, weft) {
    return { id, name, description, draft: {
      name,
      threading: repeat(threading, warp.length),
      treadling: repeat(treadling, weft.length),
      tieUp: lifts.map(shafts => straight.map(shaft => shafts.includes(shaft))),
      warpColors: warp.slice(), weftColors: weft.slice()
    } };
  }

  const pied = bands([ink, 4], [cream, 4]);
  const forest = bands(["#263f36", 6], ["#172f3b", 3], ["#bd974f", 1],
    ["#172f3b", 3], ["#263f36", 6], ["#332d31", 2], ["#e2d6ad", 1], ["#332d31", 2]);
  const tile = bands(["#8199a1", 3], ["#eee4cd", 5], ["#ac5946", 1],
    ["#eee4cd", 3]);
  const presets = [
    sample("houndstooth", "犬牙纹", "四深四浅的经纬在二上二下斜纹中交错，织出尖齿。", straight, straight, twill, pied, pied),
    sample("pine-tartan", "松林格", "墨绿与藏蓝交叠，细金线穿过宽格。", straight, straight, twill, forest, forest),
    sample("chevron", "山形斜纹", "穿综在峰顶转向，铁锈色与麦色沿斜纹折返。", [0, 1, 2, 3, 2, 1], straight, twill,
      Array(12).fill("#9e4e32"), Array(8).fill("#ead3a6")),
    sample("basket-check", "海盐平纹", "细红经线穿过雾蓝条带，一上一下织成浅色方格。", straight, straight, tabby, tile, tile)
  ];

  function clone(draft) {
    return {
      name: draft.name, threading: draft.threading.slice(), treadling: draft.treadling.slice(),
      tieUp: draft.tieUp.map(row => row.slice()),
      warpColors: draft.warpColors.slice(), weftColors: draft.weftColors.slice()
    };
  }

  function vector(value, min, max, predicate) {
    return Array.isArray(value) && value.length >= min && value.length <= max
      && Array.from(value).every(predicate);
  }

  function validateDraft(draft) {
    if (!draft || typeof draft.name !== "string" || draft.name !== draft.name.trim()
      || draft.name.length < 1 || draft.name.length > 100 || /[\x00-\x1f\x7f\ud800-\udfff]/u.test(draft.name)) return false;
    const index = value => Number.isInteger(value) && value >= 0 && value < 4;
    const hex = value => typeof value === "string" && /^#[0-9a-f]{6}$/i.test(value);
    return vector(draft.threading, 1, limit, index) && vector(draft.treadling, 1, limit, index)
      && vector(draft.warpColors, draft.threading.length, draft.threading.length, hex)
      && vector(draft.weftColors, draft.treadling.length, draft.treadling.length, hex)
      && vector(draft.tieUp, 4, 4, row => vector(row, 4, 4, bit => typeof bit === "boolean"));
  }

  function wrap(index, length) {
    const remainder = index % length;
    return remainder < 0 ? remainder + length : remainder;
  }

  function warpOnTop(draft, x, y) {
    const shaft = draft.threading[wrap(x, draft.threading.length)];
    const treadle = draft.treadling[wrap(y, draft.treadling.length)];
    return draft.tieUp[treadle][shaft];
  }

  // Starting just after a binding point makes the last/first boundary ordinary.
  function longestFloat(line) {
    const bindingPoint = line.indexOf(false);
    if (bindingPoint === -1) return Infinity;
    let run = 0;
    let longest = 0;
    for (let i = 1; i < line.length; i++) {
      run = line[(bindingPoint + i) % line.length] ? run + 1 : 0;
      longest = Math.max(longest, run);
    }
    return longest;
  }

  function analyzeFloats(draft) {
    const warpRuns = draft.threading.map(shaft =>
      longestFloat(draft.treadling.map(treadle => draft.tieUp[treadle][shaft])));
    const weftRuns = draft.treadling.map(treadle =>
      longestFloat(draft.threading.map(shaft => !draft.tieUp[treadle][shaft])));
    return { warp: Math.max(...warpRuns), weft: Math.max(...weftRuns) };
  }

  function toWif(draft) {
    if (!validateDraft(draft)) throw new Error("织纹数据不完整，无法导出。");
    const colors = [...new Set([...draft.warpColors, ...draft.weftColors].map(s => s.toLowerCase()))];
    const colorId = hex => colors.indexOf(hex.toLowerCase()) + 1;
    const numbered = values => values.map((value, i) => (i + 1) + "=" + value);
    const rgb = hex => hex.slice(1).match(/../g).map(channel => parseInt(channel, 16)).join(",");
    // WIF 1.1 text fields are ASCII. Keep the complete title in a private section.
    const asciiTitle = /^[ -~]+$/.test(draft.name);
    const title = asciiTitle ? draft.name : (presets.find(p => p.name === draft.name)?.id || "Selvedge sample");
    const ties = draft.tieUp.flatMap((row, treadle) => {
      const shafts = row.flatMap((up, i) => up ? [i + 1] : []);
      return shafts.length ? [(treadle + 1) + "=" + shafts.join(",")] : [];
    });
    const sections = [
      ["TEXT", ["Title=" + title]],
      ["WEAVING", ["Shafts=4", "Treadles=4", "Rising Shed=true"]],
      ["WARP", ["Threads=" + draft.threading.length, "Color=" + colorId(draft.warpColors[0]), "Units=Centimeters"]],
      ["WEFT", ["Threads=" + draft.treadling.length, "Color=" + colorId(draft.weftColors[0]), "Units=Centimeters"]],
      ["THREADING", numbered(draft.threading.map(index => index + 1))],
      ["TREADLING", numbered(draft.treadling.map(index => index + 1))],
      ["TIEUP", ties],
      ["COLOR PALETTE", ["Entries=" + colors.length, "Range=0,255"]],
      ["COLOR TABLE", numbered(colors.map(rgb))],
      ["WARP COLORS", numbered(draft.warpColors.map(colorId))],
      ["WEFT COLORS", numbered(draft.weftColors.map(colorId))]
    ];
    if (!asciiTitle) sections.push(["PRIVATE SELVEDGE TITLE", ["UTF8=" + encodeURIComponent(draft.name)]]);
    const header = ["[WIF]", "Version=1.1", "Date=April 20, 1997", "Developers=wif@mhsoft.com",
      "Source Program=Selvedge Loom", "Source Version=1.0", "", "[CONTENTS]",
      ...sections.map(([name]) => name + "=true")];
    return [...header, ...sections.flatMap(([name, rows]) => ["", "[" + name + "]", ...rows]), ""].join("\r\n");
  }

  function readSections(text) {
    if (typeof text !== "string" || text.length > 262144) throw new Error("请选择 256 KB 以内的 WIF 文本。");
    const sections = new Map();
    let section;
    let sectionName;
    for (const raw of text.replace(/^\uFEFF/, "").split(/\r\n|\n|\r/)) {
      const line = raw.trim();
      if (!line || line.startsWith(";")) continue;
      const heading = /^\[([^\[\]]+)\]$/.exec(line);
      if (heading) {
        sectionName = heading[1].trim().toUpperCase();
        if (sections.has(sectionName)) throw new Error("WIF 分节重复。");
        section = new Map();
        sections.set(sectionName, section);
        continue;
      }
      const separator = line.indexOf("=");
      if (!section || separator < 1) throw new Error("WIF 行格式错误。");
      const rawKey = line.slice(0, separator).trim().toUpperCase();
      const key = /^\d+$/.test(rawKey) ? rawKey.replace(/^0+(?=\d)/, "") : rawKey;
      if (section.has(key)) throw new Error(sectionName + " 的键 " + key + " 重复。");
      let value = line.slice(separator + 1).trim();
      if (sectionName !== "TEXT" && sectionName !== "NOTES") value = value.split(";", 1)[0].trim();
      section.set(key, value);
    }
    return sections;
  }

  function integer(value, min, max, field) {
    const number = Number(value);
    if (typeof value !== "string" || !/^\d+$/.test(value) || !Number.isSafeInteger(number)
      || number < min || number > max) throw new Error(field + " 超出范围或格式有误。");
    return number;
  }

  function indexed(sections, name, count, parse, fallback) {
    const entries = Array(count).fill(fallback);
    for (const [key, value] of sections.get(name) || []) {
      const index = integer(key, 1, count, name) - 1;
      entries[index] = parse(value);
    }
    if (entries.includes(undefined)) throw new Error(name + " 缺少必要的条目。");
    return entries;
  }

  function fromWif(text) {
    const sections = readSections(text);
    const field = (section, key) => sections.get(section)?.get(key);
    if (field("WIF", "VERSION") !== "1.1" || !sections.has("CONTENTS")) throw new Error("请选择 WIF 1.1 织造文件。");
    const isTrue = value => /^(true|yes|on|1)$/i.test(value);
    for (const name of sections.keys()) {
      if (name !== "WIF" && name !== "CONTENTS" && !isTrue(field("CONTENTS", name))) {
        throw new Error("WIF 目录未声明 " + name + " 分节。");
      }
    }
    if (field("WEAVING", "SHAFTS") !== "4" || field("WEAVING", "TREADLES") !== "4"
      || sections.has("LIFTPLAN") || !isTrue(field("WEAVING", "RISING SHED"))) {
      throw new Error("仅支持四综四踏板的上开口绑综织样。");
    }
    if (!sections.has("TIEUP")) throw new Error("WIF 缺少绑综表。");
    const ends = integer(field("WARP", "THREADS"), 1, limit, "经线数（1–24）");
    const picks = integer(field("WEFT", "THREADS"), 1, limit, "纬线数（1–24）");
    const shaftOrTreadle = value => integer(value, 1, 4, "穿综或踏板（每格一项）") - 1;
    const threading = indexed(sections, "THREADING", ends, shaftOrTreadle);
    const treadling = indexed(sections, "TREADLING", picks, shaftOrTreadle);
    const tieUp = indexed(sections, "TIEUP", 4, value => value, "0").map(value => {
      const shafts = value === "0" ? [] : value.split(",").map(part => shaftOrTreadle(part.trim()));
      if (new Set(shafts).size !== shafts.length) throw new Error("同一踏板的综框编号重复。");
      return straight.map(i => shafts.includes(i));
    });

    let palette = [];
    if (sections.has("COLOR TABLE") || sections.has("COLOR PALETTE")) {
      const count = integer(field("COLOR PALETTE", "ENTRIES"), 1, 1024, "色卡数量");
      const range = (field("COLOR PALETTE", "RANGE") || "").split(",")
        .map(part => integer(part.trim(), 0, 65535, "色值范围"));
      if (range.length !== 2 || range[1] <= range[0]) throw new Error("WIF 色值范围有误。");
      palette = indexed(sections, "COLOR TABLE", count, value => {
        const channels = value.split(",").map(part => integer(part.trim(), range[0], range[1], "RGB"));
        if (channels.length !== 3) throw new Error("WIF 颜色需要三个分量。");
        return "#" + channels.map(c => Math.round(255 * (c - range[0]) / (range[1] - range[0]))
          .toString(16).padStart(2, "0")).join("");
      });
    }

    function yarnColors(axis, length, fallbackColor) {
      const lookup = value => palette[integer(value, 1, palette.length, axis + " 色号") - 1];
      const defaultId = field(axis, "COLOR");
      const base = defaultId === undefined ? fallbackColor : lookup(defaultId);
      return indexed(sections, axis + " COLORS", length, lookup, base);
    }

    let name = field("TEXT", "TITLE") || "导入织样";
    const encodedTitle = field("PRIVATE SELVEDGE TITLE", "UTF8");
    if (encodedTitle) {
      try { name = decodeURIComponent(encodedTitle); }
      catch { throw new Error("织样名称编码有误。"); }
    }
    const draft = {
      name,
      threading, treadling, tieUp,
      warpColors: yarnColors("WARP", ends, ink),
      weftColors: yarnColors("WEFT", picks, cream)
    };
    if (!validateDraft(draft)) throw new Error("织样名称或数据格式有误。");
    return draft;
  }

  return { presets, clone, warpOnTop, analyzeFloats, validateDraft, toWif, fromWif };
});

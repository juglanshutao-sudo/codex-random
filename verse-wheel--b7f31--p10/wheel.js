/* Fixed 32-bit arithmetic and purpose-separated streams keep a reading portable. */
(function (root) {
  "use strict";
  const states = ["eye", "ear", "hand"];
  const sense = {eye: "目光", ear: "声息", hand: "指间"};
  const labels = {button: "白瓷扣", letter: "渡字戳", bell: "铜铃舌"};
  const choices = {keep: "留在此岸", cross: "带去对岸"};
  const headings = ["开窗", "点名", "候船", "验物", "离桩", "封底"];
  const defaults = {v: "1", seed: "芦花白", motif: "button", act: "cross"};
  function normalize(input) {
    const {v, motif, act} = {...defaults, ...input};
    let {seed} = {...defaults, ...input};
    if (v !== "1") throw new Error("此书签的排印版本无法识别。");
    if (typeof seed !== "string") throw new Error("请写下种子。");
    seed = seed.normalize("NFC").trim();
    if (!seed || Array.from(seed).length > 40 || /[\p{C}]/u.test(seed)) {
      throw new Error("种子须为 1 到 40 个可见字符。");
    }
    if (!Object.hasOwn(labels, motif)) throw new Error("请选择一件交接物。");
    if (!Object.hasOwn(choices, act)) throw new Error("请选择物件的去向。");
    return {v, seed, motif, act};
  }
  function hash(key) {
    let h = 2166136261;
    for (const byte of new TextEncoder().encode(key)) h = Math.imul(h ^ byte, 16777619);
    h ^= h >>> 16; h = Math.imul(h, 0x21f0aaad);
    h ^= h >>> 15; h = Math.imul(h, 0x735a2d97);
    return (h ^ (h >>> 15)) >>> 0;
  }
  function select(list, seed, place) {
    return list[hash(JSON.stringify(["1", seed, place])) % list.length];
  }
  function route(seed, start) {
    let from = start;
    return headings.map((_, i) => {
      const to = select(states.filter(s => s !== from), seed, "turn" + i);
      const step = {from, to}; from = to;
      return step;
    });
  }
  function bookmark(input) {
    return new URLSearchParams(normalize(input)).toString();
  }
  function parseBookmark(raw) {
    const params = new URLSearchParams(raw.replace(/^[?#]/, ""));
    const keys = Object.keys(defaults);
    if ([...params.keys()].length !== keys.length || keys.some(k=>params.getAll(k).length!==1)) {
      throw Error("书签缺少字段，或含有重复字段。");
    }
    return normalize(Object.fromEntries(params));
  }
  const api = {bookmark, parseBookmark, states, sense, labels, choices, headings, defaults, normalize, hash, select, route};
  root.Wheel = api;
  if (typeof module !== "undefined") module.exports = api;
})(globalThis);

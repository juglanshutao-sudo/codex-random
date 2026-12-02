"use strict";

const DiceClub = (() => {
  const dice = [
    { name: "Garnet", faces: [2, 2, 3, 10, 10, 10], color: "#ac4839", ink: "#80342d", light: "#d57561" },
    { name: "Ochre", faces: [1, 1, 9, 9, 9, 12], color: "#b78028", ink: "#825820", light: "#dca84f" },
    { name: "Jade", faces: [5, 5, 6, 8, 8, 8], color: "#39836e", ink: "#2a594c", light: "#67a48c" },
    { name: "Lapis", faces: [4, 4, 7, 7, 7, 11], color: "#537796", ink: "#3e536d", light: "#7998ae" }
  ];
  const rivals = [
    { name: "The Courier", rule: "After the opener, takes one of the next two dice clockwise, then advances to the next unused die." },
    { name: "The Surveyor", rule: "After the opener, crosses to the opposite die, then takes either neighbor." },
    { name: "The Mimic", rule: "After the opener, picks the strongest unused counter to your lead, then to your second die. Breaks equal odds by club order." }
  ];
  function requireThat(condition, message) {
    if (!condition) throw new Error(message);
  }
  function checkSeed(seed) {
    requireThat(typeof seed === "string" && /^[A-Za-z0-9_-]{1,32}$/.test(seed), "Use 1–32 letters, numbers, dashes or underscores for the seed.");
  }
  // FNV-1a followed by a 32-bit avalanche. Distinct labels pre-allocate every cast.
  function randomIndex(seed, label, size) {
    const input = seed + "/" + label;
    let hash = 2166136261;
    for (const letter of input) hash = Math.imul(hash ^ letter.charCodeAt(0), 16777619);
    function mix(value) {
      value = Math.imul(value ^ (value >>> 16), 0x85ebca6b);
      value = Math.imul(value ^ (value >>> 13), 0xc2b2ae35);
      return (value ^ (value >>> 16)) >>> 0;
    }
    const limit = 0x100000000 - 0x100000000 % size;
    for (let attempt = 0; ; attempt++) {
      const word = mix((hash + Math.imul(attempt, 0x9e3779b9)) >>> 0);
      if (word < limit) return word % size;
    }
  }
  // Integer count out of 72 equally weighted face/coin outcomes.
  function chance(id, other) {
    let wins = 0;
    for (const a of dice[id].faces)
      for (const b of dice[other].faces) wins += a === b ? 1 : a > b ? 2 : 0;
    return wins;
  }
  function redrawChance(id, target) {
    return dice[id].faces.reduce((n, face) => n + (face === target ? 1 : face > target ? 2 : 0), 0);
  }
  function opener(seed, table) { return randomIndex(seed, "opening/" + table, 4); }
  function lineup(seed, table, order) {
    return tacticalLineup(table, order, opener(seed, table), randomIndex(seed, "serve/" + table, 2));
  }
  function tacticalLineup(table, order, start, serve) {
    if (table === 0) {
      const second = (start + 1 + serve) % 4;
      return [start, second, (second + 1) % 4];
    }
    if (table === 1) return [start, (start + 2) % 4, (start + (serve ? 3 : 1)) % 4];
    const picked = [start];
    for (const lead of order.slice(0, 2)) {
      const remaining = [0, 1, 2, 3].filter(id => !picked.includes(id));
      remaining.sort((a, b) => chance(b, lead) - chance(a, lead) || a - b);
      picked.push(remaining[0]);
    }
    return picked;
  }
  function initial(seed) {
    checkSeed(seed);
    return { seed, phase: "draft", table: 0, duel: 0, reserve: 2, order: [], rivalOrder: [], current: null, results: [], actions: [] };
  }
  function cast(state, die, label) {
    return dice[die].faces[randomIndex(state.seed, [state.table, state.duel, label].join("/"), 6)];
  }
  function showCast(s) {
    const you = s.order[s.duel], rival = s.rivalOrder[s.duel];
    s.current = { table: s.table, duel: s.duel, you, rival, original: cast(s, you, "player"), enemy: cast(s, rival, "rival") };
    s.phase = "decision";
  }
  function act(state, action) {
    requireThat(action && typeof action === "object" && !Array.isArray(action), "Bad action.");
    const s = structuredClone(state);
    if (s.phase === "draft") {
      const o = action.order;
      requireThat(action.type === "draft" && Array.isArray(o) && o.length === 3 && new Set(o).size === 3 &&
        o.every(id => Number.isInteger(id) && id >= 0 && id < 4), "Choose three different dice.");
      s.order = [...o]; s.rivalOrder = lineup(s.seed, s.table, o);
      s.actions.push({ type: "draft", order: [...o] });
      showCast(s);
    } else if (s.phase === "decision") {
      requireThat(["keep", "redraw"].includes(action.type), "Choose keep or redraw.");
      const redraw = action.type === "redraw";
      requireThat(!redraw || s.reserve > 0, "The redraw reserve is empty.");
      const r = s.current;
      r.final = redraw ? cast(s, r.you, "redraw") : r.original;
      r.redraw = redraw;
      r.tie = r.final === r.enemy;
      r.win = r.tie ? randomIndex(s.seed, [s.table, s.duel, "coin"].join("/"), 2) === 1 : r.final > r.enemy;
      s.reserve -= Number(redraw);
      s.results.push(r); s.phase = "result";
      s.actions.push({ type: action.type });
    } else if (s.phase === "result") {
      requireThat(action.type === "next", "Advance to the next duel.");
      s.actions.push({ type: "next" });
      s.current = null;
      if (s.duel < 2) { s.duel++; showCast(s); }
      else if (s.table < 2) { s.table++; s.duel = 0; s.order = []; s.rivalOrder = []; s.phase = "draft"; }
      else s.phase = "finish";
    } else throw new Error("The tour is finished.");
    return s;
  }
  function tableWins(results) {
    return [0, 1, 2].filter(t => results.filter(r => r.table === t && r.win).length >= 2).length;
  }
  function pack(state) { return { format: "ninefold/1", seed: state.seed, actions: state.actions }; }
  function unpack(data, complete = false) {
    requireThat(data && data.format === "ninefold/1" && Array.isArray(data.actions) && data.actions.length <= 21, "Invalid Ninefold scorecard.");
    const frames = [initial(data.seed)];
    for (const action of data.actions) frames.push(act(frames.at(-1), action));
    requireThat(!complete || frames.at(-1).phase === "finish", "A replay requires a finished tour.");
    return frames;
  }
  return { dice, rivals, initial, act, pack, unpack, chance, redrawChance, opener, lineup, tacticalLineup, tableWins };
})();
if (typeof module !== "undefined") module.exports = DiceClub;

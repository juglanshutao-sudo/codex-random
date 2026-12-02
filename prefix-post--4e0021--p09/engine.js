/* Prefix Post. A portable, deterministic rules engine. */
(function (root) {
  "use strict";
  const VERSION = 1;
  const OFFICES = [
    {
      name: "The Island Circular",
      town: "Bracken Quay",
      rival: "Mara Bell",
      style: "Takes the largest immediate margin.",
      turns: 10,
      depth: 4,
      start: ["0", "10", "110", "111"],
      life: 4,
      horizon: 1,
    },
    {
      name: "The Alpine Exchange",
      town: "Kestrel Pass",
      rival: "Ivo Reed",
      style: "Prices your best reply before committing.",
      turns: 12,
      depth: 4,
      start: ["00", "01", "10", "11"],
      life: 4,
      horizon: 2,
    },
    {
      name: "The Night Register",
      town: "Meridian City",
      rival: "Sol Vale",
      style: "Looks ahead to the next return dispatch.",
      turns: 14,
      depth: 5,
      start: ["00", "010", "011", "10", "11"],
      life: 3,
      horizon: 3,
    },
  ];
  const NAMES = [
    [
      "Beacon oil",
      "Harbour chart",
      "Quay manifest",
      "Ferry pennants",
      "Keeper’s reply",
      "Fog register",
      "Gull census",
      "Reed samples",
    ],
    [
      "Pass report",
      "Summit glass",
      "Moraine survey",
      "Ice ledger",
      "Sled list",
      "Hut supplies",
      "Ridge sketch",
      "Goat tally",
    ],
    [
      "Night edition",
      "Theatre proofs",
      "Printer’s call",
      "Midnight clock",
      "Market line",
      "Last tram",
      "Opera roll",
      "Gate circular",
    ],
  ];
  function random(seed) {
    let h = 2166136261;
    for (const ch of seed) h = Math.imul(h ^ ch.charCodeAt(0), 16777619);
    return () => {
      h += 0x6d2b79f5;
      let t = Math.imul(h ^ (h >>> 15), h | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function start(seed, chapter = 0) {
    if (
      typeof seed !== "string" ||
      !seed.trim() ||
      seed.length > 64 ||
      !Number.isInteger(chapter) ||
      !OFFICES[chapter]
    )
      throw new Error("Invalid edition seed or office.");
    const office = OFFICES[chapter];
    const next = random(seed + ":" + chapter);
    const deck = Array.from({ length: office.turns + 2 }, (_, i) => {
      const arrival = Math.max(0, i - 2);
      const frequency = 1 + Math.floor(next() * 4);
      const district =
        i < 3 ? ["0", "1", "*"][i] : ["0", "1", "*"][Math.floor(next() * 3)];
      return {
        id: i + 1,
        name: NAMES[chapter][i % 8],
        arrival,
        close: arrival + office.life + Math.floor(next() * 2),
        district,
        frequency,
        fee: frequency * (office.depth + 1) + 2 + Math.floor(next() * 10),
      };
    });
    return {
      seed,
      chapter,
      tick: 0,
      scores: [0, 0],
      deck,
      leaves: office.start.map((code) => ({ code })),
      sent: [],
      log: [],
    };
  }
  const officeOf = (s) => OFFICES[s.chapter];
  const seat = (s) => s.tick % 2;
  const ended = (s) => s.tick >= officeOf(s).turns || s.leaves.length === 0;
  const usable = (s, l) =>
    l.owner === undefined || l.until < s.tick || l.owner === seat(s);
  const openOrders = (s) =>
    s.deck.filter(
      (o) =>
        o.arrival <= s.tick &&
        o.close > s.tick &&
        !s.sent.some((m) => m.order === o.id),
    );
  const key = (a) =>
    a.mode === "pass" ? "pass" : `${a.id}/${a.code}/${a.mode}`;
  function legal(s) {
    if (ended(s)) return [];
    const out = [];
    for (const order of openOrders(s)) {
      for (const leaf of s.leaves) {
        if (
          !usable(s, leaf) ||
          (order.district !== "*" && leaf.code[0] !== order.district)
        )
          continue;
        out.push({ id: order.id, code: leaf.code, mode: "direct" });
        if (leaf.code.length < officeOf(s).depth)
          out.push({ id: order.id, code: leaf.code, mode: "branch" });
      }
    }
    return [...out, { mode: "pass" }];
  }
  function receipt(s, a) {
    if (a.mode === "pass") return { profit: 0, bits: 0, code: null };
    const order = s.deck[a.id - 1];
    const code = a.code + (a.mode === "branch" ? "0" : "");
    const bits = code.length * order.frequency;
    return { code, bits, profit: order.fee - bits };
  }
  // All consumers outside the rival search enter through the validating wrapper.
  function applyLegal(s, a) {
    const actor = seat(s),
      r = receipt(s, a);
    const scores = s.scores.slice();
    scores[actor] += r.profit;
    const leaves = s.leaves.filter((l) => l.code !== a.code);
    let sent = s.sent;
    if (a.mode !== "pass") {
      sent = [...sent, { code: r.code, order: a.id, actor }];
      if (a.mode === "branch")
        leaves.push({ code: a.code + "1", owner: actor, until: s.tick + 2 });
      leaves.sort((x, y) => x.code.localeCompare(y.code));
    }
    return {
      ...s,
      tick: s.tick + 1,
      scores,
      leaves,
      sent,
      log: [...s.log, { actor, action: a, ...r }],
    };
  }
  function apply(s, a) {
    if (!a || typeof a !== "object") throw new Error("Missing dispatch.");
    const accepted = legal(s).find((m) => key(m) === key(a));
    if (!accepted)
      throw new Error("This dispatch is unavailable in this position.");
    return applyLegal(s, accepted);
  }
  function replies(s) {
    return legal(s)
      .map((a) => ({ a, g: receipt(s, a).profit }))
      .sort((x, y) => y.g - x.g || key(x.a).localeCompare(key(y.a)));
  }
  function differential(s, p) {
    return s.scores[p] - s.scores[1 - p];
  }
  function look(s, depth, p, alpha, beta) {
    if (ended(s) || !depth) return differential(s, p);
    const maximizing = seat(s) === p;
    let best = maximizing ? -Infinity : Infinity;
    for (const { a } of replies(s)) {
      const v = look(applyLegal(s, a), depth - 1, p, alpha, beta);
      best = maximizing ? Math.max(best, v) : Math.min(best, v);
      if (maximizing) alpha = Math.max(alpha, best);
      else beta = Math.min(beta, best);
      if (beta <= alpha) break;
    }
    return best;
  }
  function choose(s, horizon = officeOf(s).horizon) {
    if (ended(s)) throw new Error("Office closed.");
    let best = null,
      score = -Infinity;
    for (const { a } of replies(s)) {
      const v = look(applyLegal(s, a), horizon - 1, seat(s), score, Infinity);
      if (v > score) {
        best = a;
        score = v;
      }
    }
    return best;
  }
  // Project the two service choices with the office's actual rival policy, then
  // the issuing clerk's most profitable immediate return. Stop at office close.
  function compareServices(state, orderId, code) {
    const options = legal(state).filter(
      (move) => move.id === orderId && move.code === code,
    );
    if (!options.length) return [];
    const issuer = seat(state);
    return options.map((move) => {
      let projected = apply(state, move);
      if (!ended(projected)) projected = apply(projected, choose(projected));
      if (!ended(projected)) projected = apply(projected, choose(projected, 1));
      return {
        mode: move.mode,
        shifts: projected.log.slice(state.tick),
        leadChange:
          differential(projected, issuer) - differential(state, issuer),
      };
    });
  }
  function restore(record) {
    if (
      !record ||
      record.format !== "prefix-post" ||
      record.version !== VERSION ||
      !Array.isArray(record.legs) ||
      record.legs.length < 1 ||
      record.legs.length > OFFICES.length
    )
      throw new Error("Expected a Prefix Post edition, version 1.");
    const stages = [];
    for (let ch = 0; ch < record.legs.length; ch++) {
      const leg = record.legs[ch];
      let s = start(record.seed, ch);
      if (!Array.isArray(leg) || leg.length > OFFICES[ch].turns)
        throw new Error("Invalid shift count.");
      for (const a of leg) s = apply(s, a);
      if (ch + 1 < record.legs.length && !ended(s))
        throw new Error("An earlier office is still open.");
      stages.push(s);
    }
    return stages;
  }
  const pack = (stages) => ({
    format: "prefix-post",
    version: VERSION,
    seed: stages[0].seed,
    legs: stages.map((s) => s.log.map((r) => r.action)),
  });
  const api = {
    OFFICES,
    start,
    seat,
    ended,
    usable,
    openOrders,
    legal,
    key,
    receipt,
    apply,
    choose,
    compareServices,
    restore,
    pack,
  };
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Post = api;
})(globalThis);

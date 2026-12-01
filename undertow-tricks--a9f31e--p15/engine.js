/* A 24-card deal, split in two tides. Card id = suit * 8 + rank - 1. */
(function (root) {
  "use strict";
  const suits = ["鳐", "螺", "锚"];
  const deck = Array.from({length: 24}, (_, i) => i);
  const suit = c => Math.floor(c / 8);
  const rank = c => c % 8 + 1;
  const name = c => suits[suit(c)] + " " + rank(c);
  function legacyHash(s) {
    let h = 2166136261;
    for (const c of s) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
    return h >>> 0;
  }
  function hash(s) {
    let h = 2166136261;
    for (let i=0; i<s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
    return h >>> 0;
  }
  function random(seed) {
    let a = seed >>> 0;
    return () => {
      a = (a + 0x6D2B79F5) >>> 0;
      let t = Math.imul(a ^ a >>> 15, a | 1);
      t ^= t + Math.imul(t ^ t >>> 7, t | 61);
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }
  function shuffled(values, rng) {
    const out = values.slice();
    for (let i = out.length - 1; i > 0; i--) {
      const j = Math.floor(rng() * (i + 1));
      [out[i], out[j]] = [out[j], out[i]];
    }
    return out;
  }
  function validateSeed(seed) {
    if (typeof seed !== "string" || !seed.trim() || seed.length > 48) throw Error("牌种子须为 1–48 个字符");
    return seed;
  }
  function deal(s) {
    const offset = s.tide * 12;
    s.hands = [0, 1].map(p => s.deck.slice(offset + p * 6, offset + p * 6 + 6).sort((a,b) => a-b));
    s.turn = 1 - s.tide;
    s.lead = [];
    s.phase = "play";
  }
  function create(seed, format="undertow-2") {
    if (format !== "undertow-1" && format !== "undertow-2") throw Error("不支持的牌局版本");
    const seedHash = format === "undertow-1" ? legacyHash : hash;
    const rng = random(seedHash(validateSeed(seed)));
    const s = {seed,format, deck: shuffled(deck, rng), contracts: [], tide: 0, history: [], actions: []};
    for (let i=0; i<2; i++) s.contracts.push(shuffled([0,1,2], rng).slice(0,2));
    deal(s);
    return s;
  }
  function legal(hand, lead) {
    const matches = lead === undefined ? [] : hand.filter(c => suit(c) === suit(lead));
    return matches.length ? matches : hand.slice();
  }
  function winner(leader, a, b) {
    return suit(a) === suit(b) && rank(b) > rank(a) ? 1-leader : leader;
  }
  function detail(s, tide, p) {
    const won = s.history.filter(t => t.tide === tide && t.winner === p);
    const hits = won.reduce((n,t) => n + t.cards.filter(c => suit(c) === s.contracts[tide][p]).length, 0);
    return {won: won.length, hits, points: won.length - 2 * hits};
  }
  function act(s, a) {
    if (a === "next") {
      if (s.phase === "trick") { s.phase = "play"; s.lead = []; }
      else if (s.phase === "reveal") { s.tide++; deal(s); }
      else throw Error("不能在这里继续");
    } else {
      if (s.phase !== "play" || !Number.isInteger(a) || !legal(s.hands[s.turn], s.lead[0]).includes(a)) throw Error("非法出牌");
      const p = s.turn;
      s.hands[p].splice(s.hands[p].indexOf(a),1);
      s.lead.push(a);
      s.turn = 1-p;
      if (s.lead.length === 2) {
        s.turn = winner(1-p, ...s.lead);
        s.history.push({tide:s.tide, leader:1-p, cards:s.lead.slice(), winner:s.turn});
        s.phase = s.hands[0].length ? "trick" : s.tide === 0 ? "reveal" : "end";
      }
    }
    s.actions.push(a);
    return s;
  }
  function observe(s,p) {
    return {player:p, hand:s.hands[p].slice(), count:s.hands[1-p].length,
      contract:s.contracts[s.tide][p], tide:s.tide, lead:s.lead.slice(),
      history:s.history.map(t=>({...t,cards:t.cards.slice()}))};
  }
  function record(s) { return {format:s.format,seed:s.seed,actions:s.actions.slice()}; }
  function replay(log, limit) {
    if (!log || !["undertow-1","undertow-2"].includes(log.format) || !Array.isArray(log.actions) || log.actions.length > 35)
      throw Error("不支持的战报格式");
    const s = create(log.seed,log.format);
    const length = limit === undefined ? log.actions.length : limit;
    if (!Number.isInteger(length) || length<0 || length>log.actions.length) throw Error("重放位置越界");
    for (const a of log.actions.slice(0,length)) act(s,a);
    return s;
  }
  const rules = {suits,deck,suit,rank,name,hash,random,shuffled,create,legal,winner,detail,act,observe,record,replay};
  if (typeof module === "object" && module.exports) module.exports=rules;
  else root.Undertow=rules;
})(globalThis);

/* Salt Cairn rules v1. The saved seed determines the complete eight-tide schedule. */
(function (root, build) {
  const rules = build();
  if (typeof module === "object" && module.exports) module.exports = rules;
  else root.Salt = rules;
})(globalThis, function () {
  "use strict";
  const names = ["雪盐", "胭盐", "青盐"];
  const life = [2, 3, 4];
  const ships = ["鸥尾号", "夕照号", "听涛号", "归港号"];
  const CAP = 12;
  const integer = (n, high) => Number.isInteger(n) && n >= 0 && n < high;
  function newRandom(seed) {
    let h = 2166136261;
    for (const c of seed) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
    return function (size) {
      h = (h + 0x6D2B79F5) | 0;
      let t = Math.imul(h ^ h >>> 15, 1 | h);
      t ^= t + Math.imul(t ^ t >>> 7, 61 | t);
      return Math.floor(((t ^ t >>> 14) >>> 0) / 4294967296 * size);
    };
  }
  function schedule(seed) {
    if (typeof seed !== "string" || !seed.trim() || seed.length > 48) throw Error("班次种子须为 1–48 个字符");
    const draw = newRandom(seed);
    const rolls = Array.from({length:8}, () => Array.from({length:3}, () => 1 + draw(6)));
    const manifests = ships.map((name, i) => {
      const [first, next] = rolls.slice(i * 2, i * 2 + 2);
      const a = draw(3), b = (a + 1 + draw(2)) % 3, c = 3-a-b;
      const single = [0,0,0], blend = [0,0,0];
      single[draw(3) === 0 ? a : c] = first[draw(2)];
      blend[a] = first[1] + next[0];
      blend[b] = next[1];
      return {name, orders:[{recipe:single, reward:5 + totalRecipe(single)}, {recipe:blend, reward:12 + blend[a] + blend[b]}]};
    });
    for (const roll of rolls) {
      for (let i = 2; i > 0; i--) { const j = draw(i + 1); [roll[i], roll[j]] = [roll[j], roll[i]]; }
    }
    return {rolls, manifests};
  }
  const totalRecipe = recipe => recipe.reduce((sum,n)=>sum+n,0);
  const total = lots => lots.reduce((sum, lot) => sum + lot.n, 0);
  const boat = (state) => Math.floor((state.turn - 1) / 2);
  function initial(seed) {
    schedule(seed);
    return {seed, turn:1, used:[], jobs:0, pools:[[],[],[]], delivered:Array(8).fill(false), score:0, expired:0, drained:0, done:false};
  }
  function canShip(s, sch, id) {
    if (s.done || !integer(id, 2) || s.delivered[boat(s)*2+id]) return false;
    return sch.manifests[boat(s)].orders[id].recipe.every((n, p) => !n || n === total(s.pools[p]));
  }
  function apply(state, sch, a) {
    if (!Array.isArray(a) || state.done) throw Error("班次已结束或指令有误");
    const s = structuredClone(state), [act, x, y] = a;
    const exact = (len) => a.length === len;
    if (act === "place" && exact(3) && integer(x,3) && integer(y,3) && s.jobs < 2 && !s.used.includes(x)) {
      const n = sch.rolls[s.turn-1][x];
      if (total(s.pools[y]) + n > CAP) throw Error("盐池容量为 12，无法接纳这颗骰子");
      s.pools[y].push({n, until:s.turn + life[y] - 1});
      s.used.push(x); s.jobs++;
    } else if (act === "drain" && exact(2) && integer(x,3) && s.pools[x].length && s.jobs < 2) {
      s.drained += total(s.pools[x]); s.pools[x] = []; s.jobs++;
    } else if (act === "ship" && exact(2) && canShip(s, sch, x)) {
      const i = boat(s), order = sch.manifests[i].orders[x];
      order.recipe.forEach((n, p) => { if (n) s.pools[p] = []; });
      s.delivered[i*2+x] = true; s.score += order.reward + (s.turn % 2 ? 2 : 0);
    } else if (act === "tide" && exact(1)) {
      s.pools = s.pools.map(lots => lots.filter(l => {
        if (l.until > s.turn) return true;
        s.expired += l.n; return false;
      }));
      if (s.turn === 8) s.done = true;
      else { s.turn++; s.jobs = 0; s.used = []; }
    } else throw Error("该动作在当前状态不可执行");
    return s;
  }
  function preview(s, sch, die, pool) {
    if (s.done || s.jobs >= 2 || !integer(die,3) || !integer(pool,3) || s.used.includes(die)) return null;
    const volume = total(s.pools[pool]) + sch.rolls[s.turn-1][die];
    if (volume > CAP) return {volume, full:true, gains:[], losses:[]};
    const next = apply(s,sch,["place",die,pool]);
    const gains=[], losses=[];
    for (const id of [0,1]) {
      const before=canShip(s,sch,id), after=canShip(next,sch,id);
      if (after && !before) gains.push(id);
      if (before && !after) losses.push(id);
    }
    return {volume,full:false,gains,losses};
  }
  function replay(record) {
    if (!record || record.format !== "salt-cairn/1" || !Array.isArray(record.actions) || record.actions.length > 32) throw Error("无法识别班次记录");
    const sch = schedule(record.seed);
    let state = initial(record.seed);
    for (const a of record.actions) state = apply(state, sch, a);
    return state;
  }
  return {names,life,ships,CAP,total,boat,schedule,initial,canShip,apply,preview,replay};
});

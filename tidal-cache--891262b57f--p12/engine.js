/* Four-neighbour chart geometry, observations and verified session replay. */
const Ebb = (() => {
  const tides = ["低潮", "半潮", "高潮"];
  const ports = ["苇栈桥", "旧灯塔", "石船坞"];
  const letters = "ABCDEF";
  const label = i => letters[i % 6] + (Math.floor(i / 6) + 1);
  function validSeed(value) {
    return Number.isInteger(value) && value >= 0 && value <= 999999;
  }
  function makeCase(boards, level, seed) {
    if (!Number.isInteger(level) || !boards[level] || !validSeed(seed)) throw Error("海图或种子无效");
    const source = boards[level];
    const turn = seed % 4, flip = Math.floor(seed / 4) % 2;
    function transform(i) {
      let x = i % 6, y = Math.floor(i / 6);
      if (flip) x = 5 - x;
      for (let j = 0; j < turn; j++) [x, y] = [5-y, x];
      return 6*y + x;
    }
    const heights = Array(36);
    source.heights.forEach((h,i) => { heights[transform(i)] = h; });
    const docks = source.docks.map(transform);
    const candidates = source.candidates.map(transform).sort((a,b) => a-b);
    let n = Math.imul(seed + 1, 2654435761) ^ Math.imul(level + 1, 2246822519);
    n = Math.imul(n ^ (n >>> 16), 1597334677);
    const target = candidates[((n ^ (n >>> 16)) >>> 0) % candidates.length];
    const chart = {level, seed, name:source.name, heights, docks, candidates, target, budget:source.budget};
    chart.rows = Array.from({length:9}, (_,q) => distances(chart,q).distance.map(bin));
    return chart;
  }
  function neighbors(i) {
    const out = [];
    if (i>=6) out.push(i-6);
    if (i<30) out.push(i+6);
    if (i%6) out.push(i-1);
    if (i%6<5) out.push(i+1);
    return out;
  }
  function distances(chart, q) {
    const start = chart.docks[Math.floor(q/3)];
    const depth = q%3, distance = Array(36).fill(-1), previous = Array(36).fill(-1), queue = [start];
    distance[start] = 0;
    for (let head=0; head<queue.length; head++) {
      const i=queue[head];
      for (const j of neighbors(i)) {
        if (distance[j] !== -1 || chart.heights[j] < depth) continue;
        distance[j] = distance[i]+1;
        previous[j] = i;
        queue.push(j);
      }
    }
    return {distance,previous};
  }
  function route(chart, q, endpoint) {
    const {distance,previous} = distances(chart,q);
    if (distance[endpoint]<0) return [];
    const path=[];
    for (let p=endpoint; p!==-1; p=previous[p]) path.push(p);
    return path.reverse();
  }
  function bin(steps) { return steps<0 ? -1 : Math.ceil(steps/2); }
  function report(value) { return value<0 ? "不通" : value===0 ? "原地" : (2*value-1)+"–"+(2*value)+" 步"; }
  function fresh(chart) {
    return {v:1, level:chart.level, seed:chart.seed, queries:[], marks:[], selected:null, dock:0, tide:0, dug:null, aid:false};
  }
  function remain(chart, queries) {
    return chart.candidates.filter(i => queries.every(q => chart.rows[q][i] === chart.rows[q][chart.target]));
  }
  function ask(chart,state,q) {
    if (state.dug!==null || state.queries.length>=chart.budget || !Number.isInteger(q) || q<0 || q>8 || state.queries.includes(q)) return false;
    state.queries.push(q);
    return true;
  }
  function dig(chart,state,site) {
    if (state.dug!==null || !chart.candidates.includes(site)) return false;
    state.dug=site;
    return true;
  }
  function outcome(chart,state) {
    if (state.dug === null) return null;
    if (state.dug !== chart.target) return "错址";
    return remain(chart,state.queries).length===1 ? "定位成功" : "命中但证据不足";
  }
  function restore(boards,raw) {
    if (!raw || raw.v!==1) throw Error("存档格式无效");
    const chart=makeCase(boards,raw.level,raw.seed), state=fresh(chart);
    if (!Array.isArray(raw.queries) || !raw.queries.every(q=>ask(chart,state,q))) throw Error("无效勘察记录");
    if (!Array.isArray(raw.marks) || new Set(raw.marks).size!==raw.marks.length ||
        !raw.marks.every(i=>chart.candidates.includes(i))) throw Error("无效划记");
    if (![0,1,2].includes(raw.tide) || ![0,1,2].includes(raw.dock) || typeof raw.aid!=="boolean" ||
        !(raw.selected===null || Number.isInteger(raw.selected) && raw.selected>=0 && raw.selected<36)) throw Error("无效工具状态");
    Object.assign(state,{marks:[...raw.marks],selected:raw.selected,dock:raw.dock,tide:raw.tide,aid:raw.aid});
    if (raw.dug!==null && !dig(chart,state,raw.dug)) throw Error("无效终局记录");
    return {chart,state};
  }
  return {tides,ports,label,validSeed,makeCase,distances,neighbors,route,report,bin,fresh,remain,ask,dig,outcome,restore};
})();
if (typeof module !== "undefined") module.exports = Ebb;

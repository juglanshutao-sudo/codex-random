/* Lantern Descent. Pure seeded rules, shared by the browser and the test runner. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.Lantern = factory();
})(globalThis, function () {
  'use strict';
  const SPECIMENS = ['方解石', '黄铁矿', '孔雀石', '萤石', '石英', '蓝铜矿', '辰砂'];
  const GOAL = 3;
  const OIL = 15;
  const names = ['钟乳廊','裂隙厅','伏流湾','风蚀室','叠石坪','滴水井','断层间','钟石壁','沉积室','回声龛','灰岩台','方解石门','暗河岸','砾岩室','斜石坡','潮痕厅','蜂巢室','雨纹井'];
  function random(seed) {
    let n = 2166136261;
    for (const c of seed) n = Math.imul(n ^ c.charCodeAt(0), 16777619);
    return () => {
      let x = n += 0x6D2B79F5;
      x = Math.imul(x ^ x >>> 15, x | 1);
      x ^= x + Math.imul(x ^ x >>> 7, x | 61);
      return ((x ^ x >>> 14) >>> 0) / 4294967296;
    };
  }
  function shuffle(values, rng) {
    const list = values.slice();
    for (let i = list.length - 1; i > 0; i--) {
      const j = Math.floor(rng() * (i + 1));
      [list[i], list[j]] = [list[j], list[i]];
    }
    return list;
  }
  const normalize = s => String(s ?? '').trim().slice(0, 24).toUpperCase() || 'LIMESTONE';
  function cave(seed) { return buildCave(normalize(seed)); }
  function buildCave(seed) {
    const rng = random(seed);
    const nodes = [], edges = [], rows = [];
    const labels = shuffle(names, rng);
    [1,3,4,4,4].forEach((size, depth) => {
      const row = [];
      for (let col = 0; col < size; col++) {
        const id = nodes.length;
        const x = depth === 0 ? 355 : 80 + (col + (4-size)/2) * 180 + Math.floor(rng()*45);
        const y = 87 + depth * 68 + (depth ? Math.floor(rng()*18) : 0);
        row.push(id);
        nodes.push({id, col, x, y, depth, name:id ? labels[id-1] : '地表井口', item:null, cache:false});
      }
      rows.push(row);
    });
    function link(a,b) {
      if (edges.some(e => (e.a===a && e.b===b)||(e.a===b && e.b===a))) return;
      edges.push({a,b,cost:rng()<.40 ? 2 : 1});
    }
    // Connect every chamber upward. Nearby parent choices keep the section legible.
    for (let d=1; d<rows.length; d++) {
      for (const id of rows[d]) {
        const upper = rows[d-1].slice().sort((a,b)=>Math.abs(nodes[id].x-nodes[a].x)-Math.abs(nodes[id].x-nodes[b].x));
        link(id, upper[upper.length>1 && Math.abs(nodes[id].x-nodes[upper[1]].x)<195 && rng()<.28 ? 1 : 0]);
      }
      for (let i=1; i<rows[d].length; i++) if (rng()<.40) link(rows[d][i-1],rows[d][i]);
    }
    const first = shuffle(rows[1],rng)[0];
    const others = shuffle(nodes.slice(1).filter(n=>n.id!==first).map(n=>n.id),rng);
    const deposits = [first,...others.slice(0,6)];
    shuffle(SPECIMENS,rng).forEach((item,i)=>nodes[deposits[i]].item=item);
    others.slice(6,8).forEach(id=>nodes[id].cache=true);
    return {seed,nodes,edges};
  }
  const exits = (c,id) => c.edges.filter(e=>e.a===id||e.b===id).map(e=>({id:e.a===id?e.b:e.a,cost:e.cost})).sort((a,b)=>c.nodes[a.id].x-c.nodes[b.id].x || a.id-b.id);
  function start(c) {
    return {at:0,oil:OIL,seen:[0],scouted:[],bag:[],status:'active',method:null,history:[],message:'带回三种标本。先选一条通往地下的路线。'};
  }
  function known(c,s) {
    return [...new Set(s.seen.flatMap(id=>[id,...exits(c,id).map(e=>e.id)]))];
  }
  function returnRoute(c,s) {
    const queue = [[s.at,[]]], found = new Set([s.at]);
    for (let i=0;i<queue.length;i++) {
      const [here,path] = queue[i];
      if (!here) return path;
      for (const edge of exits(c,here)) if (s.seen.includes(edge.id) && !found.has(edge.id)) {
        found.add(edge.id); queue.push([edge.id,[...path,edge.id]]);
      }
    }
    return [];
  }
  function moveCost(s,edge) { return s.seen.includes(edge.id) ? 1 : edge.cost; }
  function act(c,s,action) {
    if (s.status !== 'active') return s;
    const n = {...s,seen:[...s.seen],scouted:[...s.scouted],bag:[...s.bag],history:[...s.history,action]};
    const routes = exits(c,s.at);
    if (Number.isInteger(action)) {
      const e = routes.find(edge=>edge.id===action);
      if (!e || n.oil<moveCost(s,e)) return s;
      const fee = moveCost(s,e), dest = c.nodes[e.id], fresh=!n.seen.includes(e.id);
      n.at=e.id; n.oil-=fee;
      n.message = '抵达'+dest.name+'，消耗 '+fee+' 格灯油。';
      if (fresh) {
        n.seen.push(n.at);
        if (dest.item) { n.bag.push(dest.item); n.message+='取得'+dest.item+'。'; }
        else if (dest.cache) { n.oil+=4; n.message+='旧油罐尚存 4 格灯油，已补充。'; }
        else n.message+='这里没有矿样。';
      }
    } else if (action==='scout') {
      const targets = routes.map(e=>e.id).filter(id=>!s.seen.includes(id)&&!s.scouted.includes(id));
      if (!targets.length || !n.oil) return s;
      n.oil--; n.scouted.push(...targets); n.message='花费 1 格灯油照亮相邻洞室，已在路线上标出内容。';
    } else if (action==='surface' || action==='winch') {
      if (action==='surface' ? s.at!==0 || !s.history.some(Number.isInteger) : s.at===0) return s;
      if (action==='winch') n.bag.pop();
      n.method=action;
      n.status=n.bag.length>=GOAL?'win':'short';
      n.message=action==='winch'?'绞车拉回了勘探员。最后装入的矿样留在井下。':'勘探员走回井口，标本全部封存。';
      return n;
    } else return s;
    if (n.oil===0 && n.at!==0) {
      n.status='lost'; n.method='dark'; n.message='灯芯熄灭，整箱矿样遗留在洞中。';
    }
    return n;
  }
  function save(c,s) { return JSON.stringify({version:1,seed:c.seed,actions:s.history}); }
  function decode(raw, keepFrames) {
    try {
      if (typeof raw!=='string' || raw.length>16384) return null;
      const data=JSON.parse(raw);
      if (!data || data.version!==1 || typeof data.seed!=='string' || !Array.isArray(data.actions) || data.actions.length>128) return null;
      // V1 truncated input before uppercasing it. A 24-character name can
      // therefore produce a longer canonical seed (e.g. German sharp S).
      if (!data.seed || data.seed.length>72 || data.seed!==data.seed.trim().toUpperCase()) return null;
      const c=buildCave(data.seed); let s=start(c);
      const frames=keepFrames ? [s] : null;
      for (const action of data.actions) {
        const next=act(c,s,action);
        if (next===s) return null;
        s=next;
        if (frames) frames.push(s);
      }
      return frames ? {c,s,frames} : {c,s};
    } catch { return null; }
  }
  const restore = raw => decode(raw,false);
  function readLog(raw) {
    const log=decode(raw,true);
    return log && log.s.status!=='active' ? log : null;
  }
  return {SPECIMENS,GOAL,OIL,random,normalize,cave,exits,start,known,returnRoute,moveCost,act,save,restore,readLog};
});

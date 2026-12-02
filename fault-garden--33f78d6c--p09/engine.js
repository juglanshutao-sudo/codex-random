/* The puzzle's finite, deterministic transition system. Used in the UI and solver. */
const FaultGarden = (() => {
  const vectors = [[1, 0], [0, 1], [-1, 1], [-1, 0], [0, -1], [1, -1]];
  const names = ['东', '东南', '西南', '西', '西北', '东北'];
  const ids = p => p.join(',');
  const plots = [
    {
      title: '初醒之谷', radius: 2, shots: 1, wells: [[-2,0]],
      buds: [[0,1],[1,-1]], reserves: [[0,-2],[-2,2]],
      forks: [[0,0]], rocks: [[2,-2]], hint: '让裂隙穿过分流石，一次唤醒两簇晶芽。'
    },
    {
      title: '弯月河床', radius: 2, shots: 2, wells: [[-2,0]],
      buds: [[-1,0],[0,1],[0,-2]], reserves: [[-2,2],[1,-2]],
      turns: [[0,0,1]], rocks: [[1,1]], hint: '箭纹石将裂隙转向箭头。找出通往三簇晶芽的两条路。'
    },
    {
      title: '锁岩盆地', radius: 3, shots: 2, wells: [[-3,0],[0,2]],
      buds: [[0,1],[2,0]], reserves: [[0,-2],[-2,2]],
      gates: [[0,0]], rocks: [[1,-2],[-1,-1],[2,1]], hint: '页岩会吸收第一次冲击。先想一想，哪股裂隙该在这里停下。'
    },
    {
      title: '双脊回廊', radius: 3, shots: 3, wells: [[-3,0],[1,2]],
      buds: [[-1,2],[1,-2],[3,0]], reserves: [[1,-3],[-3,2]],
      forks: [[-1,0]], gates: [[-1,1]], rocks: [[2,-1],[0,2]], hint: '同一口震井可多次使用。让一条支脉穿过已经松动的页岩。'
    },
    {
      title: '三泉合流', radius: 3, shots: 4, wells: [[-3,0],[0,3],[2,-3]],
      buds: [[0,2],[1,1],[-1,-1],[2,0]], reserves: [[0,-2],[-3,2],[3,-3]],
      gates: [[0,0]], forks: [[0,-1]], turns: [[1,0,1]], rocks: [[-2,2],[3,-2]],
      hint: '三口震井共享四次释放。先保护林地，再用同一块页岩连接几条支脉。'
    }
  ];
  function compile(plot) {
    const map = new Map();
    for (let r = -plot.radius; r <= plot.radius; r++) {
      for (let q = Math.max(-plot.radius, -r-plot.radius); q <= Math.min(plot.radius, -r+plot.radius); q++) {
        map.set(ids([q,r]), {q, r, kind: 'plain'});
      }
    }
    for (const [group, kind] of Object.entries({wells:'well', buds:'bud', reserves:'reserve', forks:'fork', rocks:'rock', turns:'turn', gates:'gate'})) {
      (plot[group] || []).forEach(([q,r,dir], i) => {
        const cell = map.get(ids([q,r]));
        if (!cell || cell.kind !== 'plain') throw new Error('地块重叠或越界 ' + ids([q,r]));
        Object.assign(cell, {kind, i, dir});
      });
    }
    return {...plot, map};
  }
  const levels = plots.map(compile);
  const initial = () => ({awake:0, open:0, used:0, damage:false});
  const count = n => n.toString(2).replace(/0/g, '').length;
  const status = (level, s) => s.damage ? 'damage' : count(s.awake) === level.buds.length ? 'won' : s.used >= level.shots ? 'spent' : 'playing';
  function cast(level, previous, well, direction) {
    if (status(level, previous) !== 'playing' || !Number.isInteger(well) || !level.wells[well] || !Number.isInteger(direction) || !vectors[direction]) throw new Error('非法释放');
    const state = {...previous, used:previous.used+1};
    const endpoints = new Set(), trace = [], seen = new Set(), sealed = new Set();
    let wave = [[...level.wells[well],direction]], depth = 0;
    while (wave.length) {
      const next = [];
      for (const [q,r,d] of wave) {
        const [dq,dr] = vectors[d], key = ids([q+dq,r+dr]), cell = level.map.get(key);
        const edge = ids([q,r,d]);
        if (!cell || seen.has(edge)) {
          if (depth) endpoints.add(ids([q,r]));
          continue;
        }
        seen.add(edge);
        trace.push({from:ids([q,r]), to:key, depth});
        if (cell.kind === 'reserve') { state.damage = true; endpoints.add(key); continue; }
        if (cell.kind === 'rock') { endpoints.add(key); continue; }
        if (cell.kind === 'gate' && !(previous.open & (1<<cell.i))) { sealed.add(cell.i); endpoints.add(key); continue; }
        if (cell.kind === 'bud') state.awake |= (1<<cell.i);
        const out = cell.kind === 'fork' ? [(d+5)%6,(d+1)%6] : [cell.kind === 'turn' ? cell.dir : d];
        out.forEach(outDir => next.push([cell.q,cell.r,outDir]));
      }
      wave = next;
      depth++;
    }
    // A closed shale absorbs all branches of this release, then opens for the next.
    for (const i of sealed) state.open |= 1<<i;
    return {state, trace, endpoints:[...endpoints]};
  }
  function play(level, actions) {
    return actions.reduce((s,[w,d]) => cast(level,s,w,d).state, initial());
  }
  function solve(level, start = initial()) {
    const queue = [[start, []]], seen = new Set();
    for (let i=0; i<queue.length; i++) {
      const [s, path] = queue[i], result = status(level,s);
      if (result === 'won') return path;
      const key = ids([s.awake,s.open]);
      if (result !== 'playing' || seen.has(key)) continue;
      seen.add(key);
      for (let w=0; w<level.wells.length; w++) for (let d=0;d<6;d++) {
        queue.push([cast(level,s,w,d).state,[...path,[w,d]]]);
      }
    }
    return null;
  }
  function advise(level, history) {
    // Inspect the newest prefix first so a recovery discards the fewest committed moves.
    for (let keep=history.length; keep>=0; keep--) {
      const prefix=play(level,history.slice(0,keep)), route=solve(level,prefix);
      if (route===null) continue;
      if (keep<history.length) return {kind:'rewind', count:history.length-keep};
      if (!route.length) return {kind:'complete'};
      const [well,direction]=route[0], after=cast(level,prefix,well,direction).state;
      return {kind:'move',well,direction,buds:count(after.awake)-count(prefix.awake),gates:count(after.open)-count(prefix.open)};
    }
    return {kind:'unreachable'};
  }
  return {levels, vectors, names, cast, compile, initial, status, solve, play, count, advise};
})();
if (typeof module !== 'undefined') module.exports = FaultGarden;

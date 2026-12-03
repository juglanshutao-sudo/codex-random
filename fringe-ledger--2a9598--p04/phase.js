/* One turn is 256 integer ticks. This module runs unchanged in Node and Chromium. */
(function (root) {
  "use strict";
  const TURN = 256;
  const wrap = a => ((a + 128) % TURN + TURN) % TURN - 128;
  function generator(seed) {
    let state = seed >>> 0;
    return () => {
      state = (Math.imul(1664525, state) + 1013904223) >>> 0;
      return state / 4294967296;
    };
  }
  function scene({width = 80, height = 40, seed = 7, amplitude = 120, mask = 'none', step = 0} = {}) {
    const random = generator(seed);
    const truth = [], wrapped = [], visible = [], clean = [];
    for (let y = 0; y < height; y++) {
      for (let x = 0; x < width; x++) {
        const u = x / width, v = y / height;
        const radius = (u - .48) ** 2 / .11 + (v - .51) ** 2 / .18;
        const field = Math.round(4 * x + 2 * y + 680 * Math.exp(-radius) +
          49 * Math.sin(5 * u + 4 * v));
        const surface = field + (x >= Math.floor(width / 2) ? step : 0);
        const noisy = u >= .32 && u < .54 && v > .16 && v < .83;
        const sample = random();
        const measured = surface + (noisy ? Math.round(amplitude * (2 * sample - 1)) : 0);
        clean.push(surface); truth.push(measured); wrapped.push(wrap(measured));
        visible.push(mask === 'split' ? x !== Math.floor(width / 2) :
          mask === 'hole' ? (u - .46) ** 2 / .008 + (v - .50) ** 2 / .022 >= 1 : true);
      }
    }
    return {width, height, truth, clean, wrapped, visible};
  }
  function edgesOf(width, height, visible) {
    const horizontal = [], vertical = [];
    for (let i = 0; i < visible.length; i++) {
      if (!visible[i]) continue;
      if (i % width + 1 < width && visible[i+1]) horizontal.push([i,i+1]);
      if (i + width < width*height && visible[i+width]) vertical.push([i,i+width]);
    }
    return horizontal.concat(vertical);
  }
  function roughness(wrapped, visible, width, height) {
    const directions = [[1,0],[0,1],[1,1],[1,-1]];
    return wrapped.map((v,i) => {
      const x = i % width, y = Math.floor(i / width);
      let sum = 0, n = 0;
      for (const [dx,dy] of directions) {
        if (x - dx < 0 || x + dx >= width || y - Math.abs(dy) < 0 || y + Math.abs(dy) >= height) continue;
        const a = i - dx - dy*width, b = i + dx + dy*width;
        if (!visible[a] || !visible[b]) continue;
        sum += (wrap(v - wrapped[a]) - wrap(wrapped[b] - v)) ** 2;
        n++;
      }
      return n ? sum / n : 32768;
    });
  }
  // Canonical orientation (low index -> high) fixes the half-turn tie.
  function gradient(wrapped, a, b) {
    return a < b ? wrap(wrapped[b] - wrapped[a]) : -wrap(wrapped[a] - wrapped[b]);
  }
  function forest({wrapped, visible, width, height}, policy) {
    const edges = edgesOf(width,height,visible);
    if (policy === 'column') {
      // Select all vertical links first, then bridge columns with horizontal links.
      edges.sort(([a,b],[c,d]) => Number(b-a === 1)-Number(d-c === 1) || a-c || b-d);
    }
    if (policy === 'quality') {
      const cost = roughness(wrapped,visible,width,height);
      edges.sort(([a,b],[c,d]) => (cost[a]+cost[b])-(cost[c]+cost[d]) || a-c || b-d);
    }
    const n = visible.length;
    const leaders = Array.from({length:n}, (_,i)=>i);
    const size = Array(n).fill(1);
    function find(i) {
      while (leaders[i] !== i) {
        leaders[i] = leaders[leaders[i]]; i = leaders[i];
      }
      return i;
    }
    const neighbors = Array.from({length:n},()=>[]);
    for (const [a,b] of edges) {
      let ra = find(a), rb = find(b);
      if (ra === rb) continue;
      if (size[ra] < size[rb]) [ra,rb] = [rb,ra];
      leaders[rb] = ra; size[ra] += size[rb];
      neighbors[a].push(b); neighbors[b].push(a);
    }
    const estimate = Array(n).fill(null), parent = Array(n).fill(-1), anchor = Array(n).fill(-1);
    let components = 0;
    for (let i = 0; i < n; i++) {
      if (!visible[i] || anchor[i] >= 0) continue;
      components++;
      anchor[i] = i; estimate[i] = wrapped[i];
      const queue = [i];
      for (let j = 0; j < queue.length; j++) {
        const a = queue[j];
        for (const b of neighbors[a]) {
          if (anchor[b] >= 0) continue;
          anchor[b] = i; parent[b] = a;
          estimate[b] = estimate[a] + gradient(wrapped,a,b);
          queue.push(b);
        }
      }
    }
    return {estimate, parent, anchor, components};
  }
  function evaluate(data, tree) {
    const error = tree.estimate.map((v,i) => {
      if (v === null) return null;
      const a = tree.anchor[i];
      return (v-data.truth[i]-tree.estimate[a]+data.truth[a])/TURN;
    });
    const valid = error.filter(v=>v !== null);
    const wrong = valid.filter(v=>v !== 0).length;
    return {error,wrong,valid:valid.length,rate:valid.length ? wrong/valid.length : null};
  }
  function charges({width,height,visible,wrapped}) {
    const cells = [];
    for (let y=0; y<height-1; y++) for (let x=0; x<width-1; x++) {
      const a=y*width+x, b=a+1, d=a+width, c=d+1;
      if (![a,b,c,d].every(i=>visible[i])) continue;
      const value = (gradient(wrapped,a,b)+gradient(wrapped,b,c)+gradient(wrapped,c,d)+gradient(wrapped,d,a))/TURN;
      if (value) cells.push({x,y,value});
    }
    return cells;
  }
  function trace(data,tree,i) {
    const path=[];
    if (!data.visible[i]) return {path,first:null};
    for (let v=i; v>=0; v=tree.parent[v]) path.push(v);
    path.reverse();
    for (let j=1; j<path.length; j++) {
      const a=path[j-1],b=path[j],g=gradient(data.wrapped,a,b);
      if (data.truth[b]-data.truth[a] !== g) return {path,first:[a,b]};
    }
    return {path,first:null};
  }
  function witnesses(options) {
    const a=scene({...options,step:0}), b=scene({...options,step:TURN});
    let observed=0, observationsChanged=0, truthsChanged=0;
    for(let i=0;i<a.visible.length;i++) {
      if (!a.visible[i]) continue;
      observed++;
      observationsChanged += a.wrapped[i] !== b.wrapped[i];
      truthsChanged += a.truth[i] !== b.truth[i];
    }
    return {observed,observationsChanged,truthsChanged};
  }
  function run(options,baseline='scan') {
    const data=scene(options);
    const scan=forest(data,baseline), quality=forest(data,'quality');
    return {data,scan,quality,scanScore:evaluate(data,scan),qualityScore:evaluate(data,quality),charges:charges(data)};
  }
  const api = {TURN,wrap,gradient,scene,forest,evaluate,charges,trace,witnesses,run};
  if (typeof module !== 'undefined' && module.exports) module.exports=api;
  else root.Phase=api;
})(globalThis);

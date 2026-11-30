const Tessera = (() => {
  const PALETTE = [
    {code: 'A', name: '瓷白', hex: '#F2EBD5'},
    {code: 'B', name: '亚麻', hex: '#D9CA9D'},
    {code: 'C', name: '苔芽', hex: '#BACA98'},
    {code: 'D', name: '鼠尾草', hex: '#9DAC82'},
    {code: 'E', name: '蕨绿', hex: '#728767'},
    {code: 'F', name: '松针', hex: '#405A48'},
    {code: 'G', name: '赭石', hex: '#AC8A62'},
    {code: 'H', name: '陶红', hex: '#AC6958'},
    {code: 'I', name: '深栗', hex: '#51443D'},
    {code: 'J', name: '灰蓝', hex: '#778895'},
  ];
  const colorCount = PALETTE.length;
  const gap = colorCount;
  const stride = colorCount + 1;

  function gridSize(width, height, longEdge) {
    const scale = longEdge / Math.max(width, height);
    return {
      cols: Math.max(1, Math.round(width * scale)),
      rows: Math.max(1, Math.round(height * scale)),
    };
  }

  const linear = Array.from({length: 256}, (_, byte) => {
    const v = byte / 255;
    return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
  });

  function oklab(red, green, blue) {
    const r = linear[red], g = linear[green], b = linear[blue];
    const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
    const m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
    const s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
    return [
      0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
      1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
      0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s,
    ];
  }

  const inks = PALETTE.map(({hex}) => {
    const rgb = parseInt(hex.slice(1), 16);
    return oklab(rgb >>> 16, (rgb >>> 8) & 255, rgb & 255);
  });

  // Each heap tracks the cheapest single-cell move between two fixed bins.
  // Old entries can be discarded on lookup once their cell has moved away.
  class MoveQueue {
    constructor() {
      this.items = [];
    }
    add(cell, cost) {
      const items = this.items;
      let pos = items.length;
      while (pos > 0) {
        const parent = (pos - 1) >> 1;
        if (items[parent].cost <= cost) break;
        items[pos] = items[parent];
        pos = parent;
      }
      items[pos] = {cell, cost};
    }
    cheapest(cells, from) {
      const items = this.items;
      while (items.length && cells[items[0].cell] !== from) {
        const last = items.pop();
        if (!items.length) break;
        let pos = 0;
        let child = 1;
        while (child < items.length) {
          if (child + 1 < items.length && items[child + 1].cost < items[child].cost) child++;
          if (last.cost <= items[child].cost) break;
          items[pos] = items[child];
          pos = child;
          child = 2 * pos + 1;
        }
        items[pos] = last;
      }
      return items[0];
    }
  }

  // Add unplaced cells one at a time along minimum-cost augmenting paths.
  // An edge a -> b represents the cheapest resident of a that could move to b.
  // This compresses the residual graph to at most eleven bins, including gaps.
  function fitStock(base, costs, capacity) {
    const bins = Array.from(capacity.keys()).filter(color => capacity[color] > 0);
    const queues = Array.from({length: stride}, () =>
      Array.from({length: stride}, () => new MoveQueue()));
    const cells = Array(base.length).fill(-1);
    const counts = Array(stride).fill(0);

    function place(cell, color) {
      cells[cell] = color;
      const offset = cell * stride;
      for (const to of bins) {
        if (to !== color) queues[color][to].add(cell, costs[offset + to] - costs[offset + color]);
      }
    }

    const pending = [];
    for (let i = 0; i < base.length; i++) {
      const color = base[i];
      if (counts[color] < capacity[color]) {
        place(i, color);
        counts[color]++;
      } else pending.push(i);
    }

    const edges = Array.from({length: stride}, () => Array(stride));
    const distance = new Float64Array(stride);
    const previous = new Int8Array(stride);
    for (const cell of pending) {
      previous.fill(-1);
      for (const from of bins) {
        distance[from] = costs[cell * stride + from];
        for (const to of bins) {
          if (from !== to) edges[from][to] = queues[from][to].cheapest(cells, from);
        }
      }

      // Reverse moves may save error, so edges can have negative cost.
      // Bellman-Ford on the bins finds the least expensive chain of swaps.
      for (let pass = 1; pass < bins.length; pass++) {
        let changed = false;
        for (const from of bins) {
          for (const to of bins) {
            const edge = edges[from][to];
            if (edge && distance[from] + edge.cost < distance[to]) {
              distance[to] = distance[from] + edge.cost;
              previous[to] = from;
              changed = true;
            }
          }
        }
        if (!changed) break;
      }

      let open = -1;
      for (const color of bins) {
        if (counts[color] < capacity[color] && (open < 0 || distance[color] < distance[open])) open = color;
      }
      counts[open]++;
      while (previous[open] >= 0) {
        const from = previous[open];
        place(edges[from][open].cell, open);
        open = from;
      }
      place(cell, open);
    }
    return cells;
  }

  function solve(rgb, caps) {
    const total = rgb.length / 3;
    const base = Array(total);
    const demand = Array(colorCount).fill(0);
    const costs = new Float64Array(total * stride);

    for (let i = 0; i < total; i++) {
      const [l, a, b] = oklab(rgb[i * 3], rgb[i * 3 + 1], rgb[i * 3 + 2]);
      let nearest = 0;
      let least = Infinity;
      for (let color = 0; color < colorCount; color++) {
        const ink = inks[color];
        const error = (l - ink[0]) ** 2 + (a - ink[1]) ** 2 + (b - ink[2]) ** 2;
        // Integer units avoid creating fictitious negative cycles through roundoff.
        costs[i * stride + color] = Math.round(error * 1e12);
        if (error < least) {
          nearest = color;
          least = error;
        }
      }
      // The empty bin has the same cost for every cell and only holds the shortfall.
      costs[i * stride + gap] = 2e12;
      base[i] = nearest;
      demand[nearest]++;
    }

    const capacity = caps.map(cap => cap === null ? total : Math.min(cap, total));
    const missing = Math.max(0, total - capacity.reduce((sum, cap) => sum + cap, 0));
    if (demand.every((needed, color) => needed <= capacity[color])) {
      return {cells: base.slice(), base, used: demand, reassigned: 0, missing};
    }
    const used = Array(colorCount).fill(0);
    if (missing === total) return {cells: Array(total).fill(-1), base, used, reassigned: 0, missing};

    capacity.push(missing);
    const cells = fitStock(base, costs, capacity);
    let reassigned = 0;
    for (let i = 0; i < total; i++) {
      if (cells[i] === gap) cells[i] = -1;
      else {
        used[cells[i]]++;
        if (cells[i] !== base[i]) reassigned++;
      }
    }
    return {cells, base, used, reassigned, missing};
  }

  return {PALETTE, gridSize, solve};
})();

if (typeof module !== 'undefined' && module.exports) module.exports = Tessera;

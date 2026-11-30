(function () {
  'use strict';

  // Row-major neighbour order also resolves exact D8 slope ties.
  const directions = [
    [-1, -1, Math.SQRT1_2], [0, -1, 1], [1, -1, Math.SQRT1_2],
    [-1,  0, 1],                          [1,  0, 1],
    [-1,  1, Math.SQRT1_2], [0,  1, 1], [1,  1, Math.SQRT1_2],
  ];

  function visitNeighbours(cell, w, h, visit) {
    const x = cell % w;
    const y = Math.floor(cell / w);
    for (const [dx, dy, inverseDistance] of directions) {
      const nx = x + dx;
      const ny = y + dy;
      if (nx >= 0 && nx < w && ny >= 0 && ny < h) {
        visit(ny * w + nx, inverseDistance);
      }
    }
  }

  // FIFO ordering within an elevation grows a broad front across flats.
  class FloodQueue {
    constructor(levels) {
      this.levels = levels;
      this.heap = [];
      this.ticket = new Uint32Array(levels.length);
      this.serial = 0;
    }

    before(a, b) {
      if (this.levels[a] === this.levels[b]) return this.ticket[a] < this.ticket[b];
      return this.levels[a] < this.levels[b];
    }

    push(cell) {
      this.ticket[cell] = this.serial++;
      let i = this.heap.length;
      while (i > 0) {
        const parent = Math.floor((i - 1) / 2);
        if (!this.before(cell, this.heap[parent])) break;
        this.heap[i] = this.heap[parent];
        i = parent;
      }
      this.heap[i] = cell;
    }

    pop() {
      const first = this.heap[0];
      const tail = this.heap.pop();
      if (this.heap.length === 0) return first;
      let i = 0;
      for (let child = 1; child < this.heap.length; child = 2 * i + 1) {
        if (child + 1 < this.heap.length && this.before(this.heap[child + 1], this.heap[child])) {
          child++;
        }
        if (!this.before(this.heap[child], tail)) break;
        this.heap[i] = this.heap[child];
        i = child;
      }
      this.heap[i] = tail;
      return first;
    }
  }

  function solve(w, h, heights, outlets) {
    const size = w * h;
    if (!Number.isInteger(w) || !Number.isInteger(h) || w < 1 || h < 1 ||
        size > 0x7fffffff || heights?.length !== size) {
      throw new RangeError('Expected a rectangular grid with one elevation per cell.');
    }
    if (outlets?.length !== 2 || outlets[0] === outlets[1] ||
        !Array.from(outlets).every(i => Number.isInteger(i) && i >= 0 && i < size)) {
      throw new RangeError('Expected two distinct outlet indices inside the grid.');
    }
    const filled = new Float64Array(size);
    for (let i = 0; i < size; i++) {
      if (!Number.isFinite(heights[i])) throw new RangeError('Elevations must be finite.');
      filled[i] = heights[i];
    }

    // Priority-Flood from only the two outlets. The first wave to enter a
    // depression reaches it across its lowest possible spill elevation.
    const next = new Int32Array(size).fill(-2);
    const queue = new FloodQueue(filled);
    for (const outlet of outlets) {
      next[outlet] = -1;
      queue.push(outlet);
    }
    const order = new Int32Array(size);
    let count = 0;
    while (queue.heap.length > 0) {
      const cell = queue.pop();
      order[count++] = cell;
      visitNeighbours(cell, w, h, neighbour => {
        if (next[neighbour] !== -2) return;
        filled[neighbour] = Math.max(filled[neighbour], filled[cell]);
        next[neighbour] = cell;
        queue.push(neighbour);
      });
    }

    // A steeper downhill receiver was popped earlier. On a level surface the
    // flood parent was popped earlier, so the same order works in both cases.
    const basin = new Uint8Array(size);
    basin[outlets[1]] = 1;
    for (const cell of order) {
      if (next[cell] === -1) continue;
      let bestSlope = 0;
      visitNeighbours(cell, w, h, (neighbour, inverseDistance) => {
        const slope = (filled[cell] - filled[neighbour]) * inverseDistance;
        if (slope > bestSlope) {
          bestSlope = slope;
          next[cell] = neighbour;
        }
      });
      basin[cell] = basin[next[cell]];
    }
    const accumulation = new Uint32Array(size).fill(1);
    for (let i = size - 1; i >= 0; i--) {
      const cell = order[i];
      if (next[cell] !== -1) accumulation[next[cell]] += accumulation[cell];
    }
    const totals = [accumulation[outlets[0]], accumulation[outlets[1]]];
    return { next, basin, accumulation, filled, totals };
  }

  function trace(next, start) {
    const route = [];
    let cell = start;
    while (cell !== -1) {
      if (!Number.isInteger(cell) || cell < 0 || cell >= next.length || route.length >= next.length) {
        throw new RangeError('Drainage path must stay inside the grid and reach an outlet.');
      }
      route.push(cell);
      cell = next[cell];
    }
    return route;
  }

  const api = { solve, trace };
  globalThis.Hydro = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})();

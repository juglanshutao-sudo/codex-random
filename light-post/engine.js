(function () {
  "use strict";

  const directions = ["N", "E", "S", "W"];
  const dx = [0, 1, 0, -1];
  const dy = [-1, 0, 1, 0];
  const reflection = [
    [1, 0, 3, 2], // Slash
    [3, 2, 1, 0], // Backslash
  ];

  function orientationOf(tile, index, rotations) {
    const value = tile.fixed ? tile.orientation : rotations[index] ?? tile.orientation;
    return value === 1 ? 1 : 0;
  }

  function trace(level, rotations = {}) {
    const { width, height, tiles } = level;
    const grid = new Array(width * height);
    const rays = [];
    let receiverCount = 0;

    tiles.forEach((tile, index) => {
      grid[tile.y * width + tile.x] = index;
      if (tile.type === "source") {
        rays.push({ x: tile.x, y: tile.y, dir: directions.indexOf(tile.dir), color: tile.color });
      }
      if (tile.type === "receiver") receiverCount++;
    });

    const segments = [];
    const lit = new Set();
    const visited = new Set();
    for (let cursor = 0; cursor < rays.length; cursor++) {
      let { x, y, dir, color } = rays[cursor];
      while (true) {
        // Revisiting a directed edge with this color cannot light another receiver.
        const state = ((y * width + x) * 4 + dir) + "/" + color;
        if (visited.has(state)) break;
        visited.add(state);
        const nextX = x + dx[dir];
        const nextY = y + dy[dir];
        const outside = nextX < 0 || nextY < 0 || nextX >= width || nextY >= height;
        segments.push({
          x1: x, y1: y,
          x2: outside ? x + dx[dir] / 2 : nextX,
          y2: outside ? y + dy[dir] / 2 : nextY,
          color,
        });
        if (outside) break;
        x = nextX;
        y = nextY;
        const index = grid[y * width + x];
        if (index === undefined) continue;
        const tile = tiles[index];
        if (tile.type === "receiver") {
          if (color === tile.color) lit.add(index);
          break;
        }
        if (tile.type === "block" || tile.type === "source") break;
        if (tile.type === "filter") {
          color = tile.color;
        } else if (tile.type === "mirror" || tile.type === "splitter") {
          const reflected = reflection[orientationOf(tile, index, rotations)][dir];
          if (tile.type === "splitter") {
            rays.push({ x, y, dir: reflected, color });
          } else {
            dir = reflected;
          }
        }
      }
    }
    return {
      segments,
      lit: [...lit].sort((a, b) => a - b),
      solved: receiverCount > 0 && lit.size === receiverCount,
    };
  }

  function findHint(level, rotations = {}) {
    const current = trace(level, rotations);
    if (current.solved) return null;

    const at = new Map();
    level.tiles.forEach((tile, index) => {
      if (!tile.fixed && (tile.type === "mirror" || tile.type === "splitter")) {
        at.set(tile.y * level.width + tile.x, index);
      }
    });
    // Prefer a piece the player can already see on a beam when shortest routes tie.
    const ordered = new Set();
    for (const { x2, y2 } of current.segments) {
      if (!Number.isInteger(x2) || !Number.isInteger(y2)) continue;
      const index = at.get(y2 * level.width + x2);
      if (index !== undefined) ordered.add(index);
    }
    for (const index of at.values()) ordered.add(index);

    const pieces = [...ordered];
    const trial = { ...rotations };
    // Each piece has two positions, so an optimal route flips each changed piece once.
    function tryFlips(start, remaining, first) {
      if (remaining === 0) return trace(level, trial).solved ? first : null;
      for (let i = start; i <= pieces.length - remaining; i++) {
        const index = pieces[i];
        const original = orientationOf(level.tiles[index], index, rotations);
        trial[index] = 1 - original;
        const hint = tryFlips(i + 1, remaining - 1, first ?? index);
        trial[index] = original;
        if (hint !== null) return hint;
      }
      return null;
    }
    for (let count = 1; count <= pieces.length; count++) {
      const hint = tryFlips(0, count, null);
      if (hint !== null) return hint;
    }
    return null;
  }

  const engine = { trace, findHint };
  if (typeof window !== "undefined") window.LightPostEngine = engine;
  if (typeof module !== "undefined" && module.exports) module.exports = engine;
})();

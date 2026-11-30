/* Shared by the canvas renderer and the offline Node tests. */
(function () {
  'use strict';

  const BOARD = Object.freeze({ width: 1000, height: 620 });
  const TARGET = Object.freeze({ x: 285, y: 63, scale: 0.62, width: 640, height: 800 });
  const SNAP_RADIUS = 30;
  const TURN = 15;
  const MARGIN = 35;

  // Each row specifies an interior fracture site (image x/y), then the loose
  // sherd's display center (board x/y) and its rotation. The last is the foot.
  const layouts = [
    [
      [307, 115, 465, 94, -15],
      [195, 298, 266, 204, -15],
      [417, 252, 675, 157, 15],
      [179, 453, 225, 406, 15],
      [438, 423, 713, 350, -15],
      [341, 575, 658, 499, 15],
      [311, 714]
    ],
    [
      [320, 113, 485, 89, 15],
      [282, 302, 305, 170, -15],
      [373, 337, 639, 156, 30],
      [179, 449, 190, 322, -30],
      [306, 430, 343, 302, 15],
      [460, 457, 761, 311, -15],
      [224, 577, 243, 464, -15],
      [385, 591, 670, 476, 30],
      [316, 700]
    ],
    [
      [316, 107, 481, 82, -15],
      [208, 240, 300, 132, 30],
      [414, 217, 665, 133, -15],
      [153, 350, 171, 258, -30],
      [304, 322, 357, 230, 15],
      [461, 368, 794, 262, 30],
      [171, 497, 151, 402, 30],
      [305, 459, 642, 301, -15],
      [454, 492, 802, 421, -30],
      [239, 612, 283, 509, 15],
      [376, 604, 652, 496, -30],
      [315, 722]
    ]
  ];

  const point = (x, y) => ({ x, y });
  const round = value => Math.round(value * 1000) / 1000;
  const clamp = (value, low, high) => Math.min(high, Math.max(low, value));
  const wrap = angle => ((angle + 180) % 360 + 360) % 360 - 180;

  // Clip a convex cell against the bisector of two sites. A shared vertex
  // calculated independently by two cells is quantized after all clipping.
  function bisect(cell, site, neighbor) {
    const dx = neighbor[0] - site[0];
    const dy = neighbor[1] - site[1];
    const midX = (neighbor[0] + site[0]) / 2;
    const midY = (neighbor[1] + site[1]) / 2;
    const side = p => (p.x - midX) * dx + (p.y - midY) * dy;
    const output = [];
    let previous = cell[cell.length - 1];
    let prevSide = side(previous);
    for (const current of cell) {
      const currSide = side(current);
      if ((prevSide > 0) !== (currSide > 0)) {
        const t = prevSide / (prevSide - currSide);
        output.push(point(previous.x + (current.x - previous.x) * t,
          previous.y + (current.y - previous.y) * t));
      }
      if (currSide <= 0) output.push(current);
      previous = current;
      prevSide = currSide;
    }
    return output;
  }

  function fracture(a, b, cache) {
    const reverse = a.x > b.x || (a.x === b.x && a.y > b.y);
    const [start, end] = reverse ? [b, a] : [a, b];
    const key = [start.x, start.y, end.x, end.y].join(',');
    let edge = cache.get(key);
    if (!edge) {
      edge = [start];
      const dx = end.x - start.x;
      const dy = end.y - start.y;
      const length = Math.hypot(dx, dy);
      const perimeter = (dx === 0 && [0, TARGET.width].includes(start.x)) ||
        (dy === 0 && [0, TARGET.height].includes(start.y));
      if (!perimeter && length > 20) {
        const count = Math.ceil(length / 16);
        let seed = (Math.round(start.x * 199 + start.y * 227 + end.y * 311) + 1) >>> 0;
        for (let i = 1; i < count; i++) {
          seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
          const t = i / count;
          // Taper the chipped edge near each three-way junction.
          const offset = (seed / 4294967296 - 0.5) * 8 * Math.sin(Math.PI * t);
          edge.push(point(round(start.x + dx * t - dy / length * offset),
            round(start.y + dy * t + dx / length * offset)));
        }
      }
      edge.push(end);
      cache.set(key, edge);
    }
    return reverse ? edge.slice().reverse() : edge;
  }

  function makePolygon(layout, site, cache, junctions) {
    let cell = [point(0, 0), point(TARGET.width, 0),
      point(TARGET.width, TARGET.height), point(0, TARGET.height)];
    for (const neighbor of layout) {
      if (neighbor !== site) cell = bisect(cell, site, neighbor);
    }
    // The same bisectors may intersect in a different calculation order in
    // each cell. Reuse their junction before rounding an exact half-thousandth.
    const vertices = cell.map(p => {
      const existing = junctions.find(q => Math.abs(q.x - p.x) < 1e-7 && Math.abs(q.y - p.y) < 1e-7);
      if (!existing) junctions.push(p);
      const source = existing || p;
      return point(round(source.x), round(source.y));
    });
    const polygon = [];
    for (const [index, a] of vertices.entries()) {
      const b = vertices[(index + 1) % vertices.length];
      if (a.x !== b.x || a.y !== b.y) polygon.push(...fracture(a, b, cache).slice(0, -1));
    }
    return polygon;
  }

  // A saved envelope is tied to one illustration. Ignore bad individual
  // records so valid progress from the rest of the vessel can still be used.
  function restore(game, saved) {
    if (typeof saved === 'string') {
      try {
        saved = JSON.parse(saved);
      } catch {
        return;
      }
    }
    if (!saved || saved.version !== 1 || saved.level !== game.level ||
      !Array.isArray(saved.pieces) || saved.pieces.length > game.pieces.length) return;
    const records = new Map();
    for (const record of saved.pieces) {
      if (typeof record?.id === 'string') {
        records.set(record.id, records.has(record.id) ? null : record);
      }
    }
    for (const piece of game.pieces) {
      const record = records.get(piece.id);
      if (piece.locked || !record || typeof record.locked !== 'boolean') continue;
      const { x, y, angle, locked } = record;
      if (!Number.isFinite(x) || !Number.isFinite(y) || !Number.isInteger(angle) ||
        angle < -180 || angle >= 180 || angle % TURN !== 0 ||
        x < MARGIN || x > BOARD.width - MARGIN || y < MARGIN || y > BOARD.height - MARGIN) continue;
      if (locked && (angle !== 0 || x !== piece.target.x || y !== piece.target.y)) continue;
      Object.assign(piece, { x, y, angle, locked });
    }
  }

  function createGame(level = 0, saved) {
    if (!Number.isInteger(level) || level < 0 || level >= layouts.length) level = 0;
    const layout = layouts[level];
    const cache = new Map();
    const junctions = [];
    const pieces = layout.map((row, index) => {
      const center = point(row[0], row[1]);
      const target = point(TARGET.x + center.x * TARGET.scale, TARGET.y + center.y * TARGET.scale);
      const locked = index === layout.length - 1;
      return {
        id: 'p' + index, polygon: makePolygon(layout, row, cache, junctions), center, target,
        x: locked ? target.x : row[2], y: locked ? target.y : row[3],
        angle: locked ? 0 : row[4], locked
      };
    });
    const game = { level, pieces };
    if (saved) restore(game, saved);
    return game;
  }

  function loosePiece(game, id) {
    return game.pieces.find(piece => piece.id === id && !piece.locked);
  }

  // The center always lies inside the pottery and stays reachable, including
  // after dragging on a narrow display or restoring a previous session.
  function move(game, id, x, y) {
    const piece = loosePiece(game, id);
    if (!piece || !Number.isFinite(x) || !Number.isFinite(y)) return false;
    piece.x = clamp(x, MARGIN, BOARD.width - MARGIN);
    piece.y = clamp(y, MARGIN, BOARD.height - MARGIN);
    return true;
  }

  function rotate(game, id, steps = 1) {
    const piece = loosePiece(game, id);
    if (!piece || !Number.isSafeInteger(steps)) return false;
    piece.angle = wrap(piece.angle + steps % 24 * TURN);
    return true;
  }

  // Both dragging and tapping a target can place the center. Neither action
  // locks an incorrectly rotated sherd. Return true only on the first fit.
  function trySnap(game, id) {
    const piece = loosePiece(game, id);
    if (!piece || piece.angle !== 0 ||
      Math.hypot(piece.x - piece.target.x, piece.y - piece.target.y) > SNAP_RADIUS) return false;
    piece.x = piece.target.x;
    piece.y = piece.target.y;
    piece.locked = true;
    return true;
  }

  function resetPiece(game, id) {
    const piece = loosePiece(game, id);
    if (!piece) return false;
    const row = layouts[game.level][Number(id.slice(1))];
    [piece.x, piece.y, piece.angle] = row.slice(2);
    return true;
  }

  const fittedCount = game => game.pieces.filter(piece => piece.locked).length;
  const serialize = game => ({
    version: 1, level: game.level,
    pieces: game.pieces.map(({ id, x, y, angle, locked }) => ({ id, x, y, angle, locked }))
  });

  const api = { BOARD, TARGET, createGame, move, rotate, trySnap, fittedCount, serialize, resetPiece };
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (typeof window === 'object') window.SherdEngine = api;
})();

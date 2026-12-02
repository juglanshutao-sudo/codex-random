"use strict";
const Orchard = (() => {
  function blank(level) {
    return Array.from({length: level.w * level.h}, (_, cell) => level.wells.indexOf(cell));
  }

  function valid(level, map) {
    return Array.isArray(map) && map.length === level.w * level.h &&
      map.every((zone, cell) => Number.isInteger(zone) && zone >= -1 && zone < level.wells.length &&
        (!level.wells.includes(cell) || level.wells[zone] === cell));
  }

  function adjacent(level, cell) {
    const x = cell % level.w;
    return [x > 0 ? cell - 1 : -1, x + 1 < level.w ? cell + 1 : -1, cell - level.w, cell + level.w]
      .filter(n => n >= 0 && n < level.w * level.h);
  }

  function examine(level, map) {
    const regions = level.wells.map((well, id) => {
      const area = map.filter(zone => zone === id).length;
      const blooms = level.flowers.filter(cell => map[cell] === id).length;
      const seen = new Set([well]);
      const queue = [well];
      for (let i = 0; i < queue.length; i++) {
        for (const n of adjacent(level, queue[i])) {
          if (map[n] === id && !seen.has(n)) {
            seen.add(n);
            queue.push(n);
          }
        }
      }
      const connected = seen.size === area;
      return {area, blooms, connected, done: connected && area === level.quota && blooms === 1};
    });
    return {regions, filled: map.filter(id => id >= 0).length, won: regions.every(r => r.done) && !map.includes(-1)};
  }
  return {blank, valid, examine, adjacent};
})();
if (typeof module !== "undefined") module.exports = Orchard;

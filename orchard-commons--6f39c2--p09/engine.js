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
  // Enumerate connected four-cell plots around each individual well. Each
  // candidate must cover every existing assignment of that colour.
  function complete(level, map) {
    const groups = level.wells.map((well,id) => {
      let shapes = new Set([1 << well]);
      for (let size=1; size<level.quota; size++) {
        const larger = new Set();
        for (const mask of shapes) {
          for (let cell=0; cell<map.length; cell++) {
            if (!(mask & (1 << cell))) continue;
            for (const step of adjacent(level,cell)) {
              if (!(mask & (1 << step)) && (map[step] < 0 || map[step] === id))
                larger.add(mask | (1 << step));
            }
          }
        }
        shapes = larger;
      }
      const options = [...shapes].filter(mask =>
        level.flowers.filter(cell => mask & (1 << cell)).length === 1 &&
        map.every((owner,cell) => owner !== id || (mask & (1 << cell))));
      return {id,options};
    }).sort((a,b) => a.options.length-b.options.length);
    const chosen = [];
    function fit(index, used) {
      if (index === groups.length) return true;
      const group=groups[index];
      for (const mask of group.options) {
        if (mask & used) continue;
        chosen[group.id] = mask;
        if (fit(index+1,used|mask)) return true;
      }
      return false;
    }
    return fit(0,0) ? map.map((_,cell) => chosen.findIndex(mask => mask & (1<<cell))) : null;
  }
  return {blank, valid, examine, adjacent, complete};
})();
if (typeof module !== "undefined") module.exports = Orchard;

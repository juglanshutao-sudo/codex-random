/* This module only accepts the public cell map. It has no seed or game state. */
(function (root) {
  'use strict';
  const width = 6;
  const unknown = -2;
  const shapes = [
    [[0,0],[1,0],[2,0]], [[0,0],[0,1],[0,2]],
    [[0,0],[1,0],[0,1]], [[0,0],[1,0],[1,1]],
    [[0,0],[0,1],[1,1]], [[1,0],[0,1],[1,1]]
  ];

  function candidates(map, section, id) {
    const {x,y,w,h} = section;
    const traces = map.flatMap((value,i) => value===id ? [i] : []);
    const fits = [];
    for (let row=y; row<y+h; row++) {
      for (let col=x; col<x+w; col++) {
        for (const shape of shapes) {
          if (shape.some(([dx,dy]) => col+dx>=x+w || row+dy>=y+h)) continue;
          const cells=shape.map(([dx,dy]) => (row+dy)*width+col+dx);
          if (cells.every(i => map[i]===unknown || map[i]===id) &&
              traces.every(i => cells.includes(i))) fits.push(cells);
        }
      }
    }
    return fits;
  }

  function study(map, section, activeIds, mode, edge, canSeparate) {
    const options=activeIds.map(id => candidates(map,section,id));
    // After a lift or fracture every cell of that fossil has become public.
    const resolved=[0,1,2].filter(id=>!activeIds.includes(id)).map(id=>
      map.flatMap((value,i)=>value===id?[i]:[]));
    const occupied=new Set(), choice=[], outcomes=new Map();
    let total=0;
    function visit(depth) {
      if (depth < options.length) {
        for (const shape of options[depth]) {
          if (shape.some(i => occupied.has(i))) continue;
          shape.forEach(i => occupied.add(i)); choice.push(shape);
          visit(depth+1);
          choice.pop(); shape.forEach(i => occupied.delete(i));
        }
        return;
      }
      // The game's public generation rule promises each starting plate a two-cut solution.
      if (!canSeparate([...choice,...resolved])) return;
      const sides=[0,0]; let broken=0;
      for (const shape of choice) {
        const first=shape.filter(i => (mode==='vertical' ? i%width : Math.floor(i/width)) < edge).length;
        if (first===3) sides[0]++;
        else if (first===0) sides[1]++;
        else broken++;
      }
      const lifted=sides.filter(n=>n===1).length;
      const key=broken+','+lifted;
      if (!outcomes.has(key)) {
        const witness=choice.map((cells,j)=>({id:activeIds[j],cells:cells.slice()}));
        outcomes.set(key,{broken,lifted,witness});
      }
      total++;
    }
    visit(0);
    return {total,outcomes:[...outcomes.values()].sort((a,b)=>a.broken-b.broken || b.lifted-a.lifted)};
  }
  if (typeof module==='object') module.exports={study};
  else root.CutStudy={study};
})(globalThis);

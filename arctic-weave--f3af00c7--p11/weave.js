/* Coordinates refer to the upper-left cell; y increases toward the bottom. */
'use strict';
const Weave = (() => {
  const vector = { N:[0,-1], S:[0,1], E:[1,0], W:[-1,0] };
  const opposite = {N:'S',S:'N',W:'E',E:'W'};
  const key = (x,y) => x+','+y;
  const horizontal = d => d.dir==='N' || d.dir==='S';
  function cells(d) {
    return [[d.x,d.y], [d.x+(horizontal(d)?1:0),d.y+(horizontal(d)?0:1)]];
  }
  function shuffle(prior, order, coin) {
    const locations = new Map(prior.map(d=>[key(d.x,d.y),d]));
    const kept=[], removed=[], moved=[], created=[];
    const busy = new Set();
    for (const tile of prior) {
      const [dx,dy]=vector[tile.dir], x=tile.x+dx, y=tile.y+dy;
      const neighbor=locations.get(key(x,y));
      if (neighbor && neighbor.dir===opposite[tile.dir]) { removed.push(tile); continue; }
      kept.push(tile);
      const survivor={...tile,x,y};
      moved.push(survivor);
      cells(survivor).forEach(([cx,cy])=>busy.add(key(cx,cy)));
    }
    let holes=0;
    for(let y=-order;y<order;y++) {
      const width=order-Math.floor(Math.abs(y+0.5));
      for(let x=-width;x<width;x++) {
        if(busy.has(key(x,y))) continue;
        const h=coin();
        const a={x,y,dir:h?'N':'W',born:order,id:order+'.'+holes+'a'};
        const b={x:x+(h?0:1),y:y+(h?1:0),dir:h?'S':'E',born:order,id:order+'.'+holes+'b'};
        created.push(a,b);
        for(const d of [a,b]) cells(d).forEach(([cx,cy])=>busy.add(key(cx,cy)));
        holes++;
      }
    }
    return {order, kept, removed, moved, created, full:[...moved,...created], holes};
  }
  function coinFor(seed) {
    let h=2166136261;
    for (const c of seed) h=Math.imul(h^c.codePointAt(0),16777619);
    return () => { h=(h+0x6d2b79f5)>>>0; let t=Math.imul(h^(h>>>15),h|1);
      t^=t+Math.imul(t^(t>>>7),t|61); return ((t^(t>>>14))>>>0)>=0x80000000; };
  }
  function history(seed,n) {
    const deck=[],coin=coinFor(seed);
    let prior=[];
    for(let i=1;i<=n;i++) {const s=shuffle(prior,i,coin); deck.push(s); prior=s.full;}
    return deck;
  }
  return {cells, horizontal, shuffle, coinFor, history};
})();
if (typeof module!=='undefined') module.exports=Weave;

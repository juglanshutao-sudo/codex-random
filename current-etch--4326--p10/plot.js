/* Build a two-pen job in plate coordinates. Travel excludes drawing and any return home. */
(function (root) {
  "use strict";
  const E = typeof module === "undefined" ? root.Etch : require("./engine.js");
  const origin=[0,0];
  const distance=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
  function travel(strokes) {
    let at=origin, length=0;
    for(const pts of strokes) {length+=distance(at,pts[0]);at=pts.at(-1);}
    return length;
  }
  function route(strokes) {
    const pending=strokes.slice(), ordered=[];
    let at=origin;
    while(pending.length) {
      let best=Infinity, index=0, reverse=false;
      for(const [i,pts] of pending.entries()) {
        const head=distance(at,pts[0]), tail=distance(at,pts.at(-1));
        if(Math.min(head,tail)<best) {index=i;reverse=tail<head;best=Math.min(head,tail);}
      }
      const [next]=pending.splice(index,1);
      const pts=reverse?next.slice().reverse():next;
      ordered.push(pts);at=pts.at(-1);
    }
    return travel(ordered) <= travel(strokes) ? ordered : strokes;
  }
  function plan(lines) {
    const main=[], accent=[];
    const cx=539,cy=138,r=57;
    // Parallel hatching with 1 mm pitch on the fixed 240 × 170 mm sheet.
    for(let dy=-54.4;dy<=54.40001;dy+=3.2) {
      const dx=Math.sqrt(r*r-dy*dy);
      accent.push([[cx-dx,cy+dy],[cx+dx,cy+dy]]);
    }
    for(const line of lines) {
      const pts=line.points.map(([x,y])=>[x+44,y+62]);
      (line.warm?accent:main).push(pts);
    }
    const layers=[main,accent], ordered=layers.map(route);
    return {layers:ordered,before:layers.reduce((s,p)=>s+travel(p),0)*.3125,
      after:ordered.reduce((s,p)=>s+travel(p),0)*.3125};
  }
  function render(raw,job) {
    const s=E.edition(raw);
    const layers=job.layers.map((strokes,i)=>{
      const title=i===0?"1 Key":"2 Accent";
      const paths=strokes.map(points=>'<polyline points="'+points.map(([x,y])=>x.toFixed(2)+','+y.toFixed(2)).join(' ')+'"/>').join('');
      return '<g id="pen-'+(i+1)+'" inkscape:groupmode="layer" inkscape:label="'+title+'" stroke="'+E.inks[s.ink][i+1]+'">'+paths+'</g>';
    }).join('');
    return `<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="240mm" height="170mm" viewBox="0 0 768 544" fill="none" stroke-width="1" stroke-linecap="round" stroke-linejoin="round"><title>Current Etch · ${s.seed} · two-pen drawing</title><metadata id="current-etch-edition">${JSON.stringify(s)}</metadata>${layers}</svg>`;
  }
  const api={plan,render,travel,route};
  if(typeof module!=="undefined" && module.exports) module.exports=api;
  else root.Plot=api;
})(globalThis);

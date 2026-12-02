// Orthographic projection of a half-twisted strip. The two edges meet in reverse.
(function(root) {
  'use strict';
  const TAU = Math.PI * 2;
  const fmt = n => n.toFixed(2);
  function point(t,u) {
    const a=t+0.34;
    const w=53*u*Math.cos(t/2+0.1);
    const x=(157+w)*Math.cos(a), y=(157+w)*Math.sin(a);
    const z=63*u*Math.sin(t/2+0.1) + 12*Math.sin(2*a);
    return {x:291+x*1.27+0.14*y, y:116+y*0.42-z*0.9-0.06*x, d:y+z*0.33};
  }
  const at=p=>fmt(p.x)+','+fmt(p.y);
  function tint(color,amount) {
    return 'rgb('+color.map(c=>Math.max(0,Math.min(255,Math.round(c*amount)))).join(',')+')';
  }
  function art(state, side) {
    const track=state.players[side].track, layer=[];
    const slices=140, step=TAU/slices;
    const anchor=[235,182,86], placed=[245,235,202], live=[242,126,83], empty=[151,195,173];
    for (let i=0;i<slices;i++) {
      const t=i*step, end=t+step+0.00015, mid=t+step/2, slot=Math.floor(i/20);
      const color=slot===0?anchor:slot<=track.length?placed:slot===track.length+1?live:empty;
      const light=0.92+0.07*Math.sin(mid+0.7)+0.035*Math.cos(mid*1.5);
      const a=point(t,-1), b=point(end,-1), c=point(end,1), d=point(t,1);
      const edge = (u,stroke,width,opacity=1) => '<path d="M'+at(point(t,u))+' L'+at(point(end,u))+'" fill="none" stroke="'+stroke+'" opacity="'+opacity+'" stroke-width="'+width+'"/>';
      const cross = (s,stroke,width,opacity=1) => '<path d="M'+at(point(s,-1))+' L'+at(point(s,1))+'" stroke="'+stroke+'" opacity="'+opacity+'" stroke-width="'+width+'"/>';
      let bit='<polygon points="'+[a,b,c,d].map(at).join(' ')+'" stroke="'+tint(color,light)+'" stroke-width=".65" fill="'+tint(color,light)+'"/>';
      bit+=edge(-1,'#214d48',1.6)+edge(1,'#214d48',1.6);
      bit+=edge(-0.82,'#315e50',0.8,0.7)+edge(0.82,'#315e50',0.8,0.7)+edge(0,'#315e50',1,0.75);
      if(i%20===0) bit+=cross(t,'#193e3c',2.7);
      if(slot>track.length+1 && i%2===0) bit+=cross(t,'#375f55',0.55,0.28);
      layer.push({depth:point(mid,0).d,bit});
      if((slot===0 || slot<=track.length) && (i%20===5 || i%20===15)) {
        const move=slot===0?null:track[slot-1];
        const values=move?(i%20===5?move.left:move.right):state.anchor;
        for (const [index,u] of [-0.44,0.44].entries()) {
          const p=point(mid,u), h=point(mid+0.004,u), v=point(mid,u+0.01);
          // Pips sit on the curved surface, each transformed to its local tangent.
          const pts=values[index]===1?[[0,0]]:values[index]===2?[[-1,-1],[1,1]]:[[-1,-1],[0,0],[1,1]];
          const dots=pts.map(([dx,dy])=>'<circle cx="'+dx*4.8+'" cy="'+dy*4.8+'" r="3.35"/>').join('');
          const m=[(h.x-p.x)/0.72,(h.y-p.y)/0.72,(v.x-p.x)/0.52,(v.y-p.y)/0.52,p.x,p.y];
          layer.push({depth:p.d+3,bit:'<g fill="#23453d" transform="matrix('+m.map(fmt).join(' ')+')">'+dots+'</g>'});
        }
      }
    }
    layer.sort((a,b)=>a.depth-b.depth);
    return '<svg class="band-art" viewBox="0 0 580 236" role="img" aria-label="Half-twisted ribbon with '+track.length+' of six tiles placed"><defs><filter id="shadow"><feGaussianBlur stdDeviation="6"/></filter></defs><ellipse cx="292" cy="204" rx="167" ry="10" fill="#082f2d" opacity=".24" filter="url(#shadow)"/>'+layer.map(x=>x.bit).join('')+'</svg>';
  }
  root.renderBand=art;
})(globalThis);

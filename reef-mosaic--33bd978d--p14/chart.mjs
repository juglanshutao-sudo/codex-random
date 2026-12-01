const NS = 'http://www.w3.org/2000/svg';
function el(name, attrs = {}, content) {
  const n = document.createElementNS(NS,name);
  for (const [k,v] of Object.entries(attrs)) n.setAttribute(k,v);
  if (content !== undefined) n.textContent = content;
  return n;
}
const tones = ['#aa4733','#235e5a'];
const faces = ['#eed1b0','#d6e3c5','#e7deb7','#e0e4c6','#c9e1c9','#efdbb3','#e5e2b9','#cce2cd','#e6ddbc'];
const glyphs = [
  '<path d="M-12 8Q-19-4-14-9Q-7-16 0-12Q9-16 14-7Q18-2 9 10L0 14Z M0 12L-13-7M0 12L-7-11M0 12V-11M0 12L7-11M0 12L13-5M-4 14H4"/>',
  '<path d="M-2 14Q1 3 0-14M0 5Q-8 2-11-4M0-2Q6-3 8-10M-1 8Q8 9 13 1M-7 0L-7-7M5-5L4-11M7 7L8 1M-1-6L-5-12"/>',
  '<path d="M0-14L4-4 14-5 7 2 10 13 1 7 -9 14 -6 3 -15-3 -4-4Z M0-8L1 2 8-2M1 2L6 8M1 2L-5 8M1 2L-9-1"/>',
  '<path d="M-6 14C-14 2 5 0-2-13M-6 14C-1 5 13-1 7-12M-4 12Q10 10 13 1M-8 10Q-15 3-12-6"/>'
];
function defs() {
  const d = el('defs');
  d.innerHTML = '<pattern id="sea-dots" width="9" height="9" patternUnits="userSpaceOnUse"><circle cx="1" cy="2" r=".55" fill="#356d65" opacity=".28"/><circle cx="6" cy="7" r=".38" fill="#fff7df" opacity=".8"/></pattern><pattern id="grain" width="8" height="8" patternUnits="userSpaceOnUse"><circle cx="1" cy="2" r=".47" fill="#596e57" opacity=".3"/><path d="M5 6l1-.45" stroke="#799279" opacity=".45" stroke-width=".6"/></pattern>' +
    glyphs.map((g,i) => '<g id="specimen'+i+'" fill="none" stroke="#345e4e" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.15">'+g+'</g>').join('');
  return d;
}
function points(b, verts){return verts.map(v => b.points[v].join(',')).join(' ');}
function line(p,q,attrs){return el('line',{x1:p[0],y1:p[1],x2:q[0],y2:q[1],...attrs});}
function smooth(pts) {
  const mid=(a,b)=>[(a[0]+b[0])/2,(a[1]+b[1])/2].join(' ');
  return 'M'+mid(pts.at(-1),pts[0])+pts.map((p,i) => 'Q'+p.join(' ')+' '+mid(p,pts[(i+1)%pts.length])).join('')+'Z';
}
function terrain(svg,b) {
  svg.append(el('rect',{width:520,height:345,fill:'#b8d4c3'}),el('rect',{width:520,height:345,fill:'url(#sea-dots)'}));
  const bounds = b.outline.map(v=>b.points[v]);
  for(let i=14;i>=0;i--){
    const k = 1.10+i*.074;
    const shore = bounds.map(([x,y],j) => [260+(x-260)*k+Math.sin(j*2+i*.28)*2.8,169+(y-169)*k+Math.cos(j+i*.25)*2.8]);
    svg.append(el('path',{d:smooth(shore),stroke:i%3===0?'#629789':'#80aa96','stroke-width':i%3===0?1.25:.68,fill:i===0?'#a0bc9d':'none',opacity:i===0?1:.8}));
  }
  const print = el('g',{class:'map-print','font-family':'Georgia,serif',fill:'#436c61'});
  print.append(el('path',{d:'M20 53V20L15 35L20 32L25 35Z',stroke:'#54776b',fill:'#bdd5be','stroke-width':1}),
    el('text',{x:20,y:16,'text-anchor':'middle','font-size':9,'font-weight':700},'N'),
    el('text',{x:488,y:30,'text-anchor':'end','font-size':10,'font-style':'italic','letter-spacing':1.2},'Open sea'),
    el('text',{x:21,y:325,'font-size':9,'letter-spacing':1.3},'外 海'),el('path',{d:'M444 319h45m-45-3v6m15-6v6m15-6v6m15-6v6',stroke:'#52796a',fill:'none','stroke-width':1}));
  svg.append(print);
}
function cell(svg, b, state, i) {
  const face=b.faces[i], [x,y]=face.center, owner=state.owners[i], pts=points(b,face.verts);
  const col = owner===-1 ? faces[i%faces.length] : owner===0 ? '#dfa994' : '#8ebbae';
  svg.append(el('polygon',{points:pts,fill:col}),el('polygon',{points:pts,fill:'url(#grain)'}));
  const group = el('g',{class:'map-print','aria-hidden':true});
  // Echo the outline within each pool, as etched relief rather than a second playable boundary.
  for(let r=0;r<3;r++){
    const inset=face.verts.map((v,j)=>{const [a,c]=b.points[v];const k=.92-r*.065;return [x+(a-x)*k+Math.sin(j+r)*1.5,y+(c-y)*k];});
    group.append(el('path',{d:smooth(inset),fill:'none',stroke:'#829b74',opacity:.5,'stroke-width':.7}));
  }
  group.append(el('use',{href:'#specimen'+((i+face.value)%4),transform:'translate('+(x-15)+' '+(y+2)+') scale(.78)',opacity:.88}),
    el('text',{x:x+9,y:y+7,'font-family':'Georgia,serif','font-size':25,'font-weight':700,'text-anchor':'middle',fill:owner<0?'#27483c':tones[owner]},String(face.value)),
    el('text',{x:x+19,y:y-3,'font-family':'monospace','font-size':14,'font-weight':700,fill:'#405548'},face.id));
  if(owner>=0) group.append(el('text',{x:x+9,y:y+18,'text-anchor':'middle','font-size':9,fill:tones[owner]},owner===0?'●':'◆'));
  svg.append(group);
}
export function draw(svg,b,state,{active,selected,onEdge,onKey}) {
  svg.replaceChildren(defs());terrain(svg,b);
  b.faces.forEach((_,i)=>cell(svg,b,state,i));
  const last=state.moves.at(-1)?.edge;
  for(const e of b.edges){
    const p=b.points[e.a],q=b.points[e.b],v=state.walls[e.index];
    const dead = e.faces.every(f=>state.owners[f]>=0);
    if(e.rock){
      svg.append(line(p,q,{stroke:'#4a6350','stroke-width':5.2}),line(p,q,{stroke:'#9caa8b','stroke-width':1,'stroke-dasharray':'2 3'}));
    }else if(v>=0){
      svg.append(line(p,q,{stroke:'#f6e9c8','stroke-width':6.8}),line(p,q,{stroke:tones[v],'stroke-width':4.2}));
      if(e.index===last) svg.append(el('circle',{cx:(p[0]+q[0])/2,cy:(p[1]+q[1])/2,r:3.5,fill:'#fff2ce',stroke:tones[v],'stroke-width':1.8}));
    }else{
      svg.append(line(p,q,{stroke:'#436958','stroke-width':e.coast?2:1.65,'stroke-dasharray':'4 3',opacity:dead?.32:1}));
    }
  }
  for(const [x,y] of b.points) svg.append(el('circle',{cx:x,cy:y,r:2.8,fill:'#f4ead0',stroke:'#4c6f58','stroke-width':1.25}));
  for(const e of b.edges){
    if(!active || state.walls[e.index] !== -1 || !e.faces.some(f=>state.owners[f]<0)) continue;
    const p=b.points[e.a],q=b.points[e.b], g=el('g',{class:'map-edge'+(e.index===selected?' chosen':''),'data-edge':e.index,
      tabindex:e.index===selected?0:-1,role:'button','aria-label':edgeName(b,e)});
    g.append(el('title',{},edgeName(b,e)),line(p,q,{class:'halo',stroke:'#aa6b1b','stroke-width':5,'stroke-dasharray':'7 4','stroke-linecap':'butt'}),line(p,q,{class:'hit'}));
    g.addEventListener('click',()=>onEdge(e.index));g.addEventListener('keydown',evt=>onKey(evt,e.index));svg.append(g);
  }
}
export function edgeName(b,e){return e.label+' · '+e.faces.map(i=>b.faces[i].id).join(' / ')+(e.coast?' 海口':' 池间');}
export function nearest(b, options, current, key) {
  const center = id => {const e=b.edges[id],a=b.points[e.a],z=b.points[e.b];return [(a[0]+z[0])/2,(a[1]+z[1])/2];};
  const [x,y]=center(current),[u,v]={ArrowUp:[0,-1],ArrowDown:[0,1],ArrowLeft:[-1,0],ArrowRight:[1,0]}[key];
  let best=current,min=Infinity;
  for(const n of options){const [a,z]=center(n),dx=a-x,dy=z-y,d=dx*u+dy*v;
    if(d<=.01) continue;
    const cost=Math.hypot(dx,dy)+2*Math.abs(dx*v-dy*u);
    if(cost<min){min=cost;best=n;}
  }
  return best;
}

export function showRoute(svg,b,trace) {
  const g=el('g',{class:'map-print route-overlay','aria-hidden':true});
  const pts=[], first=b.faces[trace.steps[0].from].center;
  // Offset pool waypoints vertically so their point values remain legible.
  pts.push([first[0], first[1]+15]);
  let cutPoint;
  for(const step of trace.steps) {
    const e=b.edges[step.edge],p=b.points[e.a],q=b.points[e.b],mid=[(p[0]+q[0])/2,(p[1]+q[1])/2];
    pts.push(mid);if(step.edge===trace.cut)cutPoint=mid;
    if(step.to!==b.sea){
      const c=b.faces[step.to].center;
      pts.push([c[0],c[1]+15]);
    }else{
      const c=b.faces[step.from].center,dx=mid[0]-c[0],dy=mid[1]-c[1],len=Math.hypot(dx,dy);
      pts.push([mid[0]+19*dx/len,mid[1]+19*dy/len]);
    }
  }
  const route=pts.map(p=>p.join(',')).join(' '), ink='#234c77';
  g.append(el('polyline',{points:route,fill:'none',stroke:'#fff8df','stroke-width':5.2,'stroke-linejoin':'round'}),
    el('polyline',{points:route,fill:'none',stroke:ink,'stroke-width':2.4,'stroke-dasharray':'4 2','stroke-linejoin':'round'}),
    el('circle',{cx:pts[0][0],cy:pts[0][1],r:3.2,fill:ink,stroke:'#fff8df','stroke-width':1}));
  const tip=pts.at(-1),tail=pts.at(-2),angle=Math.atan2(tip[1]-tail[1],tip[0]-tail[0])*180/Math.PI;
  g.append(el('path',{d:'M-5 -3.6L2 0L-5 3.6Z',transform:'translate('+tip.join(' ')+') rotate('+angle+')',fill:ink}));
  if(cutPoint){
    const cross=el('g',{transform:'translate('+cutPoint.join(' ')+')','data-cut':trace.cut});
    cross.append(el('circle',{r:6.5,fill:'#aa4332',stroke:'#fff7dc','stroke-width':1.2}),el('path',{d:'M-2.8 -2.8l5.6 5.6m0-5.6l-5.6 5.6',stroke:'#fff7dc','stroke-width':1.6}));
    g.append(cross);
  }
  svg.append(g);
}

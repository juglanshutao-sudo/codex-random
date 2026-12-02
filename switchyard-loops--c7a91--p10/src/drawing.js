import {bendDescription, portName, tileName} from './engine.js';
const point = [[.5,0],[1,.5],[.5,1],[0,.5]], inward = [[0,1],[-1,0],[0,-1],[1,0]];
const lock = '<path d="M-3.3 -.7v-2.2a3.3 3.3 0 0 1 6.6 0v2.2m-7 0h7.4v6.2h-7.4z" fill="none" stroke="#c2c7a2" stroke-width="1.45" stroke-linejoin="round"/>';
const iconPaths = {
  stack:'m3 8 9-5 9 5-9 5z M3 12l9 5 9-5 M3 16l9 5 9-5',
  book:'M12 6q-5-3-9-1v13q6-2 9 1 3-3 9-1V5q-5-2-9 1v13',
  flag:'M5 21V3m0 1c4-3 7 3 13 0v9c-6 3-9-3-13 0',
  lock:'M7 10V7a5 5 0 0 1 10 0v3 M5 10h14v11H5z M12 14v3',
  bulb:'M9 17c0-3-4-4-4-9a7 7 0 0 1 14 0c0 5-4 6-4 9z M9 21h6',
  undo:'m8 4-5 5 5 5 M4 9h10a6 6 0 0 1 0 12',
  route:'M5 6a2 2 0 1 0 0 .1 M7 6h7a4 4 0 0 1 0 8h-4a3 3 0 0 0 0 6h6 M19 20a2 2 0 1 0 0 .1',
  reset:'M3 6v6h6 M4 11a8 8 0 1 1 1 7',
  link:'m9 15 6-6 M8 10l-3 3a4 4 0 0 0 6 6l3-3 M16 14l3-3a4 4 0 0 0-6-6l-3 3',
  close:'m5 5 14 14 M19 5 5 19',check:'m3 12 6 6L21 5',next:'m8 4 8 8-8 8'
};
export const icon = name => '<svg class="icon" aria-hidden="true" viewBox="0 0 24 24"><path d="'+iconPaths[name]+'" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
export function chartGeometry(n) {
  const unit=315/n, base=42.5;
  const cell = id => [base+(id%n)*unit,base+Math.floor(id/n)*unit];
  function joint(id, side) {
    const [x,y]=cell(id);
    return [x+point[side][0]*unit,y+point[side][1]*unit];
  }
  function arc([tile,from,to]) {
    const a=joint(tile,from), b=joint(tile,to);
    const control=(p,s)=>p.map((v,i)=>v+.2761424*unit*inward[s][i]);
    return 'M'+a+'C'+control(a,from)+' '+control(b,to)+' '+b;
  }
  return {unit,cell,joint,arc};
}
export function drawBoard(svg, level, state, selected, hint, disabled) {
  const n=level.n, {unit,cell,joint,arc}=chartGeometry(n);
  const tiles = Array.from({length:n*n},(_,i)=>{
    const [x,y]=cell(i),fixed=level.fixed.includes(i);
    const mark = fixed ? lock : '<circle r="2.1" fill="none" stroke="#779183" stroke-width=".9"/>';
    return '<g class="tile '+(fixed?'fixed ':'')+(i===hint?'hinted':'')+'" role="button" aria-disabled="'+(fixed||disabled)+'" tabindex="'+(fixed||disabled?-1:0)+'" data-tile="'+i+'" aria-label="'+(fixed?'Fixed':'Flip')+' tile '+tileName(i,n)+', '+bendDescription(state.mask,i)+'"><rect class="tile-face" x="'+x+'" y="'+y+'" width="'+unit+'" height="'+unit+'"/><g transform="translate('+(x+unit/2)+' '+(y+unit/2)+')">'+mark+'</g></g>';
  }).join('');
  const current=state.paths.find(p=>p.start===selected||p.end===selected);
  const goal = level.pairs.find(p=>p.includes(selected)).find(p=>p!==selected);
  function ribbon(arcs,kind) {
    const d = arcs.map(arc).join(' '), color=kind==='route'?'#d5ee8d':kind==='ring'?'#ffa98b':'#a3bfa9';
    const weight=kind==='plain'?6.8:9.5;
    return '<g fill="none" stroke-linecap="butt" stroke-linejoin="round"><path d="'+d+'" stroke="#173b34" stroke-width="'+(weight+3)+'"/><path d="'+d+'" stroke="'+color+'" stroke-width="'+weight+'"/><path d="'+d+'" stroke="#26483b" opacity=".52" stroke-width="1.1" '+(kind==='ring'?'stroke-dasharray="2 4"':'')+'/></g>';
  }
  const lines=state.paths.filter(p=>p!==current).map(p=>ribbon(p.arcs,'plain')).join('')+state.loops.map(p=>ribbon(p,'ring')).join('')+ribbon(current.arcs,'route');
  const ports=level.b.outer.map((h,id)=>{
    const side=h&3,a=joint(h>>2,side),edge=a.map((v,i)=>v-inward[side][i]*18), p=a.map((v,i)=>v-inward[side][i]*24);
    const active=id===current.start||id===current.end;
    return '<g class="port '+(active?'active ':id===goal?'goal ':'')+'" data-port="'+id+'" role="button" tabindex="0" aria-pressed="'+(id===selected)+'" aria-label="Trace port '+portName(id)+'"><path d="M'+a+'L'+edge+'" stroke="'+(active?'#d5ee8d':'#a3bfa9')+'" stroke-width="'+(active?6:3)+'"/><circle cx="'+p[0]+'" cy="'+p[1]+'" r="17" fill="transparent"/><circle class="disc" cx="'+p[0]+'" cy="'+p[1]+'" r="10"/><text text-anchor="middle" x="'+p[0]+'" y="'+(p[1]+4)+'">'+portName(id)+'</text></g>';
  }).join('');
  svg.setAttribute('viewBox','0 0 400 400');
  svg.innerHTML='<defs><pattern id="fixedFill" patternUnits="userSpaceOnUse" width="8" height="8"><rect width="8" height="8" fill="#29483e"/><path d="m-1 1 2-2m-1 9 8-8m-1 9 2-2" stroke="#526950" opacity=".45" stroke-width=".8"/></pattern></defs>'+tiles+'<g pointer-events="none">'+lines+'</g>'+ports;
  return {current,goal};
}

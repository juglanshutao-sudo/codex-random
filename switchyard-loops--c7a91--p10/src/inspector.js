import {itinerary, portName, sides, tileName} from './engine.js';
import {chartGeometry} from './drawing.js';

function diagram(level, state, geometry, arcs, stops, step, loop) {
  const {cell, unit, arc} = geometry;
  const [tile] = arcs[step];
  const grid = Array.from({length:level.n**2}, (_,i)=>{
    const [x,y]=cell(i);
    return '<rect x="'+x+'" y="'+y+'" width="'+unit+'" height="'+unit+'" fill="'+(tile===i?'#496b53':'#234940')+'" stroke="#688373" stroke-width="1"/>';
  }).join('');
  const all = [...state.paths.map(p=>p.arcs), ...state.loops].flatMap(component=>component.map(arc)).join(' ');
  const track = arcs.map(arc).join(' ');
  const ports = stops.map(port=>{
    const h=level.b.outer[port],side=h%4, [x,y]=geometry.joint(h>>2,side);
    const dx=[0,19,0,-19][side],dy=[-19,0,19,0][side];
    return '<path d="M'+x+' '+y+'l'+dx+' '+dy+'" stroke="#d5ee8d" stroke-width="4"/><circle cx="'+(x+dx)+'" cy="'+(y+dy)+'" r="12" fill="#d5ee8d"/><text x="'+(x+dx)+'" y="'+(y+dy+4.5)+'" text-anchor="middle" fill="#213b31" font-family="monospace" font-size="14" font-weight="bold">'+portName(port)+'</text>';
  }).join('');
  return '<defs><marker id="travel-arrow" viewBox="0 0 12 12" refX="10" refY="6" markerWidth="20" markerHeight="20" markerUnits="userSpaceOnUse" orient="auto"><path d="M1 1 11 6 1 11z" fill="#fff9dd"/></marker></defs>'+grid+'<g fill="none"><path d="'+all+'" stroke="#819b89" opacity=".52" stroke-width="4"/><path d="'+track+'" stroke="'+(loop?'#ffa98b':'#d5ee8d')+'" stroke-width="10"/><path d="'+arc(arcs[step])+'" stroke="#fff9dd" stroke-width="5" marker-end="url(#travel-arrow)"/></g>'+ports;
}

export function openTraceLog(body, show, level, state, selected) {
  const current = state.paths.find(p=>p.start===selected || p.end===selected);
  const components = [current.arcs,...state.loops];
  const geometry = chartGeometry(level.n);
  let component=0, reversed=current.end===selected, step=0;
  show('<h2>Trace log</h2><div class="trace-fields"><label for="trace-source">Inspect</label><select id="trace-source"><option value="0"></option>'+state.loops.map((_,i)=>'<option value="'+(i+1)+'">Closed loop '+(i+1)+'</option>').join('')+'</select><button id="trace-reverse">⇄ Reverse</button></div><div class="travel"><svg viewBox="0 0 400 400" id="travel-map" aria-hidden="true"></svg><div class="travel-caption" id="travel-caption" aria-live="polite"></div></div><h3 class="itinerary-title">Bends in travel order</h3><ol id="travel-stops"></ol><div class="dialog-actions travel-controls"><button id="travel-back">← Previous</button><button id="travel-next">Next bend →</button></div>');
  const get=id=>body.querySelector('#'+id);
  const option=get('trace-source').options[0];
  function paint(){
    const loop=component!==0, arcs=itinerary(components[component],reversed);
    const endpoints=reversed?[current.end,current.start]:[current.start,current.end];
    const [tile,from,to]=arcs[step];
    const target=level.pairs.find(p=>p.includes(endpoints[0])).find(p=>p!==endpoints[0]);
    option.textContent='Port '+(loop?portName(selected):portName(endpoints[0]))+' → '+(loop?portName(current.start===selected?current.end:current.start):portName(endpoints[1]));
    get('travel-map').innerHTML=diagram(level,state,geometry,arcs,loop?[]:endpoints,step,loop);
    const terminal=loop?'Returns to its starting junction.':'Arrives at '+portName(endpoints[1])+'. Required port '+portName(target)+'.';
    get('travel-caption').innerHTML='<span>Bend '+(step+1)+' of '+arcs.length+'</span><strong>Tile '+tileName(tile,level.n)+'</strong><p>Enter '+sides[from]+'.<br>Leave '+sides[to]+'.</p><small>'+terminal+'</small>';
    get('travel-stops').innerHTML=arcs.map(([id,a,b],i)=>'<li><button data-stop="'+i+'" aria-current="'+(step===i?'step':'false')+'" aria-label="Bend '+(i+1)+', tile '+tileName(id,level.n)+', enter '+sides[a]+', leave '+sides[b]+'">'+tileName(id,level.n)+'</button></li>').join('');
    get('travel-back').disabled=step===0;
    get('travel-next').disabled=step===arcs.length-1;
  }
  get('trace-source').onchange=e=>{component=Number(e.target.value);step=0;reversed=component===0 && current.end===selected;paint();};
  get('trace-reverse').onclick=()=>{reversed=!reversed;step=0;paint();};
  get('travel-back').onclick=()=>{if(step>0)step--;paint();};
  get('travel-next').onclick=()=>{if(step+1<components[component].length)step++;paint();};
  get('travel-stops').onclick=e=>{
    const button=e.target.closest('button[data-stop]');
    if(!button)return;
    step=Number(button.dataset.stop);paint();
    get('travel-stops').querySelector('[aria-current="step"]').focus({preventScroll:true});
  };
  paint();
}

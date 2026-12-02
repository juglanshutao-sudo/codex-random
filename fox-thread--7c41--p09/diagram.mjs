import {letter, symbols} from './engine.mjs';
const tints=['#ff8e72','#82c8df','#f3c365'];
const ink=['#a74432','#316980','#866318'];
const r0=45,r1=140;
export function diagram(model,values,{paper=false}={}) {
  const {word,strands,segments}=model;
  const colour=a=>values[a]<0 ? (paper?'#5f685e':'#c7d3bd') : (paper?ink:tints)[values[a]];
  const bg=paper?'#ffffff':'#153e36';
  const n=word.length,step=2*Math.PI/n;
  const pos=(row,lane)=>{
    const r=r0+lane*(r1-r0)/(strands-1), angle=row*step-Math.PI/2-step/2;
    return [180+r*Math.cos(angle),180+r*Math.sin(angle)];
  };
  const at=(s,t)=>pos(s.row+t,s.lane+(s.to-s.lane)*(1-Math.cos(t*Math.PI))/2);
  const fmt=p=>p.map(x=>x.toFixed(2)).join(' ');
  function path(s,from,to){
    const divisions=Math.ceil((to-from)*48);
    return Array.from({length:divisions+1},(_,i)=>(i?'L':'M')+fmt(at(s,from+(to-from)*i/divisions))).join(' ');
  }
  const width=strands===4?7:9;
  function thread(s,from,to,id) {
    const d=path(s,from,to), c=colour(id);
    const spine=values[id]<0
      ? '<path class="empty-core" d="'+d+'" stroke="'+bg+'" stroke-width="'+(width-3.3)+'"/>'
      : '<path d="'+d+'" stroke="'+bg+'" stroke-opacity=".48" stroke-width="1.1" stroke-dasharray="2.7 3.1"/>';
    return '<g class="thread" data-arc="'+id+'">'+(s.kind==='over'?'<path d="'+path(s,.28,.72)+'" stroke="'+bg+'" stroke-width="'+(width+7)+'"/>':'')+'<path d="'+d+'" stroke="'+c+'" stroke-width="'+width+'"/>'+spine+'<path class="hit" d="'+d+'" stroke="transparent" stroke-width="'+(width+7)+'"/></g>';
  }
  let curves='';
  // All underpasses are gapped around t=0.5; bridges sit above every route.
  for(const s of segments) {
    if(s.kind==='under'){
      curves+=thread(s,0,.495,s.a)+thread(s,.505,1,s.b);
    }else if(s.kind==='plain') curves+=thread(s,0,1,s.a);
  }
  for(const s of segments.filter(s=>s.kind==='over')) curves+=thread(s,0,1,s.a);

  const guide=paper?'#c6c8bb':'#4d7062';
  let ticks='',leaders='';
  for(let k=0;k<72;k++) {
    const a=k*Math.PI/36, rad=k%6===0?159:162;
    ticks+='<path d="M'+fmt([180+rad*Math.cos(a),180+rad*Math.sin(a)])+'L'+fmt([180+166*Math.cos(a),180+166*Math.sin(a)])+'"/>';
  }
  model.word.forEach((g,row)=>{
    const angle=(row+.5)*step-Math.PI/2-step/2;
    const mid=pos(row+.5,Math.abs(g)-.5);
    // lane pair is (|g|-1, |g|); its midpoint is |g|-0.5.
    const x=180+155*Math.cos(angle),y=180+155*Math.sin(angle);
    leaders+='<path d="M'+fmt(mid)+'L'+fmt([x,y])+'" stroke="'+guide+'" stroke-dasharray="1 4"/><g class="cross-number"><circle cx="'+x+'" cy="'+y+'" r="9" fill="'+bg+'" stroke="'+guide+'" stroke-width=".7"/><text x="'+x+'" y="'+y+'" dy=".34em" font-size="13" font-weight="bold" font-family="sans-serif" text-anchor="middle" fill="'+(paper?'#334a3c':'#f2f5de')+'">'+(row+1)+'</text></g>';
  });
  const points=[];
  const distance=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
  for(let id=0;id<model.count;id++) {
    const candidates=segments.filter(s=>s.a===id).map(s=>at(s,0));
    const score=p=>.45*distance(p,[180,180])+Math.min(95,...points.map(q=>distance(p,q)));
    points.push(candidates.sort((a,b)=>score(b)-score(a))[0]);
  }
  const labels=points.map(([x,y],id)=>{
    const marker=values[id]<0?'':symbols[values[id]];
    return '<g class="tag" data-arc="'+id+'" aria-hidden="true"><circle cx="'+x+'" cy="'+y+'" r="10" fill="'+bg+'" stroke="'+colour(id)+'" stroke-width="1.6"/><text x="'+x+'" y="'+(y+3.7)+'" font-size="11" fill="'+(paper?'#182f27':'#fff7e2')+'" font-family="sans-serif" font-weight="bold" text-anchor="middle">'+letter(id)+'</text>'+(!marker?'':'<text x="'+(x+11)+'" y="'+(y-8)+'" fill="'+colour(id)+'" stroke="'+bg+'" stroke-width="2" paint-order="stroke" font-size="9">'+marker+'</text>')+'</g>';
  }).join('');
  return '<svg class="knot" viewBox="0 0 360 360" role="img" aria-label="Closed braid with '+model.count+' lettered arcs and '+n+' numbered crossings"><g fill="none" stroke="'+guide+'" opacity=".65" stroke-width=".7"><circle cx="180" cy="180" r="145" stroke-dasharray="1 4"/><circle cx="180" cy="180" r="52" stroke-dasharray="1 4"/>'+ticks+'<path d="M174 180h12m-6 -6v12"/></g>'+leaders+'<g fill="none" stroke-linejoin="round" stroke-linecap="round">'+curves+'</g>'+labels+'</svg>';
}

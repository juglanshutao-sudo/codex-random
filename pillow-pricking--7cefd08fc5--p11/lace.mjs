export const palette = ['#ab482d','#837045','#445e8d','#677e51','#ac781e','#29746a','#864c70','#54697b'];
const number = value => Math.round(value * 1000) / 1000;
export function esc(value) {
  return String(value).replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'})[char]);
}
export function move(order, op) {
  const [a,b,c,d] = order;
  if(op === 'C') return [a,c,b,d];
  if(op === 'T') return [b,a,d,c];
  throw Error('Unknown move ' + op);
}
const lanes = [-1.5,-0.54,0.54,1.5];
export function compile(pattern) {
  if (!pattern || pattern.version !== 1 || typeof pattern.name !== 'string' || !pattern.name.trim() || pattern.name.length > 80) throw Error('Use version 1 and a title of 1–80 characters.');
  if (!Array.isArray(pattern.pairs) || pattern.pairs.length < 2 || pattern.pairs.length > 16) throw Error('Set up 2–16 starting pairs.');
  if (!Array.isArray(pattern.sites) || !pattern.sites.length || pattern.sites.length > 96) throw Error('Set up 1–96 working sites.');
  const usedIds = new Set(), live = new Map(), paths = new Map(), pins = [], steps = [], over = [];
  function check(obj, source) {
    if (!obj || typeof obj.id !== 'string' || !/^[A-Za-z][A-Za-z0-9_-]{0,14}$/.test(obj.id) || usedIds.has(obj.id)) throw Error(source + ' needs a unique letter-led ID (up to 15 characters).');
    usedIds.add(obj.id);
    if (![obj.x,obj.y].every(Number.isFinite) || obj.x<0 || obj.x>100 || obj.y<0 || obj.y>160) throw Error(source+' ('+obj.id+'): pin coordinates must lie in 0–100 × 0–160 mm.');
    if (pins.some(pin => Math.hypot(pin.x-obj.x,pin.y-obj.y)<1)) throw Error(source+' ('+obj.id+'): pins need at least 1 mm of clearance.');
  }
  function add(thread, site, points) {
    const route = paths.get(thread), from = route.end;
    const line = [from,...points];
    route.pieces.push({site,line});
    route.end = points.at(-1);
    return line;
  }
  pattern.pairs.forEach((pair,index) => {
    check(pair,'Hang '+(index+1));
    if (!Array.isArray(pair.threads) || pair.threads.length!==2) throw Error('Hang '+pair.id+': name two threads.');
    pair.threads.forEach((thread,k) => {
      if(typeof thread!=='string' || !thread.trim() || thread.length>32 || paths.has(thread)) throw Error('Hang '+pair.id+': thread names must be unique, 1–32 characters.');
      paths.set(thread,{color:palette[(index*2+k)%palette.length],start:pair.id,end:[pair.x,pair.y],pieces:[]});
      add(thread,0,[[pair.x+(k?0.42:-0.42),pair.y+0.7]]);
    });
    live.set(pair.id,{threads:pair.threads,y:pair.y});
    pins.push({...pair,label:'H'+(index+1)});
  });
  pattern.sites.forEach((s,i) => {
    const n=i+1, tag='Step '+n;
    check(s,tag);
    if(!['C','T','CT','CTC'].includes(s.stitch) || !['left','right','middle'].includes(s.pin)) throw Error(tag+' ('+s.id+'): use C, T, CT or CTC and a left, middle or right pin.');
    if(!Array.isArray(s.in) || s.in.length!==2 || s.in[0]===s.in[1]) throw Error(tag+' ('+s.id+'): select two distinct live pair outlets.');
    for(const port of s.in) {
      if(!live.has(port)) throw Error(tag+' ('+s.id+'): '+String(port)+' is missing, already used or comes later.');
      if(live.get(port).y>s.y) throw Error(tag+' ('+s.id+'): an incoming pair starts below its destination.');
    }
    let order=s.in.flatMap(port => live.get(port).threads);
    const before=[...order], history=[before], cx=s.x+(s.pin==='left'?2.6:s.pin==='right'?-2.6:0);
    s.in.forEach(port=>live.delete(port));
    const top=s.y-3.2, stride=2.8/s.stitch.length;
    order.forEach((thread,j)=>add(thread,n,[[cx+lanes[j],top]]));
    [...s.stitch].forEach((op,k)=>{
      const next=move(order,op);
      order.forEach((thread,j)=>{
        const dest=next.indexOf(thread), line=add(thread,n,[[cx+lanes[dest],top+(k+1)*stride]]);
        if(op==='C'? j===1 : j===1||j===3) over.push({thread,site:n,line});
      });
      order=next;
      history.push([...order]);
    });
    order.forEach((thread,j)=>{
      const side=s.pin==='right'?1:-1, turning=s.pin==='right'?j>=2:s.pin==='left'&&j<2;
      if(turning){
        const radius=(s.pin==='right'?j===3:j===0)?1.04:0.38;
        add(thread,n,[[s.x,s.y-radius],[s.x+side*radius,s.y],[s.x,s.y+radius],[cx+lanes[j],s.y+1.7]]);
      } else add(thread,n,[[cx+lanes[j],s.y+1.7]]);
    });
    live.set(s.id+'.L',{threads:order.slice(0,2),y:s.y});
    live.set(s.id+'.R',{threads:order.slice(2,4),y:s.y});
    steps.push({id:s.id,n,before,after:order,history,inputs:[...s.in]});
    pins.push({x:s.x,y:s.y,label:String(n),id:s.id});
  });
  const xs=pins.map(p=>p.x), ys=pins.map(p=>p.y), ymin=Math.min(...ys), ymax=Math.max(...ys)+7;
  const minx=Math.min(...xs), maxx=Math.max(...xs);
  const tails=[...live].sort((a,b)=>paths.get(a[1].threads[0]).end[0]-paths.get(b[1].threads[0]).end[0]);
  tails.forEach(([out,pair],i)=>{
    const x=minx+(maxx-minx)*i/(tails.length-1);
    pair.threads.forEach((thread,j)=>{
      add(thread,steps.length+1,[[x+(j?0.44:-0.44),ymax]]);
      paths.get(thread).out=out;
    });
  });
  return {paths,pins,steps,over,live,box:[minx-5,ymin-3,maxx-minx+10,ymax-ymin+6]};
}
export function dline(line) {
  return line.map(([x,y],i)=>(i?'L':'M')+number(x)+' '+number(y)).join(' ');
}
export function pricking(pattern) {
  const {pins}=compile(pattern);
  const left=14,top=25,w=150,h=Math.max(78,...pins.map(p=>p.y+top+15));
  const labels=[], occupied=[];
  function blocked(b) {
    return pins.some(p=>p.x>=b.x-.6 && p.x<=b.x+b.w+.6 && p.y>=b.y-.6 && p.y<=b.y+b.h+.6) ||
      occupied.some(a=>a.x < b.x+b.w+.25 && a.x+a.w > b.x-.25 && a.y < b.y+b.h+.25 && a.y+a.h>b.y-.25);
  }
  for(const p of pins){
    const width=p.label.length*1.55;
    let best;
    for(let r=1.6;r<40 && !best;r+=1.3){
      for(const [dx,dy] of [[1,-1],[1,1],[-1,-1],[-1,1],[0,-1],[0,1],[1,0],[-1,0]]){
        const x=p.x+dx*r-(dx<0?width:dx===0?width/2:0), y=p.y+dy*r-1.1;
        const b={x,y,w:width,h:2.25};
        if(x>-left+2 && x+width<w-left-2 && y>-top+14 && y+b.h<h-top-3 && !blocked(b)){best=b;break;}
      }
    }
    if(!best) throw Error('Labels are too dense near pin '+p.label+'. Space the pins farther apart.');
    occupied.push(best);
    const nearX=Math.max(best.x,Math.min(p.x,best.x+width)),nearY=Math.max(best.y,Math.min(p.y,best.y+best.h));
    labels.push('<path d="M'+p.x+' '+p.y+'L'+number(nearX)+' '+number(nearY)+'" stroke="#999" stroke-width=".15"/><text x="'+number(best.x)+'" y="'+number(best.y+1.94)+'" font-size="2.4">'+p.label+'</text>');
  }
  const holes=pins.map(p=>'<circle data-pin="'+esc(p.id)+'" cx="'+p.x+'" cy="'+p.y+'" r=".29"/>').join('');
  return '<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'mm" height="'+h+'mm" viewBox="0 0 '+w+' '+h+'"><title>'+esc(pattern.name)+' — pricking</title><rect width="100%" height="100%" fill="white"/><g fill="#171717" font-family="sans-serif"><text x="5" y="7" font-size="3.8">'+esc(Array.from(pattern.name).slice(0,42).join(''))+'</text><text x="5" y="12" font-size="2.65">Prick the dots · H = hang a pair · numbers = work order · print at 100%</text><path data-calibration-mm="20" d="M119 9v3m0-1.5h20m0-1.5v3" fill="none" stroke="#171717" stroke-width=".3"/><text x="124" y="7.5" font-size="2.5">20 mm</text><g transform="translate('+left+' '+top+')">'+labels.join('')+holes+'</g></g></svg>';
}

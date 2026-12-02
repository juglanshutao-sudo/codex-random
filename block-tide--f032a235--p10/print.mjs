import {MOTIFS, PALETTES, record} from './core.mjs';
const mark=(x,y)=>'<path d="M'+(x-5)+' '+y+'h10M'+x+' '+(y-5)+'v10" fill="none" stroke="currentColor" stroke-width=".8"/>';
export const FRAME={x:38,y:31,w:596,h:345,width:672,height:440};
export const number=t=>String(t).padStart(4,'0');
export const plateID=p=>String(MOTIFS.indexOf(p.motif)+1).padStart(2,'0');
export function inkAt(x,y,p) {
  const a=(x+.5)/p.w,b=(y+.5)/p.h;
  if(p.motif===MOTIFS[0]) return Math.hypot((a-.67)*1.49,b-.32)<.166 || (a*.93+b>.935 && a*.93+b<1.105 && a<.65) ? 2 : 1;
  if(p.motif===MOTIFS[1]) return Math.sin(a*8.3+2*b)>.79 || b>.68 ? 2 : 1;
  return Math.hypot((a-.5)*1.55,b-.52)<.235 ? 2 : 1;
}
export function shapes(p) {
  const paths=['','',''];
  for(let y=0;y<p.h;y++) for(let x=0;x<p.w;){
    if(!p.bits[y*p.w+x]){x++;continue;}
    const start=x,ink=inkAt(x,y,p);
    while(++x<p.w && p.bits[y*p.w+x] && inkAt(x,y,p)===ink) {}
    paths[ink]+='M'+start+' '+y+'h'+(x-start)+'v1h-'+(x-start)+'z';
  }
  return paths;
}
export function artwork(p,thumbnail=false,save=false){
  const {x,y,w,h,width,height}=FRAME, palette=PALETTES[p.ink], paths=shapes(p);
  const edition=plateID(p), title=p.motif;
  const field='<svg data-field="" x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" viewBox="0 0 '+p.w+' '+p.h+'" preserveAspectRatio="none" shape-rendering="crispEdges"><rect width="100%" height="100%" fill="'+palette[0]+'"/><path d="'+paths[1]+'" fill="'+palette[1]+'"/><path d="'+paths[2]+'" fill="'+palette[2]+'"/></svg>';
  if(thumbnail) return '<svg aria-hidden="true" viewBox="108 51 451 306" preserveAspectRatio="xMidYMid meet"><rect x="108" y="51" width="451" height="306" fill="'+palette[0]+'"/>'+field+'</svg>';
  const col=palette[1];
  const meta=save?'<metadata id="block-tide-session">'+JSON.stringify(record(p))+'</metadata>':'';
  return '<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="'+title+', generation '+p.t+'" viewBox="0 0 '+width+' '+height+'" style="color:'+col+'" width="'+width+'" height="'+height+'"><title>'+title+' — Block Tide</title>'+meta+
    '<rect width="100%" height="100%" fill="'+palette[0]+'"/>'+field+
    [[x,y],[x+w,y],[x,y+h],[x+w,y+h]].map(([a,b])=>mark(a,b)).join('')+
    '<g fill="'+col+'" font-family="monospace" font-size="8" letter-spacing="1.2"><text x="'+x+'" y="21">BT / '+edition+'</text><text text-anchor="end" x="'+(width-x)+'" y="21">OFFSET '+((p.phase+p.t)%2?'B':'A')+'</text></g>'+
    '<path d="M38 391H634" stroke="'+col+'" stroke-width=".6"/><text x="38" y="417" fill="'+col+'" font-family="Georgia,serif" font-size="20" font-style="italic">'+title+'</text>'+
    '<g fill="'+col+'" font-family="monospace" font-size="9"><text x="634" y="408" text-anchor="end">IMP. '+number(p.t)+'</text><text x="634" y="420" text-anchor="end">'+p.w+' × '+p.h+' / S'+number(p.seed)+'</text></g></svg>';
}

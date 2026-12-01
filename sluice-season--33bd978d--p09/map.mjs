import {routes} from './engine.mjs';
const villages=[[592,77],[686,174],[588,275],[395,333]];
const channels=[
'M 144,199 C 191,204 202,162 252,166 S 319,140 345,139 S 410,162 450,122 S 519,79 592,77',
'M 144,199 C 190,206 224,187 266,198 S 334,223 380,193 S 467,184 510,164 S 605,194 686,174',
'M 144,199 C 184,212 196,231 258,226 S 333,245 371,242 S 419,225 464,251 S 552,282 588,275',
'M 144,199 C 167,233 206,232 211,254 S 253,269 249,297 S 300,330 327,319 S 373,327 395,333'];
const range=(n,fn)=>Array.from({length:n},(_,i)=>fn(i)).join('');
function hill(x,y,w,h) {
  return '<g transform="translate('+x+' '+y+') scale('+w/100+' '+h/65+')">'+
    '<path d="M-54 3 Q-40 -12 -26 -30 L-19 -27 -5 -52 1 -50 9 -65 21 -40 28 -43 Q42 -12 54 1 Q25 -10 0 -1 Q-21 -10 -54 3Z" fill="#c2c8a3" stroke="#78886f" stroke-width="1.4"/>'+
    '<path d="M9 -64l-8 29 -9 11m18-5l4-19M-5-50l-2 17 -10 11m46-20l-6 20 4 10M-25-28l-9 18" fill="none" stroke="#72866f" stroke-width="1.5"/>'+
    range(11,i=>'<path d="M'+(-35+i*7)+' '+(-9-(i%4)*2)+'l-7 5" stroke="#83947a" fill="none"/>')+'</g>';
}
function trees(x,y,n){
  return range(n,i=>{
    const xx=x+(i%5)*9+Math.sin(i*3)*5,yy=y+Math.floor(i/5)*8+(i%3)*3;
    return '<g transform="translate('+xx+' '+yy+')"><path d="M0 0v-12" stroke="#5e715d"/><path d="M-4 -3l4-9 4 9z" fill="#829575" stroke="#60765f" stroke-width=".8"/></g>';
  });
}
function fields(x,y,angle){
  return '<g transform="translate('+x+' '+y+') rotate('+angle+')">'+range(7,i=>'<path d="M'+(i*2)+' '+(i*4)+' q25 -10 65 0 l10 -2" stroke="'+(i%2?'#9caa83':'#b2b793')+'" stroke-width="1.7" fill="none"/>')+'</g>';
}
function homes(x,y){
  return '<g transform="translate('+x+' '+y+')">'+range(4,i=>{
    const dx=[0,18,28,11][i],dy=[0,-4,7,11][i];
    return '<g transform="translate('+dx+' '+dy+')"><path d="M0 0v7l10 3V2" fill="#eee2bb" stroke="#8b8269"/><path d="M-2 0l5-6 7 2 3 6z" fill="#957d66" stroke="#726955" stroke-width=".8"/></g>';
  })+'</g>';
}
const terrain='<defs><pattern id="paper" width="9" height="7" patternUnits="userSpaceOnUse"><path d="M0 1h1m4 4h1" stroke="#9c9980" opacity=".28" stroke-width=".8"/></pattern><pattern id="water" width="23" height="12" patternUnits="userSpaceOnUse"><rect width="23" height="12" fill="#71a99a"/><path d="M1 7q6-2 11 0m4-5h5" fill="none" stroke="#b8d0b9" stroke-width="1"/></pattern></defs>'+
'<rect width="800" height="400" fill="#dedfc3"/>'+
range(15,i=>'<path d="M-40 '+(37+i*9)+' C55 '+(-12+i*6)+' 110 '+(108+i*7)+' 167 '+(39+i*6)+' S 247 '+(-20+i*5)+' 322 '+(38+i*4)+' S 421 '+(95+i*4)+' 494 '+(18+i*3)+'" fill="none" stroke="#aeb79a" stroke-width=".9" opacity=".62"/>')+
range(16,i=>'<path d="M373 '+(377+i*6)+' Q438 '+(298+i*6)+' 503 '+(337+i*5)+' T 664 '+(298+i*4)+' T 841 '+(268+i*7)+'" fill="none" stroke="#aeb79a" stroke-width=".95"/>')+
range(10,i=>'<path d="M-20 '+(280+i*7)+' Q35 '+(233+i*6)+' 91 '+(280+i*7)+' T 194 '+(294+i*6)+'" fill="none" stroke="#abb398" stroke-width="1"/>')+
hill(36,76,91,66)+hill(178,51,85,61)+hill(98,81,114,77)+hill(255,59,75,49)+hill(486,18,81,53)+
hill(753,46,88,65)+hill(683,41,65,47)+hill(69,359,90,59)+hill(29,362,65,44)+
fields(511,57,-13)+fields(680,118,-6)+fields(485,294,12)+fields(357,346,5)+fields(630,286,-13)+
trees(261,108,12)+trees(379,73,14)+trees(433,204,10)+trees(285,259,12)+trees(141,283,16)+trees(623,232,11)+trees(686,324,16)+
'<path d="M-5 174 Q32 158 46 167 C75 185 77 145 105 147 S126 177 151 186 Q177 197 151 211 C125 220 132 243 98 235 S74 226 49 236 Q21 244 -6 232Z" fill="url(#water)" stroke="#689586" stroke-width="3"/>'+
'<rect width="800" height="400" fill="url(#paper)" pointer-events="none"/>';
export function drawMap(s,selected){
  const lines=channels.map((d,g)=>{
    const active=g===selected;
    return '<path d="'+d+'" fill="none" stroke="'+(active?'#436e62':'#7d9c8b')+'" stroke-width="'+(active?11:8)+'"/><path id="line'+g+'" d="'+d+'" fill="none" stroke="'+(active?'#92c6b8':'#b2ccaf')+'" stroke-width="'+(active?7:4)+'"/>';
  }).join('');
  const houses=villages.map(([x,y])=>homes(x-21,y-22)).join('');
  const packets=s.queue.map(p=>{
    const frac=(routes[p.to].delay-(p.due-s.day))/routes[p.to].delay;
    return '<g class="packet" data-g="'+p.to+'" data-pos="'+Math.max(.1,Math.min(.87,frac))+'"><circle r="11" fill="#2a625a" stroke="#faf3d7" stroke-width="2"/><text y="4" text-anchor="middle" fill="white" font-size="12" font-weight="bold">'+p.amount+'</text></g>';
  }).join('');
  const pins=villages.map(([x,y],g)=>'<button class="pin '+(g===selected?'sel':'')+'" data-g="'+g+'" aria-pressed="'+(g===selected)+'" aria-label="'+routes[g].name+'，水塘 '+s.stock[g]+' 格，渠程 '+routes[g].delay+' 日" style="left:'+x/8+'%;top:'+y/4+'%"><i>'+routes[g].code+'</i><strong>'+routes[g].name+'</strong><small>'+s.stock[g]+' / 5</small></button>').join('');
  return '<svg viewBox="0 0 800 400" preserveAspectRatio="none" aria-hidden="true">'+terrain+lines+houses+packets+'<g transform="translate(744 49)" fill="#4d6756"><path d="M0 0l-5 19 5-4 5 4z"/><text y="-5" text-anchor="middle" font-size="12">北</text></g></svg>'+pins+'<span class="lake">青洄库</span>';
}
export function placePackets(root){
  root.querySelectorAll('.packet').forEach(el=>{
    const path=root.querySelector('#line'+el.dataset.g);
    const pt=path.getPointAtLength(path.getTotalLength()*Number(el.dataset.pos));
    el.setAttribute('transform','translate('+pt.x+' '+pt.y+')');
  });
}

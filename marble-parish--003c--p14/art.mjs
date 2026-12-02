import {occupied} from './engine.mjs';
const cell=52;
function geometry(b) {
  const at=new Set(b.holes.map(h=>h.x+','+h.y));
  const face=[],edge=[];
  for(const {x,y} of b.holes) {
    const a=x*cell,c=y*cell,z=cell;
    face.push(`M${a} ${c}h${z}v${z}h-${z}z`);
    for(const [dx,dy,l] of [[0,-1,`M${a} ${c}h${z}`],[1,0,`M${a+z} ${c}v${z}`],[0,1,`M${a} ${c+z}h${z}`],[-1,0,`M${a} ${c}v${z}`]]) if(!at.has((x+dx)+','+(y+dy)))edge.push(l);
  }
  return {face:face.join(''),edge:edge.join('')};
}
export function miniature(b) {
  const {face}=geometry(b);
  return `<svg aria-hidden="true" class="mini" viewBox="-3 -3 ${b.width*cell+6} ${b.height*cell+6}"><path fill="currentColor" fill-opacity=".2" d="${face}"/>${b.holes.map(h=>`<circle fill="currentColor" cx="${(h.x+.5)*cell}" cy="${(h.y+.5)*cell}" r="9"/>`).join('')}</svg>`;
}
export function terrain() {
  let lines='';
  for (const [cx,cy,scale] of [[-42,14,1],[620,320,.92],[100,400,.48]]) {
    for (let r=15;r<265;r+=11) {
      const points=[];
      for(let a=0;a<=140;a++) {
        const t=2*Math.PI*a/140,rad=r*(1+.075*Math.sin(3*t+.009*r)+.062*Math.cos(5*t-.006*r));
        points.push((cx+scale*rad*Math.cos(t)).toFixed(1)+' '+(cy+scale*.73*rad*Math.sin(t)).toFixed(1));
      }
      lines+=`<path d="M${points.join('L')}Z"/>`;
    }
  }
  return `<svg class="stage-bg" aria-hidden="true" viewBox="0 0 600 360" preserveAspectRatio="xMidYMid slice"><defs><pattern id="mapgrid" width="39" height="39" patternUnits="userSpaceOnUse"><path d="M0 39V0H39" fill="none" stroke="#e2ead1" opacity=".09"/></pattern></defs><rect width="600" height="360" fill="url(#mapgrid)"/><g fill="none" stroke="#bdd4aa" opacity=".20" stroke-width=".8">${lines}</g></svg>`;
}
const defs=`<defs>
<linearGradient id="wood" x2=".52" y2="1" gradientUnits="objectBoundingBox"><stop stop-color="#f3d79e"/><stop offset=".46" stop-color="#d8ad72"/><stop offset="1" stop-color="#b98751"/></linearGradient>
<radialGradient id="stone" cx="35%" cy="24%" r="77%"><stop stop-color="#accb91"/><stop offset=".17" stop-color="#689671"/><stop offset=".42" stop-color="#3b775e"/><stop offset=".74" stop-color="#1f5547"/><stop offset="1" stop-color="#183d36"/></radialGradient>
<linearGradient id="well" x2=".22" y2="1"><stop stop-color="#593f2b"/><stop offset=".48" stop-color="#895f39"/><stop offset="1" stop-color="#bc915f"/></linearGradient>
<clipPath id="orbclip"><circle r="16.5"/></clipPath>
<g id="orb"><ellipse cx="1.8" cy="5" rx="18" ry="16" fill="#49311e" opacity=".44"/><circle r="16.5" fill="url(#stone)" stroke="#355b45" stroke-width=".9"/><g clip-path="url(#orbclip)" fill="none"><path d="M-22 10Q-10 15 -3 4T19 -4M-23 11Q-10 18 0 3T20 -1" stroke="#abcab1" stroke-width="1" opacity=".71"/><path d="M-12 -17Q-11 -7 1 -9T19 -11" stroke="#dce2ac" stroke-width="1.3" opacity=".55"/><path d="M-6 19Q3 11 12 12T20 9" stroke="#8eb199" stroke-width="1.4" opacity=".5"/></g><ellipse cx="-5.5" cy="-8.6" rx="5.2" ry="2.5" transform="rotate(-23 -5.5 -8.6)" fill="#f8f9d2" opacity=".72"/></g>
</defs>`;
function coords(b,color) {
  let labels='';
  for(let x=0;x<b.width;x++) labels+=`<text x="${(x+.5)*cell}" y="-10">${String.fromCharCode(65+x)}</text>`;
  for(let y=0;y<b.height;y++) labels+=`<text x="-16" y="${(y+.5)*cell+4}">${y+1}</text>`;
  return `<g fill="${color}" font-family="monospace" font-size="10" text-anchor="middle">${labels}</g>`;
}
export function boardSvg(b,state,selected,landing,focus) {
  const {face,edge}=geometry(b), w=b.width*cell,h=b.height*cell;
  let grain='';
  for(let y=0;y<h+8;y+=4.8) {
    const wave=3*Math.sin(y*.06);
    grain+=`<path d="M-3 ${y} Q${w*.22} ${y+wave*2} ${w*.5} ${y-wave}T${w+3} ${y+wave*1.5}"/>`;
  }
  const sockets=b.holes.map(({x,y,label},i)=>{
    const peg=occupied(state,i),goal=b.target===i,land=landing.includes(i);
    const desc=label+', '+(peg?'marble':'empty')+(goal?', finish':'')+(land?', legal landing':'');
    return `<g class="socket-button" data-i="${i}" role="button" tabindex="${i===focus?0:-1}" aria-label="${desc}" aria-pressed="${i===selected}" transform="translate(${(x+.5)*cell} ${(y+.5)*cell})">
    <rect x="-25.5" y="-25.5" width="51" height="51" fill="transparent"/>
    <circle cy="1" r="15.9" fill="#f4d9a6"/><circle cy="-.8" r="15" fill="url(#well)" stroke="#765534" stroke-width="1"/>
    ${goal?`<path d="M0 -22 22 0 0 22 -22 0Z" fill="none" stroke="#9d370f" stroke-width="2.5"/>`:''}
    ${peg?'<use href="#orb"/>':goal?'<path d="M0 -6 6 0 0 6 -6 0Z" fill="#f6ce86"/>':''}
    ${i===selected?'<circle r="21" fill="none" stroke="#fff5cd" stroke-width="3"/>':''}
    ${land?'<circle r="18.3" fill="none" stroke="#fff6d2" stroke-width="3" stroke-dasharray="4 3"/><path d="M-5 0H5M0 -5V5" stroke="#fffbdc" stroke-width="2"/>':''}
    <rect class="focus" x="-24" y="-24" width="48" height="48" rx="4" fill="none" stroke="#fff" stroke-width="2.5"/></g>`;
  });
  return `<svg class="board-svg" viewBox="-33 -30 ${w+66} ${h+61}">${defs}<defs><clipPath id="boardface"><path d="${face}"/></clipPath></defs>
  ${coords(b,'#e2e6c6')}<path d="${face}" transform="translate(4 10)" fill="#112c27" opacity=".55"/>
  <path d="${face}" transform="translate(0 5)" fill="#795431"/><path d="${face}" fill="url(#wood)"/>
  <g clip-path="url(#boardface)" stroke="#8d683c" stroke-width=".7" opacity=".24" fill="none">${grain}</g>
  <path d="${edge}" stroke="#edcd94" stroke-width="1.4" fill="none"/>${sockets.join('')}</svg>`;
}
export function paperBoard(b) {
  const w=b.width*cell,h=b.height*cell;
  const {edge}=geometry(b);
  const holes=b.holes.map(({x,y},i)=>`<g transform="translate(${(x+.5)*cell} ${(y+.5)*cell})"><circle r="12" stroke="#272c27" stroke-width="1.3" fill="${occupied(b.start,i)?'#303b33':'white'}"/>${b.target===i?'<path d="M0 -21 21 0 0 21 -21 0Z" stroke="#111" stroke-width="2" fill="none"/>':''}</g>`).join('');
  return `<svg viewBox="-34 -26 ${w+48} ${h+40}" role="img" aria-label="Starting marble position">${coords(b,'#111')}<path d="${edge}" fill="none" stroke="#555"/>${holes}</svg>`;
}

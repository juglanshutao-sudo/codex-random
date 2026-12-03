// Original bathymetric contours and brass lamp diagram, constructed in map coordinates.
(function(){
  const points={A:[222,78],B:[478,78],C:[586,219],D:[478,362],E:[222,362],F:[114,219]};
  const chart=document.getElementById('water');
  const grid=`<defs><pattern id="dots" width="10" height="10" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".65" fill="#a4d1c5" opacity=".25"/></pattern><pattern id="grid" width="50" height="50" patternUnits="userSpaceOnUse"><path d="M50 0H0V50" fill="none" stroke="#8cb4a9" opacity=".23" stroke-width=".7"/></pattern><pattern id="shoal" width="5" height="5" patternUnits="userSpaceOnUse"><path d="M0 5L5 0" stroke="#8cae91" stroke-width=".8" opacity=".65"/></pattern></defs><rect width="700" height="440" fill="url(#dots)"/><rect width="700" height="440" fill="url(#grid)"/>`;
  function island(cx,cy,rx,ry,phase){
    const parts=[];
    for(let k=12;k>=0;k--){ const path=[];
      for(let j=0;j<=120;j++){const a=2*Math.PI*j/120;
        const shape=1+.115*Math.sin(3*a+phase)+.082*Math.sin(5*a+phase)+.032*Math.sin(9*a-phase)+.024*Math.cos(13*a);
        const x=cx+(rx+k*6.2)*shape*Math.cos(a),y=cy+(ry+k*4.2)*shape*Math.sin(a);
        path.push((j?'L':'M')+x.toFixed(1)+' '+y.toFixed(1));}
      parts.push(`<path d="${path.join('')}Z" fill="${k===0?'url(#shoal)':'none'}" stroke="${k===0?'#a1b69a':'#8aa994'}" opacity="${k===0?'.74':k%3===0?'.36':'.18'}" stroke-width="${k===0?1.4:.8}"/>`);}
    return parts.join('');
  }
  function compass(x,y){return `<g transform="translate(${x} ${y})" fill="none" stroke="#c1ccac" opacity=".75"><circle r="17" stroke-width=".65"/><path d="M0 -23v46M-23 0h46" stroke-width=".7"/><path d="M0 -18L5 7L0 3L-5 7Z" fill="#c6c69f" stroke="none"/><text y="-28" text-anchor="middle" fill="#d4d7b9" stroke="none" font-size="10">N</text></g>`;}
  const marks=[];for(let x=12;x<700;x+=10)marks.push(`<path d="M${x} 0v${(x-12)%50===0?7:3}m0 440v-6"/>`);
  for(let y=12;y<440;y+=10)marks.push(`<path d="M0 ${y}h${(y-12)%50===0?7:3}M700 ${y}h-4"/>`);
  chart.innerHTML=grid+island(-17,3,72,83,.6)+island(700,459,99,75,2.5)+island(677,-20,35,20,1.3)+compass(60,370)+`<g fill="none" stroke="#b7c1a4" opacity=".65" stroke-width=".8">${marks.join('')}</g>`;
  const lamps=document.getElementById('lamps');
  for(const [letter,[x,y]] of Object.entries(points)) {
    const b=document.createElement('button');b.type='button';b.id='lamp'+letter;b.className='lamp';b.setAttribute('aria-label','灯位 '+letter);
    b.style.left=(x/7)+'%';b.style.top=(y/4.4)+'%';b.innerHTML=`<span>${letter}</span>`; lamps.append(b);
  }
  window.MapPoints=points;
})();

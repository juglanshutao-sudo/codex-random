'use strict';
const PrintBed=(()=>{
  const ink={r:'#ad432e',b:'#326284',y:'#9d701e'};
  const fills={r:'#d87855',b:'#6191ab',y:'#dcc16e'};
  const font='font-family="monospace" text-anchor="middle"';
  const reg=(x,y)=>'<g stroke="#8da299" stroke-width="1" opacity=".6" transform="translate('+x+' '+y+')"><circle r="5" fill="none"/><path d="M-9 0H9 M0 -9V9"/></g>';
  function block(s){
    const [top,,north,south,east]=s.pose;
    const face=(n,fallback)=>fills[s.ink[n-1]]||fallback;
    return '<g transform="translate(3 -7)" stroke="#303d35" stroke-width="1.5" stroke-linejoin="round"><ellipse cx="2" cy="24" rx="30" ry="9" fill="#445348" opacity=".27" stroke="none"/>'+
    '<path fill="'+face(south,'#bea67d')+'" d="m-30 -12 36 12 0 34-36-14z"/><path fill="'+face(east,'#a38d6c')+'" d="m6 0 25-17v33L6 34z"/><path fill="'+face(top,'#f0d7a7')+'" d="m-30-12 25-17 36 12L6 0z"/>'+
    '<g fill="#332f29" stroke="none" text-anchor="middle" font-family="Georgia" font-weight="bold"><text x="0" y="-10" font-size="20" transform="rotate(-5)">'+top+'</text><text transform="matrix(1 .37 0 1 -12 16)" font-size="22">'+south+'</text><text transform="matrix(.8 -.52 0 1 19 14)" font-size="20">'+east+'</text></g></g>';
  }
  function draw(l,s){
    const w=l.map[0].length,h=l.map.length,cell=Math.min(82,320/h),left=(620-w*cell)/2,top=(400-h*cell)/2+5;
    let svg='<defs><pattern id="grid" width="16" height="16" patternUnits="userSpaceOnUse"><path d="M0 0h16M0 0v16" stroke="#92aaa2" stroke-width=".65" opacity=".17"/></pattern><pattern id="carve" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(38)"><path d="M0 0v6" stroke="#f7e7c7" stroke-width="2" opacity=".5"/></pattern></defs><rect width="620" height="400" fill="url(#grid)"/>';
    svg+=reg(34,36)+reg(586,36)+reg(34,365)+reg(586,365);
    for(let x=0;x<w;x++)svg+='<text '+font+' fill="#b4c6b9" x="'+(left+(x+.5)*cell)+'" y="'+(top-12)+'" font-size="11">'+String.fromCharCode(65+x)+'</text>';
    for(let y=0;y<h;y++){
      svg+='<text '+font+' fill="#b4c6b9" x="'+(left-16)+'" y="'+(top+(y+.5)*cell+4)+'" font-size="11">'+(y+1)+'</text>';
      for(let x=0;x<w;x++){
        const char=l.map[y][x];if(char==='#')continue;
        const gx=left+x*cell,gy=top+y*cell,t=cell-2,half=t/2,idx=l.goals.findIndex(g=>g.x===x&&g.y===y);
        svg+='<g class="tile-hit" data-xy="'+x+','+y+'" transform="translate('+gx+' '+gy+')"><rect width="'+t+'" height="'+(t+5)+'" fill="#142f34"/><rect class="tile-top" width="'+t+'" height="'+t+'" fill="'+((x+y)%2?'#e2dcc7':'#e9e3d0')+'"/><g transform="translate('+half+' '+half+')">';
        if(ink[char]){
          svg+='<rect x="-31" y="-31" width="62" height="62" rx="3" fill="'+ink[char]+'"/><rect x="-29" y="-29" width="58" height="58" fill="url(#carve)"/><circle r="19" fill="'+ink[char]+'" stroke="#f4dcb4"/><circle r="15" fill="none" stroke="#f4dcb4" stroke-width=".8"/><text '+font+' y="4" fill="#fff0d5" font-size="12">'+char.toUpperCase()+'</text>';
        }else if(idx>=0){
          const g=l.goals[idx],color=ink[g.color],done=idx<s.printed;
          svg+='<rect x="-30" y="-30" width="60" height="60" fill="'+(done?color:'none')+'" stroke="'+color+'" stroke-width="2" stroke-dasharray="'+(done?'none':'4 3')+'"/><text x="0" y="8" font-family="Georgia" font-style="italic" font-size="38" text-anchor="middle" fill="'+(done?'#fff3cf':color)+'">'+(done?'✓':String(idx+1).padStart(2,'0'))+'</text><text '+font+' y="23" font-size="8" fill="'+(done?'#fff3cf':color)+'">FACE '+g.face+'</text>';
        }else svg+='<path d="M-3 0h6m-3-3v6" stroke="#a5a595" stroke-width="1"/>';
        svg+='</g></g>';
      }
    }
    return svg+'<g pointer-events="none" transform="translate('+(left+(s.x+.5)*cell)+' '+(top+(s.y+.5)*cell)+')">'+block(s)+'</g>';
  }
  return {draw,ink};
})();

const SIDES = ["正面","背面"];
const PAINT = ["#8f362e","#24614e"];
const edgeKey = (a,b) => [Math.min(a,b),Math.max(a,b)].join("-");
const physical = (c,s,n) => {
  const [x,y]=c.points[n-1];
  return [s ? 600-x : x,y];
};
function vignette(c,s) {
  // Engraving lines stay pale and never terminate in a black hole.
  let paths=[];
  if(c.id==="return" && s===0){
    for(let i=0;i<8;i++){
      const x=79+i*9, y=82+i*10;
      paths.push('M'+x+' '+y+' Q'+(153+i*7)+' '+(139+i*7)+' '+(223+i*4)+' '+(165+i*4));
    }
    let h=paths.map(d=>'<path d="'+d+'"/>').join('');
    return '<g fill="none" stroke="#a3997f" opacity=".38" stroke-width="1.1">'+h+'<g transform="translate(600 0) scale(-1 1)">'+h+'</g></g>';
  }
  if(c.id==="feather" && s===0){
    for(let i=0;i<17;i++){
      let t=i/17,x=115+t*349,y=231-t*159,d=Math.sin(t*Math.PI)*32;
      paths.push('M'+x+' '+y+' q'+(8+d)+' '+(-13-d)+' '+(40+d)+' '+(-22-d),'M'+x+' '+(y+4)+' q'+(11+d)+' '+(3+d)+' '+(43+d)+' '+(-6+d));
    }
  } else if(c.id==="return"){
    // Eggs sit inside the upper rim. The stitches supply the supporting twigs.
    paths.push('M260 130 C252 133 240 123 243 110 C247 91 256 83 264 88 C275 95 280 127 260 130 Z','M295 125 C282 125 279 116 284 99 C289 84 298 78 305 86 C314 96 312 121 295 125 Z');
    for(let n=0;n<8;n++)paths.push('M'+(244+n*2.4)+' '+(114+n%3*3)+' l2 -2','M'+(286+n*2.1)+' '+(108+n%4*2)+' l2 -2');
  } else {
    const main=s ? 'M98 244 Q263 218 494 120' : 'M76 94 Q201 132 281 187';
    paths.push(main);
    for(let i=0;i<9;i++){
      let x=s?139+i*28:98+i*14, y=s?234-i*8:104+i*5;
      paths.push('M'+x+' '+y+' q6 -17 23 -24 q-2 15 -23 24');
    }
  }
  let shape=paths.map(d=>'<path d="'+d+'"/>').join('');
  if(c.id==="return" && s===1)shape='<g transform="translate(0 -20)">'+shape+'</g>';
  return '<g fill="none" stroke="#958c72" opacity=".53" stroke-width="1.2">'+shape+'</g>';
}
function diagram(c,side,path,{paper=false,answer=false,interactive=false}={}){
  const shown=new Map();
  path.slice(1).forEach((v,i)=>{if(i%2===side)shown.set(edgeKey(path[i],v),i+1)});
  const tip=path.at(-1), active=side===(path.length-1)%2;
  const pos=n=>physical(c,side,n);
  const line=(a,b,attrs)=>{const [x,y]=pos(a),[xx,yy]=pos(b);return '<line x1="'+x+'" y1="'+y+'" x2="'+xx+'" y2="'+yy+'" '+attrs+'/>'};
  let marks='',numbering='',holes='';
  for(const kind of ['option','lines']) for(const [a,b] of c[kind][side]){
    const stitch=shown.get(edgeKey(a,b)),opt=kind==="option";
    if(answer && !stitch)continue;
    marks+=line(a,b,stitch?'stroke="'+PAINT[side]+'" stroke-width="4.8"':opt?'stroke="#777768" stroke-width="1.7" stroke-dasharray="3 6"':'stroke="#80765f" stroke-width="2.4"');
    if(answer&&stitch){
      const [x,y]=pos(a),[xx,yy]=pos(b),t=stitch%2?.40:.62;
      numbering+='<text x="'+(x*(1-t)+xx*t)+'" y="'+(y*(1-t)+yy*t-4)+'" class="order">'+stitch+'</text>';
    }
  }
  for(let n=1;n<=c.points.length;n++){
    const [x,y]=pos(n),selected=n===tip&&!answer;
    const isNext=active && [...c.lines[side],...c.option[side]].some(([a,b])=>edgeKey(a,b)===edgeKey(tip,n)&&!shown.has(edgeKey(a,b)));
    if(paper){
      holes+='<g transform="translate('+x+' '+y+')"><circle r="3" fill="#faf9ed" stroke="#25362b" stroke-width="1.6"/><circle r=".9" fill="#25362b"/><text class="paper-num" x="7" y="-7">'+n+'</text></g>';
    } else {
      holes+='<g transform="translate('+x+' '+y+')" '+(interactive?'class="hole" role="button" tabindex="0" aria-label="孔 '+n+(selected?'，当前孔':isNext?'，可穿入':'')+'" data-hole="'+n+'"':'')+'><circle r="20" fill="transparent"/>'+
      (selected?'<circle r="16.5" fill="none" stroke="'+PAINT[side]+'" stroke-width="1.8" stroke-dasharray="'+(active?'80 0':'3 3')+'"/>':'')+
      '<circle r="11.8" fill="'+(selected?PAINT[side]:'#fbf6e6')+'" stroke="'+(isNext?PAINT[side]:'#726e5c')+'" stroke-width="'+(isNext?'2.6':'1.3')+'"/><text y=".5" dominant-baseline="middle" text-anchor="middle" font-size="12.2" font-family="system-ui" font-weight="650" fill="'+(selected?'white':'#2f3c32')+'">'+n+'</text></g>';
    }
  }
  return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 360" role="'+(interactive?'group':'img')+'" aria-label="'+c.name+'，'+SIDES[side]+'孔位图"><style>.order,.paper-num{font:700 12px sans-serif;paint-order:stroke;stroke:#fffbed;stroke-width:4;stroke-linejoin:round;fill:#23392e}.order{font-size:11px;fill:#7f3128}</style>'+vignette(c,side)+'<g stroke-linecap="round">'+marks+'</g>'+numbering+holes+'</svg>';
}

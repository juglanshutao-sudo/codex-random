/* Original vector artwork. Geometry is shared by the viewing atlas and printed sheets. */
(function(root){
  const TAU=2*Math.PI;
  const fmt=value=>Number(value.toFixed(3));
  const svg=(w,h,body)=>'<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'">'+body+'</svg>';
  function actor(frame,n,kind){
    const a=TAU*frame/n, beat=Math.cos(a), lift=(1-beat)/2;
    if(kind==='marks') return '<g fill="#eeb45e" stroke="#382d35" stroke-width="1"><path d="M62 72h26V51l28 15-28 15v-7H62z"/><circle cx="65" cy="59" r="4"/></g><text x="90" y="94" text-anchor="middle" font-family="sans-serif" font-weight="bold" font-size="16" fill="#df874e">'+String(frame+1).padStart(2,'0')+'</text>';
    const pos=(x,y)=>x+' '+fmt(y);
    const leg=(hip,x,y,bend,color)=>'<path d="M'+pos(hip,1)+' Q'+pos(hip+bend,9)+' '+pos(x,y)+' l5 1" fill="none" stroke="'+color+'" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>';
    const tail=fmt(-5+5*Math.sin(a-.7));
    return '<g transform="translate('+fmt(89+2*Math.sin(a))+' '+fmt(76-20*lift)+') rotate('+fmt(-6*Math.sin(a))+')">'+
      leg(-13,-18-10*Math.sin(a),12+beat*3,-8,'#873e2e')+leg(10,16+10*Math.sin(a),13+beat*3,6,'#873e2e')+
      '<g transform="rotate('+tail+' -16 0)"><path d="M-12 -3Q-23 -14 -35 -10Q-43 -8 -48 -17Q-47 -2 -36 2Q-24 7 -15 1Z" fill="#d56b38"/><path d="M-48 -17Q-46 -9 -39 -9L-35 -7l-6 5q-6 -5 -7 -15Z" fill="#f0d2a4"/></g>'+
      '<path d="M-20 -2Q-15 -12 -5 -11Q3 -11 12 -7L22 -14L24 -9Q20 3 10 6Q-1 8 -9 4L-17 6Z" fill="#d46b36"/>'+
      leg(-10,-13+12*Math.sin(a),14+beat*3,5,'#bc582f')+leg(11,14-12*Math.sin(a),13+beat*3,-2,'#c55d31')+
      '<path d="M12 -7L17 -19l4 5 4 -8 3 11 11 6 -12 5 -12 -1z" fill="#e38240"/><path d="M25 -18l1 6 -4 -1z" fill="#713d33"/><path d="M22 -3l13 -3 -7 5 -9 1z" fill="#f1d8aa"/><path d="M35 -7l4 2 -3 2z" fill="#37303a"/><circle cx="28" cy="-8.2" r="1.15" fill="#33303a"/>'+
      '<path d="M-12 -7q10 -4 17 1" fill="none" stroke="#f6a261" stroke-width="1.2"/></g>';
  }
  function backdrop(mode){
    if(mode==='plain')return '<rect width="800" height="380" fill="#efe2c3"/><path d="M140 309h520" stroke="#c6af88"/>';
    let stars='', grass='',orchard='';
    for(let i=0;i<68;i++){const x=(i*137+23)%801,y=(i*71+17)%247;stars+='<circle cx="'+x+'" cy="'+y+'" r="'+(i%5===0?'1.55':'.8')+'" fill="#d8cba5" opacity="'+(.36+(i%4)*.12)+'"/>';}
    for(let i=0;i<36;i++){const x=(i*257)%812,y=318+(i*47)%62;grass+='<path d="M'+x+' '+y+'q0 -8 -4 -12m4 12q3 -10 7 -13" fill="none" stroke="#778783" opacity=".45"/>';}
    function pine(x,y,h,color){return '<path d="M'+x+' '+(y-h)+'l'+(-h*.15)+' '+(h*.30)+'h'+(h*.08)+'l'+(-h*.19)+' '+(h*.31)+'h'+(h*.10)+'l'+(-h*.21)+' '+(h*.32)+'h'+(h*.32)+'v'+(h*.12)+'h'+(h*.09)+'v'+(-h*.12)+'h'+(h*.31)+'l'+(-h*.22)+' '+(-h*.32)+'h'+(h*.12)+'l'+(-h*.20)+' '+(-h*.31)+'h'+(h*.09)+'z" fill="'+color+'"/>';}
    for(let i=0;i<31;i++){const x=(i*83)%842-20;orchard+=pine(x,279+10*Math.sin(i),20+(i*43)%54,'#566875');}
    return '<rect width="800" height="380" fill="#243449"/>'+stars+'<circle cx="568" cy="106" r="59" fill="#e4b579"/><circle cx="555" cy="89" r="8" fill="#dfad6c"/><circle cx="595" cy="114" r="5" fill="#dba968"/><path d="M0 259Q87 202 177 232T330 228Q421 207 485 233Q600 177 663 210T800 196V380H0Z" fill="#485b6b"/>'+orchard+'<path d="M0 286Q126 253 265 283T527 270Q642 235 800 260V380H0Z" fill="#354e55"/><path d="M0 312Q143 275 294 302Q370 321 504 292Q668 264 800 296V380H0Z" fill="#263e43"/><path d="M0 341Q150 296 285 320T627 310Q750 294 800 305" fill="none" stroke="#657777" stroke-width="2"/>'+grass+pine(35,321,119,'#20373c')+pine(81,312,63,'#233a3f')+pine(755,321,118,'#20373c')+pine(791,322,82,'#20373c');
  }
  function filmSheet(n,diameter,kind){
    const m=root.MirrorOptics.dimensions(n,diameter);
    let doc='<rect width="297" height="210" fill="white"/><g font-family="sans-serif" fill="#26313c"><text x="10" y="10" font-size="5" font-weight="bold">MIRROR REEL / PRACTICAL PLATE</text><text x="10" y="16" font-size="3.1">'+n+' frames  ·  drum Ø '+diameter+' mm  ·  active length '+fmt(m.strip)+' mm  ·  cell '+fmt(m.pitch)+' mm</text>';
    for(let row=0;row<2;row++){
      const y=26+52*row, length=m.strip/2;
      doc+='<text x="10" y="'+(y-2)+'" font-size="2.7">Band '+(row+1)+' of 2  ·  printed face inward  ·  join in reading order</text><g transform="translate(10 '+y+')">';
      for(let j=0;j<n/2;j++){
        const i=row*n/2+j;
        doc+='<g transform="translate('+fmt(j*m.pitch)+' 0)"><rect width="'+m.pitch+'" height="'+m.height+'" fill="#f0dfbb" stroke="#675b4b" stroke-width=".15"/><g transform="translate('+m.pitch+' 0) scale('+(-m.pitch/180)+' '+(m.height/120)+')">'+actor(i,n,kind)+'</g><text x="1.2" y="'+(m.height-1.1)+'" font-size="2">'+(i+1)+'</text></g>';
      }
      doc+='<rect x="'+length+'" width="6" height="'+m.height+'" fill="none" stroke="#675b4b" stroke-width=".2" stroke-dasharray="1 1"/><text x="'+(length+.6)+'" y="4" font-size="2">TAB</text></g>';
    }
    doc+='<text x="10" y="137" font-size="3.3">Mirror core  ·  '+n+' faces  ×  '+fmt(m.facet)+' mm wide  ×  '+fmt(m.height)+' mm high  ·  apothem '+m.apothem+' mm</text><g transform="translate(10 140)">';
    for(let j=0;j<n;j++)doc+='<rect x="'+(j*m.facet)+'" width="'+m.facet+'" height="'+m.height+'" fill="none" stroke="#555" stroke-width=".18"/>';
    doc+='<rect x="'+(n*m.facet)+'" width="6" height="'+m.height+'" fill="none" stroke="#555" stroke-width=".2" stroke-dasharray="1 1"/></g><path d="M10 194v3m0 -1.5h50m0 -1.5v3" fill="none" stroke="#222" stroke-width=".3"/><text x="10" y="201" font-size="3">50 mm calibration · print A4 landscape at 100%</text><text x="135" y="194" font-size="3">Fit reflective faces outward. Align cell centres with facet normals.</text><text x="135" y="200" font-size="3">Start at cell 1. The six-millimetre tabs are outside the active lengths.</text></g>';
    return '<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210">'+doc+'</svg>';
  }
  root.MirrorArt={actor,backdrop,svg,filmSheet};
})(globalThis);

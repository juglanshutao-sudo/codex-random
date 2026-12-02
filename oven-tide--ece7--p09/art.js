/* Original line drawings. Geometry changes with shelf occupancy and temperature. */
(function(){
  function bread(kind,x,y,size,fill="#ce965c",stroke="#583925"){
    const path=kind==="round"?"M3 28 Q1 13 14 6 Q27 -1 39 7 Q49 13 49 28 Q28 35 3 28Z":kind==="wand"?"M1 25 Q1 18 11 14 L38 4 Q49 0 52 7 Q52 14 41 18 L13 29 Q2 34 1 25Z":"M3 24 Q3 15 13 14 Q14 4 23 7 Q31 1 36 6 Q47 7 49 17 Q54 22 44 27 Q19 34 3 24Z";
    const cuts=kind==="round"?"M9 19Q21 16 25 6 M18 24Q31 18 34 8 M30 25Q39 20 42 14":kind==="wand"?"M11 15q6 0 6 7 M21 11q7 0 6 7 M31 7q7 0 6 7":"M12 15q6 1 7 11 M22 8q7 4 7 15 M35 7q5 4 7 12";
    return '<g transform="translate('+x+' '+y+') scale('+size+')" stroke="'+stroke+'" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path fill="'+fill+'" d="'+path+'"/><path fill="none" d="'+cuts+'"/><path d="M7 25q12 5 26 0" stroke-width=".65" fill="none"/></g>';
  }
  function oven(s){
    const sh=Oven.shifts[s.id], jobs=s.jobs.map((j,i)=>({...j,i})).filter(j=>j.state==="oven");
    const c="#d6a66d", ink="#422e27";
    let art='<svg viewBox="0 0 500 185" preserveAspectRatio="xMidYMax meet" width="100%" height="100%"><defs><pattern id="s" width="6" height="6" patternUnits="userSpaceOnUse"><path d="M-1 4l5-5m-2 8l5-5" stroke="'+ink+'" opacity=".33" stroke-width=".8"/></pattern><pattern id="dots" width="9" height="6" patternUnits="userSpaceOnUse"><circle cx="3" cy="2" r=".7" fill="'+c+'" opacity=".35"/></pattern></defs>';
    art+='<path d="M18 173H479M49 177h389M105 181h309" fill="none" stroke="#b98955" stroke-width="1"/><path d="M93 158 C94 89 152 37 244 28 C341 20 400 79 412 157 Z" fill="#be8759" stroke="'+ink+'" stroke-width="2"/><path d="M93 158 C94 89 152 37 244 28 C341 20 400 79 412 157 Z" fill="url(#s)"/>';
    // Every brick joint is clipped to the oven's domed shell.
    art+='<defs><clipPath id="shell"><path d="M93 158 C94 89 152 37 244 28 C341 20 400 79 412 157Z"/></clipPath></defs><g clip-path="url(#shell)" stroke="#634831" fill="none">';
    for (let i=0;i<7;i++){
      const y=32+i*19;
      art+='<path d="M75 '+(y+2)+'Q239 '+(y-12)+' 426 '+(y+2)+'"/>';
      for(let j=0;j<9;j++){const x=65+j*53+(i%2)*24;art+='<path d="M'+x+' '+(y-5)+'l3 19"/>';}
    }
    art+='</g><path d="M130 157Q134 67 252 56Q366 60 379 157Z" fill="#ce9e6b" stroke="'+ink+'" stroke-width="3"/><path d="M149 155Q155 82 253 74Q347 79 361 155Z" fill="#30221d" stroke="'+ink+'" stroke-width="3"/>';
    for(let i=0;i<=14;i++){
      const a=Math.PI+i*Math.PI/14;
      const x1=253+102*Math.cos(a), y1=155+80*Math.sin(a),x2=253+120*Math.cos(a), y2=157+99*Math.sin(a);
      art+='<path d="M'+x1+' '+y1+'L'+x2+' '+y2+'" stroke="'+ink+'" stroke-width="1.6"/>';
    }
    art+='<path d="M151 152Q159 86 250 79Q337 79 357 152Z" fill="url(#dots)"/><path d="M65 154h364l23 7H49Z" fill="#d9b484" stroke="'+ink+'" stroke-width="2"/><path d="M49 162h402v8H49z" fill="#986840" stroke="#493327" stroke-width="2"/>';
    for(let i=0;i<5;i++){
      const x=225+12*i, h=(s.heat-150)*.35+(i%2)*4;
      art+='<path d="M'+x+' 145q-6-6 2-'+h+'q1 12 6 16q6 6-1 11Z" fill="'+(i%2?"#eea95f":"#c56d45")+'"/>';
    }
    jobs.forEach(j=>{art+=bread(Oven.recipes[sh.orders[j.i][0]].kind,158+j.slot*130,122,1.02,"#dfae72",ink);});
    return art+'</svg>';
  }
  window.Draw={oven,breadIcon(kind){return '<svg viewBox="0 0 60 40" aria-hidden="true">'+bread(kind,3,4,1,"#deb27c")+'</svg>';}};
})();

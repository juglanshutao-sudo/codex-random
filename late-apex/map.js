/* Original SVG circuit plates. All artwork is drawn in the engine's map coordinates. */
(() => {
  "use strict";

  const ns = "http://www.w3.org/2000/svg";
  const fmt = n => n.toFixed(2);
  const xy = p => fmt(p.x) + " " + fmt(p.y);
  const pathFor = (points, close = true) => "M" + points.map(xy).join("L") + (close ? "Z" : "");
  const line = (d, color, width, attrs = "") =>
    '<path d="' + d + '" fill="none" stroke="' + color + '" stroke-width="' + width + '" ' + attrs + '/>';
  const area = (d, fill, attrs = "") => '<path d="' + d + '" fill="' + fill + '" ' + attrs + '/>';
  const group = (x,y,angle,inner) => '<g transform="translate(' + x + ' ' + y + ') rotate(' + angle + ')">' + inner + '</g>';
  const rect = (x,y,w,h,fill,attrs="") => '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" fill="' + fill + '" ' + attrs + '/>';
  const label = (x,y,angle,txt,color,size=8) => group(x,y,angle,'<text text-anchor="middle" font-family="monospace" font-size="' + size + '" font-weight="600" letter-spacing="1.6" fill="' + color + '">' + txt + '</text>');

  function randomStream(seed) {
    return () => {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      return seed / 4294967296;
    };
  }

  const shore = 'M-10 409 L54 417 L118 442 L166 444 L322 511 L374 539 L662 539 L689 562 L830 562 L927 498 L968 476 L968 0 L1010 0 L1010 630 L-10 630Z';
  const defs = `<defs>
    <pattern id="am-lawn" width="35" height="35" patternUnits="userSpaceOnUse" patternTransform="rotate(26)"><path d="M0 0V35" stroke="#aac081" stroke-width="16" opacity=".09"/></pattern>
    <pattern id="am-asphalt" width="19" height="17" patternUnits="userSpaceOnUse"><path d="M1 4h1m12 4h1m-9 6h1" stroke="#c1c4b6" stroke-width=".8" opacity=".29"/></pattern>
    <pattern id="am-meadow" width="25" height="29" patternUnits="userSpaceOnUse"><path d="m14 3 2-1m-12 16 1-2m16 6 2-1" stroke="#d1d6a6" stroke-width=".75" opacity=".35"/></pattern>
    <pattern id="am-water" width="75" height="38" patternUnits="userSpaceOnUse"><path d="M3 11q4 1.3 8 0t8 0m23 16q4 1.1 8 0t8 0" fill="none" stroke="#80aaa0" stroke-width="1.05" opacity=".48"/></pattern>
    <pattern id="am-survey" width="80" height="80" patternUnits="userSpaceOnUse"><path d="M80 0H0V80" fill="none" stroke="#b7c6a5" stroke-width="1" opacity=".13"/></pattern>
    <pattern id="am-checks" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="8" fill="#eee7d1"/><path d="M0 0h4v4H0zm4 4h4v4H4z" fill="#343d37"/></pattern>
    <pattern id="am-gravel" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(24)"><rect width="8" height="8" fill="#beac79"/><path d="M0 3h8" stroke="#968957" stroke-width="1"/><path d="M3 6h1" stroke="#d9ca9c" stroke-width="1"/></pattern>
    <clipPath id="am-sea"><path d="${shore}"/></clipPath>
  </defs>`;

  function roof(x,y,w,h,angle,color="#dad6bc") {
    let marks="";
    for (let i=4;i<w;i+=5) marks+=line('M'+i+' 1v'+(h-2),'#626f65',.65,'opacity=".6"');
    return group(x,y,angle, rect(4,5,w,h,"#243e36",'opacity=".49"')+
      rect(0,0,w,h,color,'stroke="#475a4d" stroke-width="1.4"')+
      rect(1,1,w-2,h*.45,"#fff7d7",'opacity=".27"') + marks +
      line('M1 '+fmt(h/2)+'h'+(w-2),'#647364',1) + line('M0 0h'+w,'#eee7cf',1.2));
  }
  function container(x,y,w,angle,color) {
    let ribs="";
    for(let i=3;i<w;i+=3) ribs+=line('M'+i+' 1v6','#454c40',.55,'opacity=".6"');
    return group(x,y,angle,rect(2,2,w,8,"#344f41",'opacity=".56"')+rect(0,0,w,8,color)+ribs+line('M0 0h'+w,'#ebe2bc',.75));
  }
  function ship(x,y,angle,length,body) {
    const h=length*.14, bow=length*.19;
    const hull='M0 0 Q3 '+fmt(-h)+' '+fmt(bow)+' '+fmt(-h)+'H'+fmt(length-6)+'Q'+length+' '+fmt(-h)+' '+length+' 0Q'+length+' '+fmt(h)+' '+fmt(length-6)+' '+fmt(h)+'H'+fmt(bow)+'Q3 '+fmt(h)+' 0 0Z';
    return group(x,y,angle,area(hull,'#103e42','transform="translate(3,4)"')+area(hull,body,'stroke="#243f3d" stroke-width="1.5"')+
      rect(length*.32,-h*.72,length*.42,h*1.44,'#8c8a74')+
      [0,1,2,3].map((v)=>rect(length*(.33+.1*v),-h*.65,length*.08,h*1.30,v%2?'#ab7655':'#7d9583')).join('')+
      rect(length*.78,-h*.7,length*.13,h*1.4,'#e0e2cc')+rect(length*.79,-h*.65,length*.045,h*1.3,'#596b63')+
      line('M4 0h'+fmt(length*.17),'#f0e6c9',1.4));
  }

  function harbor() {
    let detail = area('M0 86L120 119 176 62 300 36 331 0H0Z','#365d48')+
      area('M158 144L258 42 351 10 527 26 643 0H761L727 88 582 161 510 164 404 81 331 64 290 76 211 161Z','#527b60')+
      area('M778 0H974V205L907 243 857 189 879 110Z','#4a715a')+
      area('M49 186L157 91 207 77 129 157 84 276 0 328V287Z','#416a51')+
      area('M318 244L393 197 468 244 561 288 540 334 424 355 324 330Z','#5e815d')+
      area('M0 371L109 337 163 380 260 398 292 484 156 444 84 440 0 419Z','#41674c')+
      area('M512 288L620 282 702 210 777 215 853 274 842 370 706 413 520 376Z','url(#am-lawn)')+
      area('M53 417L121 429 169 429 328 498 377 526 667 526 695 550 825 550 925 483 954 466V0H1000V620H0V411Z','#b6b8a0')+
      area(shore,'#236563')+area(shore,'url(#am-water)')+
      line('M0 411L54 417 118 442 166 444 322 511 374 539 662 539 689 562 830 562 927 498 968 476V0','#d3ceb0',3)+
      line('M0 416L54 422 118 447 166 449 322 516 374 544 662 544 689 567 830 567 927 503 973 479V0','#225d60',4);
    // Boat slips, container stacks and ships follow the actual bearing of the quay wall.
    for (const x of [387,444,501]) detail+=group(x,540,0,rect(2,3,7,30,'#275c5a')+rect(0,0,7,30,'#b5a98b')+line('M1 29h5','#e0d7b5',1));
    detail+=ship(402,572,-87,21,'#d7d9be')+ship(452,550,85,20,'#ddd8b5')+ship(495,570,-86,24,'#bf7658')+
      ship(151,479,23,82,'#d5d5bb')+ship(714,574,0,76,'#d3ccac')+
      label(267,575,0,'QUAY BASIN','#a1c3b3',9);
    const ink=['#b56247','#c2a16a','#748e83','#867f66'];
    for (let row=0;row<3;row++) for(let col=0;col<4;col++) {
      if(row===1 && col===2) continue;
      detail+=container(25+col*26+row*2,350+row*13+col*4,21,9,ink[(col+row*2)%4]);
    }
    detail+=roof(12,311,62,21,9,'#aab5a2')+
      roof(794,527,38,12,-6,'#c4c8ae')+roof(837,516,38,12,-29,'#b3b9a3');
    detail+=area('M405 426L429 401 444 397 683 403 710 413 736 434 704 443 435 436Z','#919b89')+
      line('M424 423L443 403 681 409 709 425','#bfc5af',2)+
      line('M448 426l244 6','#e6e1c7',1,'stroke-dasharray="3 6"');
    for(let i=0;i<12;i++) {
      const x=452+i*17,y=431+(i*.36);
      detail+=group(x,fmt(y),2,rect(0,0,7,2.8,['#d7d7b9','#6b8278','#b16a4e'][i%3],'rx=".8"')+rect(2,0,2,2.8,'#54685a'));
    }
    detail+=line('M359 457Q386 432 433 432L692 438Q737 439 795 465','#a5aa91',8)+
      line('M395 433Q411 427 439 427L698 433','#ede8ce',1)+
      roof(443,408,79,14,1)+roof(531,410,108,14,1)+roof(646,412,43,14,1)+
      rect(443,405,79,2,'#b87555')+rect(531,407,108,2,'#b87555')+
      label(567,391,1,'PIT LANE','#d2d9af',8);
    return detail;
  }

  function forest() {
    let s=area('M0 0H400L327 75 269 88 179 164 140 256 67 291 0 284Z','#365c45')+
      area('M575 0H1000V197L933 152 864 143 827 68 725 46 638 72Z','#486f51')+
      area('M1000 620H600L628 561 735 482 834 483 883 418 1000 381Z','#42694d')+
      area('M0 354L111 320 208 341 261 393 217 441 133 453 82 500 0 465Z','#688765');
    // Hand-drawn repeating contours run from the low corner toward the high ridge.
    for(let i=0;i<14;i++) {
      s+=line('M-40 '+(130+i*13)+'Q64 '+(159+i*13)+' 106 '+(94+i*12)+'T219 '+(22+i*9)+'Q267 '+(8+i*5)+' '+(263+i*9)+' -10','#b3b68c',1.2,'opacity=".37"');
      s+=line('M'+(603+i*14)+' 636Q674 '+(493+i*5)+' 790 '+(466+i*6)+'T1010 '+(316+i*12),'#abb58c',1.2,'opacity=".4"');
    }
    // The high meadow holds a mountain tarn and its stony shallows.
    const tarn='M124 295Q137 273 167 271Q193 271 209 291Q225 305 253 311Q278 318 279 336Q274 350 252 351Q218 351 195 341Q173 331 153 335Q127 339 118 322Q113 309 124 295Z';
    s+=group(97,24,-1,area(tarn,'#a6ad84','stroke="#738969" stroke-width="5"')+
      area('M128 299Q144 277 166 277Q188 277 205 297Q219 311 249 317Q267 321 271 333Q263 347 244 344Q217 342 193 333Q171 325 150 329Q127 333 124 317Q119 309 128 299Z','#51827a')+
      line('M130 301q18 -24 38 -20m-35 36q6 11 22 7m61 -11q17 5 28 6','#a2b9a0',1.3)+
      label(199,317,0,'PINE TARN','#c9d5b7',7));
    return s;
  }

  function industrial() {
    let s=area('M0 0H395L303 112 234 126 107 247 0 280Z','#7b8a75')+
      area('M1000 0H819L750 87 803 177 919 184 1000 124Z','#949780')+
      area('M1000 620H575L646 530 735 512 844 461 1000 439Z','#7b8573')+
      area('M0 620V436L145 428 286 502 353 620Z','#647765')+
      line('M-20 216L214 9 230 -10M-20 225L222 11 239 -10','#aeb2a0',2)+
      line('M742 624L1010 405M753 624L1010 415','#abb19a',2);
    // Circular gas holders with roof seams and adjacent production sheds.
    s+=area('M359 287L427 279 631 310 653 341 634 369 405 344 362 326Z','#8c9684')+
      line('M349 319l52 31 244 24q20 0 23 -19','#b3bba2',6)+
      group(511,386,0,line('M0 0h81v-19h19','#556a5c',4)+line('M0 -1h80v-19h20','#c4c4a6',1.6));
    for(const [cx,cy,r] of [[685,336,16],[726,343,12],[748,363,9]]) {
      let radial='';
      for(let a=0;a<360;a+=45) radial+=group(0,0,a,line('M0 -2v-'+(r-3),'#718475',.8));
      s+=group(cx,cy,0,'<circle cx="4" cy="5" r="'+r+'" fill="#364e40" opacity=".5"/>'+
        '<circle r="'+r+'" fill="#b3b8a2" stroke="#536b5b" stroke-width="1.6"/>'+radial+
        '<circle r="2" fill="#d4d2b7"/>');
    }
    s+=label(513,365,5,'CASTING WORKS','#d4dcc1',8);
    for(let i=0;i<7;i++) s+=line('M'+(i*28)+' 0l-89 78','#c1c4a8',1,'opacity=".6"');
    return s;
  }

  function tree(x,y,r,variant) {
    const crown=['#547754','#638157','#577c59','#486d51'][variant];
    const tips='M0 -10L2 -6 4 -6 5 -3 8 -2 7 0 9 3 5 4 5 6 2 6 1 8 -1 7 -3 8 -4 5 -7 5 -6 2 -9 1 -7 -1 -8 -4 -5 -4 -4 -7 -2 -6Z';
    const conifer='<path d="'+tips+'" fill="'+crown+'" stroke="#355a42" stroke-width=".65"/>'+
      area('M0 -10L2 -6 1 -5 3 -2 1 -2 3 1 0 0 1 4 -2 2 -5 3 -4 0 -7 0 -5 -2 -6 -4 -3 -4 -3 -7 -1 -6Z','#83a16e')+
      area('M0 -8L0 -4 2 -2 0 -2 1 1 -1 -1 -3 0 -2 -2 -5 -2 -2 -3 -2 -5Z','#9cae76','opacity=".8"');
    const broadleaf=area('M-8 -1Q-10 -6 -5 -7Q-3 -12 2 -9Q7 -10 7 -5Q12 -1 8 2Q9 7 3 7Q-2 11 -5 7Q-11 6 -8 1Z',crown,'stroke="#365a44" stroke-width=".7"')+
      area('M-7 -2Q-9 -5 -4 -6Q-2 -10 2 -7Q5 -8 5 -5Q5 -2 3 -2Q2 1 0 0Q-3 2 -4 0Q-7 1 -7 -2Z','#85a16b')+
      line('M-5 -4q1 -2 3 -1m1 -2q2 -2 4 0','#a2b57c',.8);
    return group(fmt(x),fmt(y),0,'<g transform="scale('+fmt(r/8)+')">'+
      '<ellipse cx="4.8" cy="5.2" rx="9" ry="6.7" fill="#244334" opacity=".51"/>'+
      (variant===1?broadleaf:conifer)+'</g>');

  }

  function terrain(track) {
    const salt=track.id==='salt-quay', factory=track.id==='foundry';
    const nearRoad=(x,y,r) => track.points.some(p => (p.x-x)**2 + (p.y-y)**2 < (track.halfWidth+r+5)**2);
    const rng=randomStream(salt?1729:factory?88:310);
    let s=rect(0,0,1000,620,salt?'#49735a':factory?'#707f6d':'#5d795c');
    s+=salt?harbor():factory?industrial():forest();
    if(!salt) s+=rect(0,0,1000,620,'url(#am-meadow)');
    else s+=area('M0 0H955V467L825 550H697L668 526H377L167 429 121 429 54 416 0 408Z','url(#am-meadow)');
    const woods=salt?[
      [59,66,103,81,95],[189,81,69,61,44],[367,24,128,36,48],[537,89,71,37,35],
      [877,43,88,45,60],[895,198,39,41,25],[207,279,44,41,24],[366,276,35,40,22],
      [726,321,48,38,23],[167,405,65,17,16],[937,394,17,51,24]]:
      factory?[[185,382,99,65,33],[567,68,87,41,27],[720,401,91,48,23],[380,553,122,33,35]]:
      [[63,71,127,80,104],[194,99,99,91,110],[403,46,134,62,65],[898,87,125,90,91],
       [935,247,60,91,74],[419,307,85,41,58],[697,352,102,46,67],[129,495,80,42,43],
       [849,547,143,80,123],[493,568,105,62,58]];
    let trees=[];
    for (const [cx,cy,rx,ry,n] of woods) for(let i=0;i<n;i++){
      const angle=rng()*Math.PI*2,dist=Math.sqrt(rng());
      const x=cx+Math.cos(angle)*rx*dist,y=cy+Math.sin(angle)*ry*dist,r=3.8+rng()*5.1;
      if(!nearRoad(x,y,r+3)) trees.push({x,y,r,v:Math.floor(rng()*4)});
    }
    trees.sort((a,b)=>a.y-b.y);
    s+=trees.map(t=>tree(t.x,t.y,t.r,t.v)).join('');
    if(!salt) {
      const blocks=factory?[[39,51,63,21,0],[44,86,78,22,0],[143,24,45,28,0],
        [778,22,59,25,-18],[833,38,67,23,-18],[895,35,59,29,-18],
        [380,295,61,24,7],[471,321,64,28,7],[566,330,54,22,7],
        [62,512,57,20,21],[132,536,57,20,21],[837,519,60,26,-38],[893,551,77,24,-38]]
        :[[79,301,39,14,-9],[335,581,38,14,15],[395,594,39,14,15],[727,53,38,14,-13]];
      for(const [x,y,w,h,a] of blocks) if(!nearRoad(x+w/2,y+h/2,w*.56)) s+=roof(x,y,w,h,a);
    }
    return s+rect(0,0,1000,620,'url(#am-survey)');
  }

  function offsetEdge(p, width) {
    return {x:p.x+p.nx*width, y:p.y+p.ny*width};
  }

  function road(track) {
    const pts=track.points,w=track.halfWidth,n=pts.length;
    const route=pathFor(pts);
    let s=line(route,'#354f40',w*2+14,'stroke-linejoin="round"')+
      line(route,'#c4c1a2',w*2+5,'stroke-linejoin="round"')+
      line(route,'#353c39',w*2+1,'stroke-linejoin="round"')+
      line(route,'#424945',w*2-5,'stroke-linejoin="round"')+
      line(route,'url(#am-asphalt)',w*2-5,'stroke-linejoin="round"');
    // Use local turn angle to place kerbs at the inside edge of sustained bends.
    const curbs=[];
    for(let i=0;i<n;i++){
      const before=pts[(i+n-3)%n],after=pts[(i+3)%n],p=pts[i];
      const turn=before.nx*after.ny-before.ny*after.nx;
      const side=Math.abs(turn)>.21?Math.sign(turn):0;
      const last=curbs.at(-1);
      if(side && last && last.side===side && last.end===i-1) {
        last.points.push(offsetEdge(p,(w+.4)*side));last.end=i;
      } else if(side) curbs.push({side,end:i,points:[offsetEdge(p,(w+.4)*side)]});
    }
    for (const curb of curbs) {
      if(curb.points.length<4) continue;
      const d=pathFor(curb.points,false);
      s+=line(d,'#eee3c4',5.2)+line(d,'#bd644b',5.2,'stroke-dasharray="8 8"');
    }
    const st=pts[0],angle=Math.atan2(pts[1].y-st.y,pts[1].x-st.x)*180/Math.PI;
    s+=group(fmt(st.x),fmt(st.y),fmt(angle),rect(-4,-w,8,w*2,'url(#am-checks)'));
    // Grid-box paint lies toward the outer shoulder, clear of the racing line.
    for(let i=5;i<33;i+=4) {
      const p=pts[(n-i)%n],a=Math.atan2(-p.nx,p.ny)*180/Math.PI;
      const side=i%8===5?1:-1;
      s+=group(fmt(p.x),fmt(p.y),fmt(a),line('M-4 '+fmt(side*(w-8))+'h7v'+fmt(side*4),'#ded9bd',1.25,'opacity=".64"'));
    }
    return s;
  }

  function scale(track) {
    const unit=track.metersPerUnit||.55, len=50/unit;
    // Small single-ink offset backing keeps the legend legible on all three grounds.
    return group(26,596,0,'<g stroke="#263e34" stroke-linejoin="round" stroke-width="3" paint-order="stroke">'+
      '<path d="M0 -5v5h'+fmt(len)+'v-5" fill="none"/>'+
      '<text x="0" y="-10" font-size="10" font-family="monospace" fill="#f0ebd3">50 m</text></g>'+
      line('M0 -5v5h'+fmt(len)+'v-5','#e5e8cd',1.6))+
      group(966,584,0,'<path d="M0 -12l-6 15 6-4 6 4Z" fill="#e4e8cd" stroke="#304a3e" stroke-width="1.4"/><text text-anchor="middle" y="-18" fill="#f0ebd3" stroke="#304a3e" stroke-width="2" paint-order="stroke" font-size="11" font-weight="700" font-family="monospace">N</text>');
  }
  function car(ghost) {
    const fill=ghost?'#e2dfc9':'#ff743d';
    return '<g opacity="'+(ghost?.94:1)+'"><rect x="-9" y="-6.5" width="18" height="13" rx="4" fill="#23342f" opacity=".55"/>'+
      rect(-6,-5.1,4,10.2,'#26312f')+rect(4,-5.1,3,10.2,'#26312f')+
      '<path d="M-9 -3.7h8l6 .7 4 1.4v3.2L5 3-1 3.7h-8Z" fill="'+fill+'" stroke="#28362e" stroke-width="1.2"/>'+
      '<path d="M-3 -2.6h4l2 .8v3.6l-2 .8h-4l-1-.9v-3.4Z" fill="#3f5149"/>'+
      line('M-8 -3v6','#feefd3',1.3)+'</g>';
  }

  function create(svg, events) {
    let track,state, drag=null,referenceCache=null, resultCache=null;
    let handles=[],rails,gateEls,routeEl,refEl,playerEl,ghostEl,compactScale=0;
    // Set sizes in rendered CSS pixels on narrow viewports, even after rotation or resizing.
    function sizeHandles() {
      const width=svg.getBoundingClientRect().width;
      compactScale=width>0 && width<580 ? width/1000 : 0;
      const size=(normal,pixels)=>compactScale?pixels/compactScale:normal;
      for(const h of handles){
        h.querySelector('.hit').setAttribute('r',size(22,22));
        h.querySelector('.disc').setAttribute('r',size(11.6,9.5));
        h.querySelector('.num').setAttribute('font-size',size(14,12));
        h.querySelector('.focus').setAttribute('r',size(15.8,12.8));
      }
      if(state && rails) drawRail();
    }
    new ResizeObserver(sizeHandles).observe(svg);
    svg.setAttribute('viewBox','0 0 1000 620');
    svg.style.display='block';
    svg.style.width='100%';
    svg.style.height='auto';
    svg.style.touchAction='pan-y';
    svg.setAttribute('role','group');
    svg.setAttribute('aria-label','赛道走线图，选择并拖动弯点，也可用方向键调整');
    function clearDrag() {
      if(!drag) return;
      const old=drag;
      drag=null;
      if(svg.hasPointerCapture(old.pointer)) svg.releasePointerCapture(old.pointer);
      events.endEdit?.(old.i);
    }
    function pointOnSvg(e) {
      const ctm=svg.getScreenCTM();
      if(!ctm) return null;
      return new DOMPoint(e.clientX,e.clientY).matrixTransform(ctm.inverse());
    }
    function begin(e,i) {
      if(!state?.editable || e.button!==0 || drag) return;
      const p=pointOnSvg(e);
      if(!p) return;
      e.preventDefault();
      // Overlapping touch halos resolve to the closest visible disc.
      if(compactScale) {
        let best=Infinity;
        for(let k=0;k<track.gates.length;k++){
          const center=ApexEngine.gatePoint(track,k,state.offsets[k]);
          const distance=Math.hypot(p.x-center.x,p.y-center.y);
          if(distance<best){best=distance;i=k;}
        }
      }
      const start=state.offsets[i];
      events.select?.(i);
      handles[i].focus({preventScroll:true});
      events.beginEdit?.(i);
      drag={i,start,x:p.x,y:p.y,pointer:e.pointerId};
      svg.setPointerCapture(e.pointerId);
    }
    svg.addEventListener('pointermove', e=>{
      if(!drag || e.pointerId!==drag.pointer || !state.editable) return;
      const p=pointOnSvg(e);if(!p) return;
      const anchor=track.points[track.gates[drag.i].index];
      const delta=((p.x-drag.x)*anchor.nx+(p.y-drag.y)*anchor.ny)/ApexEngine.maxOffset(track);
      events.edit?.(drag.i,Math.max(-1,Math.min(1,drag.start+delta)));
    });
    for(const type of ['pointerup','pointercancel','lostpointercapture']) svg.addEventListener(type,e=>{
      if(drag?.pointer===e.pointerId) clearDrag();
    });
    function keys(e,i) {
      if(!state.editable) return;
      const steps={ArrowRight:.05,ArrowUp:.05,ArrowLeft:-.05,ArrowDown:-.05};
      if(e.key==='Enter'||e.key===' '){e.preventDefault();events.select?.(i);return;}
      if(!(e.key in steps)&&e.key!=='Home'&&e.key!=='End')return;
      e.preventDefault();e.stopPropagation();events.select?.(i);events.beginEdit?.(i);
      const offset=e.key==='Home'?-1:e.key==='End'?1:state.offsets[i]+steps[e.key]*(e.shiftKey?5:1);
      events.edit?.(i, Math.max(-1,Math.min(1,offset)));events.endEdit?.(i);
    }
    function setTrack(next) {
      clearDrag();track=next;state=null;referenceCache=resultCache=null;
      svg.innerHTML=defs+`<style>
        .apex-gate{cursor:grab;touch-action:none;outline:none}
        .apex-gate:active{cursor:grabbing}
        .apex-gate[aria-disabled=true]{cursor:default;pointer-events:none}
        .apex-gate .focus{opacity:0}
        #circuit-map .apex-gate:focus-visible{outline:none}
        .apex-gate:focus-visible .focus{opacity:1}
        .apex-gate:hover .disc{stroke:#ff9a63;stroke-width:3}
        .apex-gate.is-selected .disc{fill:#ff7846;stroke:#fff0cf;stroke-width:2.5}
        .apex-gate.is-selected .num{fill:#25362e}
      </style>`+
        '<g aria-hidden="true">'+terrain(track)+road(track)+scale(track)+'</g>'+
        '<g class="am-rails" aria-hidden="true"></g>'+
        '<path class="am-ref" fill="none" stroke="#e4e2c9" stroke-width="2.7" stroke-dasharray="5 5" opacity=".85" aria-hidden="true"/>'+
        '<path class="am-line" fill="none" stroke="#ff8550" stroke-width="3.5" stroke-linejoin="round" aria-hidden="true"/>'+
        '<g class="am-gates"></g><g class="am-ghost" pointer-events="none" aria-hidden="true">'+car(true)+'</g>'+
        '<g class="am-car" pointer-events="none" aria-hidden="true">'+car(false)+'</g>';
      rails=svg.querySelector('.am-rails');routeEl=svg.querySelector('.am-line');refEl=svg.querySelector('.am-ref');
      gateEls=svg.querySelector('.am-gates');playerEl=svg.querySelector('.am-car');ghostEl=svg.querySelector('.am-ghost');
      handles=track.gates.map((gate,i)=>{
        const h=document.createElementNS(ns,'g');
        h.setAttribute('class','apex-gate');h.setAttribute('role','slider');h.setAttribute('tabindex','0');
        h.setAttribute('aria-valuemin','-100');h.setAttribute('aria-valuemax','100');
        h.setAttribute('aria-label','弯点 '+(i+1)+' '+gate.name);
        h.innerHTML='<circle class="hit" r="22" fill="transparent"/><circle class="focus" r="15.8" stroke="#fff6cd" stroke-width="2.5" stroke-dasharray="3 2" fill="none"/>'+
          '<circle class="disc" r="11.6" fill="#f4ebd1" stroke="#344a3d" stroke-width="2"/>'+
          '<text class="num" dy=".36em" text-anchor="middle" font-family="Arial,sans-serif" font-size="14" font-weight="800" fill="#314b3d">'+(i+1)+'</text>';
        h.addEventListener('pointerdown',e=>begin(e,i));h.addEventListener('keydown',e=>keys(e,i));
        h.addEventListener('focus',()=>{if(state?.editable && state.selected!==i) events.select?.(i);});
        gateEls.append(h);return h;
      });
      sizeHandles();playhead(null,null);
    }
    function update(next) {
      const prior=state;state=next;
      if(!track)return;
      if(resultCache!==next.result){routeEl.setAttribute('d',pathFor(next.result.points));resultCache=next.result;}
      if(referenceCache!==next.reference){refEl.setAttribute('d',next.reference?pathFor(next.reference.points):'');referenceCache=next.reference;}
      for(let i=0;i<handles.length;i++){
        const h=handles[i],p=ApexEngine.gatePoint(track,i,next.offsets[i]);
        h.setAttribute('transform','translate('+xy(p)+')');h.classList.toggle('is-selected',i===next.selected);
        h.setAttribute('aria-valuenow',String(Math.round(next.offsets[i]*100)));h.setAttribute('aria-disabled',String(!next.editable));
        h.setAttribute('tabindex',next.editable?'0':'-1');
      }
      drawRail();
      if (prior?.editable!==next.editable || !prior || gateEls.getAttribute('opacity')===null) gateEls.setAttribute('opacity',next.editable?'1':'.35');
    }
    function drawRail() {
      const id=state.selected;
      if(!state.editable || id<0 || id>=handles.length) {rails.innerHTML='';return;}
      const p=track.points[track.gates[id].index];
      if(compactScale) {
        // On a phone the whole road can be narrower than the disc. Arrows describe
        // the editing direction and stay visible beyond the disc at either limit.
        const reach=ApexEngine.maxOffset(track)+13.5/compactScale;
        const wing=3.4/compactScale, tangent={x:p.ny*wing,y:-p.nx*wing};
        const ends=[-1,1].map(sign=>offsetEdge(p,sign*reach));
        let d='M'+xy(ends[0])+'L'+xy(ends[1]);
        ends.forEach((tip,k)=>{
          const base=offsetEdge(p,(k===0?-1:1)*(reach-wing));
          d+='M'+xy({x:base.x-tangent.x,y:base.y-tangent.y})+'L'+xy(tip)+'L'+xy({x:base.x+tangent.x,y:base.y+tangent.y});
        });
        rails.innerHTML=line(d,'#294539',3.6/compactScale,'stroke-linejoin="round"')+line(d,'#ffe5a6',1.7/compactScale,'stroke-linejoin="round"');
      }else {
        const a=ApexEngine.gatePoint(track,id,-1),b=ApexEngine.gatePoint(track,id,1);
        const t={x:p.ny*3.2,y:-p.nx*3.2};
        rails.innerHTML=line('M'+xy(a)+'L'+xy(b),'#f7d9a9',2,'stroke-dasharray="2.8 3"')+
          [a,b].map(end=>line('M'+xy({x:end.x-t.x,y:end.y-t.y})+'l'+xy({x:t.x*2,y:t.y*2}),'#ffe6bd',2)).join('');
      }
    }
    function playhead(pose,ghost) {
      for(const [el,p] of [[ghostEl,ghost],[playerEl,pose]]){
        if(!el) continue;
        el.setAttribute('visibility',p?'visible':'hidden');
        if(p)el.setAttribute('transform','translate('+xy(p)+') rotate('+fmt(p.angle*180/Math.PI)+')');
      }
    }
    return {setTrack,update,playhead};
  }
  globalThis.ApexMap={create};
})();

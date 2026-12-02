/* Hand-built woodcut plates. The same coordinates are replayed at the screen's resolution. */
function drawHarbour(canvas, act) {
  if (!canvas) return;
  const ctx=canvas.getContext('2d');
  const W=600,H=280, dpr=Math.min(devicePixelRatio||1,2);
  canvas.width=W*dpr; canvas.height=H*dpr; ctx.scale(dpr,dpr);
  const ink='#153b42', shade='#1b4950', line='#b3c9ac', bright='#e6dbc0', sun='#e6a879';
  ctx.fillStyle=ink;ctx.fillRect(0,0,W,H);ctx.lineJoin='round';ctx.lineCap='round';
  let seed=149+act*79; function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
  function path(points,color=line,width=1,fill=null) {
    ctx.beginPath();points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));
    if(fill){ctx.closePath();ctx.fillStyle=fill;ctx.fill();}if(color){ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();}
  }
  function seg(x,y,x2,y2,color,width){path([[x,y],[x2,y2]],color,width);}
  function oval(x,y,rx,ry,col,fill=null,width=1){ctx.beginPath();ctx.ellipse(x,y,rx,ry,0,0,Math.PI*2);if(fill){ctx.fillStyle=fill;ctx.fill();}if(col){ctx.strokeStyle=col;ctx.lineWidth=width;ctx.stroke();}}
  const orbX=[461,401,485][act], orbY=[65,56,57][act];
  // Scored sky, with a generous halo around the disc.
  for(let i=0;i<330;i++){const x=rand()*W,y=12+rand()*157;if(Math.hypot(x-orbX,y-orbY)>54)seg(x,y,x+rand()*10+1,y-1,'#568080',0.65);}
  oval(orbX,orbY,32,32,null,sun);for(let i=0;i<10;i++){const y=orbY+3*i-9, dx=Math.sqrt(Math.max(0,32**2-(y-orbY)**2));seg(orbX-dx,y,orbX+dx,y-0.5,'#986e59',0.55);}
  for(let i=0;i<3;i++)oval(orbX,orbY,37+i*5,37+i*5,'#597773',null,0.6);
  function roof(x,y,w,h,steep=11) {
    path([[x,y],[x+2,y-h],[x+w*.44,y-h-steep],[x+w,y-h+1],[x+w,y]],line,1,shade);
    seg(x+3,y-h,x+w*.44,y-h-steep+3,bright,1);seg(x+w*.44,y-h-steep+3,x+w-1,y-h+3,line,1);
    for(let xx=x+5;xx<x+w-2;xx+=5)seg(xx,y-h+5,xx-1,y, '#628582',0.6);
    for(let xx=x+8;xx<x+w-5;xx+=10){path([[xx,y-h+7],[xx+4,y-h+7],[xx+4,y-h+14],[xx,y-h+14]],null,0,ink);seg(xx,y-h+8,xx,y-h+13,bright,0.7);}
  }
  function tower(x,y,h) {
    path([[x-8,y],[x-5,y-h+14],[x+5,y-h+14],[x+9,y]],bright,1.1,shade);
    path([[x-8,y-h+14],[x-8,y-h+3],[x,y-h-5],[x+8,y-h+3],[x+8,y-h+14]],line,1,ink);
    seg(x-5,y-h+5,x+5,y-h+5,bright,1.4);seg(x,y-h+3,x,y-h+14,bright,1);seg(x,y-h-6,x,y-h-15,line,1);
    for(let i=0;i<h-21;i+=5)seg(x-5,y-h+18+i,x+4,y-h+16+i,line,.7);
  }
  for(let r=0;r<3;r++){
    let shape=[[0,190]];for(let x=0;x<=610;x+=9)shape.push([x,141+r*9+Math.sin(x*.023+r)*8+rand()*6]);shape.push([610,194]);path(shape,'#779490',.8,shade);
  }
  for(let n=0;n<13;n++){const x=n*50+rand()*9;roof(x,171+rand()*5,23+rand()*27,8+rand()*11);}
  // Waterfront runs in perspective from the far wall to the lower right corner.
  path([[0,175],[184,173],[268,177],[421,174],[600,164],[600,280],[0,280]],null,0,ink);
  for(let i=0;i<410;i++){
    const y=174+rand()*102,x=rand()*W,l=3+rand()*((y-174)*.41+6);
    path([[x,y],[x+l*.5,y+.5],[x+l,y-0.7]],i%6===0?line:'#55807f',i%7===0?1.05:.65);
  }
  if(act===0){
    roof(28,171,70,33); roof(101,171,44,21); tower(182,173,60);
    // Loading crane and diagonal stay.
    path([[255,173],[263,115],[269,115],[275,173]],bright,1,shade);
    path([[260,118],[211,84],[210,78],[290,114],[287,119],[267,115]],bright,1.3,ink);
    for(let a=0;a<7;a++){let x=214+a*9;seg(x,83+a*4,x+6,89+a*3.5,line,.8);}
    seg(211,82,211,123,line,.9);path([[208,122],[209,127],[213,127],[215,124]],bright,1.2);
    // Passenger ferry with pilot house and deck fittings.
    path([[181,208],[207,211],[342,207],[372,198],[361,216],[334,224],[218,227],[196,223]],bright,1.5,shade);
    path([[209,209],[223,196],[322,191],[347,199],[342,207]],line,1,ink);
    path([[224,195],[230,179],[304,176],[320,191]],bright,1.1,shade);
    seg(224,180,310,175,bright,1.7);
    for(let x=233;x<=302;x+=10)path([[x,182],[x+6,182],[x+6,189],[x,190]],line,.8,ink);
    path([[262,178],[263,166],[273,165],[275,177]],line,1,ink);
    for(let i=0;i<9;i++)seg(209+i*13,216,218+i*13,215.4,line,.9);
    path([[0,190],[73,183],[134,185],[113,191],[0,199]],bright,1,shade);
    for(let x=9;x<115;x+=23)seg(x,196-x*.065,x,211-x*.08,line,2);
  } else if(act===1){
    path([[26,187],[160,164],[369,164],[425,179],[212,190]],bright,1.2,shade);
    for(let i=0;i<4;i++){let x=130+i*57;path([[x,171],[x+5,125],[x+13,125],[x+19,169]],bright,1.3,ink);seg(x+8,127,x+11,167,line,1);}
    for(let j=0;j<3;j++){for(let i=0;i<10;i++)seg(144+j*57,136+i*3,191+j*57,136+i*3,line,.8);}
    seg(126,125,320,125,bright,2);seg(119,131,329,131,line,1);
    for(let i=0;i<86;i++){let x=rand()*188+137,y=170+rand()*21;seg(x,y,x-6,y+rand()*6,line,.65);}
    roof(357,174,65,36);tower(421,171,52);
  } else {
    roof(42,171,55,42);roof(105,172,50,35);roof(164,173,56,43);
    roof(227,174,109,50,21);tower(282,124,55);
    roof(346,172,62,35);roof(418,169,47,31);
    for(let x=238;x<325;x+=15){path([[x,149],[x+4,144],[x+8,149],[x+8,162],[x,162]],sun,1,ink);seg(x+4,148,x+4,162,sun,.8);}
    for(let i=0;i<65;i++){let x=220+rand()*117,y=178+rand()*49;seg(x,y,x+rand()*10,y,sun,.6);}
  }
  path([[0,270],[55,252],[152,259],[235,280],[0,280]],line,1,shade);
  for(let i=0;i<78;i++){const x=rand()*201,y=258+rand()*23;if(y>275-x*.2&&y>250+x*.1)seg(x,y,x+8,y-3,line,.5);}
  for(let i=0;i<5;i++){const x=30+i*151+rand()*15,y=34+rand()*50;path([[x-5,y-2],[x,y],[x+5,y-3]],line,.9);}
}

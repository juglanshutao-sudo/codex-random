/* Original cabinet artwork. All coordinates are drawn locally on Canvas. */
(function(root) {
'use strict';
function polygon(ctx, points, fill, stroke, width=1) {
  ctx.beginPath(); points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));
  ctx.closePath(); if(fill){ctx.fillStyle=fill;ctx.fill();} if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=width;ctx.stroke();}
}
function line(ctx,points,color,width=1) {
  ctx.beginPath();points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));
  ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();
}
function rng(seed) {return ()=>{seed=(1664525*seed+1013904223)>>>0;return seed/4294967296;};}
function gem(ctx,x,y,size,seed=18) {
  ctx.save();ctx.translate(x,y);ctx.scale(size/100,size/100);
  const outline=[[12,39],[29,13],[61,3],[83,18],[94,49],[82,73],[53,94],[24,81],[7,60]];
  const faces=[[[0,1,9],'#f5ad29'],[[1,2,10,9],'#ffe39b'],[[2,3,10],'#f7bf5b'],[[3,4,11,10],'#e89a29'],[[4,5,11],'#a95219'],[[5,6,12,11],'#b45b15'],[[6,7,12],'#9b4916'],[[7,8,9,12],'#d5751d'],[[8,0,9],'#e58f20'],[[9,10,11,12],'#efa22a']];
  const vertices=outline.concat([[28,38],[63,23],[73,54],[49,74]]);
  polygon(ctx,outline,'#d47821','#503b26',2.3);
  for(const [ids,color] of faces) polygon(ctx,ids.map(i=>vertices[i]),color,'#815224',.65);
  ctx.save();polygon(ctx,outline);ctx.clip();const roll=rng(seed);
  for(let i=0;i<350;i++){const a=roll()*100,b=roll()*95;ctx.fillStyle=i%3?'rgba(114,51,8,.13)':'rgba(255,249,190,.38)';ctx.fillRect(a,b,roll()*3+.5,roll()*1.5+.3);}
  for(let i=0;i<13;i++){const a=24+roll()*56,b=25+roll()*45;
    line(ctx,[[a,b],[a+4,b-2],[a+9,b-8],[a+13,b-10]],i%3?'rgba(116,60,12,.44)':'#ffdf7d',.64);}
  // Fine parallel lithographic strokes follow the dimmer face.
  for(let i=0;i<19;i++)line(ctx,[[49+i*2.3,92-i*.5],[57+i*2.3,76-i*.5]],'rgba(95,44,15,.38)',.75);
  ctx.restore();
  line(ctx,[[14,42],[30,17],[58,7]],'#fff0ae',2);
  line(ctx,[[32,39],[58,28]],'#ffed9a',1.1);
  ctx.restore();
}
function crystal(ctx,x,y,s) {
  ctx.save();ctx.translate(x,y);ctx.scale(s/100,s/100);
  for(const [a,b,h,lean] of [[19,81,34,-11],[34,75,55,-9],[50,82,70,6],[66,85,50,15],[77,86,32,15]]){
    const w=h*.18,tip=[a+lean,b-h];
    polygon(ctx,[[a-w,b-6],[tip[0]-w*.5,tip[1]+12],tip,[a+w,b-9],[a+2,b+1]],'#b295cc','#544967',1.2);
    polygon(ctx,[tip,[a+w,b-9],[a+2,b+1],[a+1,b-10]],'#796581');
    line(ctx,[tip,[a+1,b-12]],'#e9cbed',1.5);
  }ctx.restore();
}
function keeper(ctx,x,y,s) {
  ctx.save();ctx.translate(x,y);ctx.scale(s/100,s/100);
  ctx.fillStyle='#171e20';ctx.beginPath();ctx.ellipse(51,82,30,7,0,0,Math.PI*2);ctx.fill();
  polygon(ctx,[[29,76],[41,51],[60,51],[73,77],[57,84],[39,82]],'#dcd7ba','#283238',2);
  polygon(ctx,[[47,59],[55,58],[54,77],[45,77]],'#bc703c');
  polygon(ctx,[[29,47],[31,29],[40,19],[56,15],[69,24],[74,46],[66,59],[38,60]],'#e9dab3','#242c2e',2.5);
  polygon(ctx,[[34,42],[68,38],[69,48],[61,54],[42,54],[35,50]],'#294241');
  line(ctx,[[40,45],[51,43]],'#a7d2c8',3);
  polygon(ctx,[[24,41],[43,35],[70,33],[78,36],[76,40],[30,45]],'#efbf6f','#453c33',1.8);
  ctx.restore();
}
function seal(ctx,x,y,s,used) {
  ctx.save();ctx.translate(x,y);ctx.scale(s/100,s/100);
  const outline=[[50,15],[75,25],[84,50],[74,74],[50,84],[26,73],[16,49],[26,25]];
  polygon(ctx,outline,used?'#80612b':'#343e3c','#e5ba67',3.6);
  polygon(ctx,[[50,24],[77,49],[50,76],[24,50]],null,'#c79b54',1.7);
  if(used)line(ctx,[[37,49],[46,58],[65,38]],'#fff0aa',4);
  else {ctx.strokeStyle='#c39b60';ctx.lineWidth=1.8;ctx.beginPath();ctx.arc(50,50,8,0,Math.PI*2);ctx.stroke();}
  ctx.restore();
}
function floor(ctx,x,y,s,seed,warning,grown,wall) {
  const roll=rng(seed+8362);ctx.save();ctx.translate(x,y);ctx.scale(s/100,s/100);
  ctx.fillStyle=wall?'#26302e':grown?'#554759':warning?'#4b444c':['#394540','#3b4540','#38433f','#3e4841'][seed%4];
  ctx.fillRect(.6,.6,98.8,98.8);
  if(wall){
    // Carved strata are traversability cues on the warehouse masonry.
    for(let j=0;j<4;j++){let h=13+j*22;const start=roll()*20;
      line(ctx,[[0,h],[16+start,h-3],[37+start,h+5],[69,h+3],[100,h+8]],'#37433b',2);
      line(ctx,[[0,h+3],[16+start,h],[37+start,h+8],[69,h+6],[100,h+11]],'#212c27',1.4);}
    line(ctx,[[1,98],[99,98],[99,1]],'#17231f',3);
  }else{
    for(let i=0;i<8;i++){ctx.fillStyle='rgba(222,223,191,.14)';ctx.fillRect(7+roll()*84,7+roll()*84,1.5,1.4);}
    if(warning){ctx.setLineDash([4,5]);ctx.strokeStyle='#aa8caf';ctx.lineWidth=1.6;ctx.strokeRect(5,5,90,90);ctx.setLineDash([]);}
  }
  ctx.restore();
}
function fit(canvas,w,h) {
  const ratio=Math.min(window.devicePixelRatio||1,2);canvas.width=Math.round(w*ratio);canvas.height=Math.round(h*ratio);
  const ctx=canvas.getContext('2d');ctx.setTransform(ratio,0,0,ratio,0,0);return ctx;
}
function plate(canvas) {
  const w=canvas.clientWidth,h=canvas.clientHeight;if(!w||!h)return;
  const c=fit(canvas,w,h), center=w*.55, s=Math.min(w*.49,h*.99), roll=rng(410);
  c.fillStyle='#e9ddc1';c.fillRect(0,0,w,h);
  for(let i=0;i<2400;i++){c.fillStyle=i%2?'#dfd1b6':'#eee3ce';c.fillRect(roll()*w,roll()*h,.9,.9);}
  c.strokeStyle='#c6b79a';c.lineWidth=.65;
  for(let i=0;i<7;i++){c.beginPath();for(let j=0;j<=90;j++){const a=j*Math.PI/45;
    const r=(.43+i*.055)*(1+.06*Math.sin(a*4+.5)+.04*Math.cos(a*3));const x=center+Math.cos(a)*s*r*1.4,y=h*.54+Math.sin(a)*s*r*.78;
    j?c.lineTo(x,y):c.moveTo(x,y);}c.stroke();}
  c.save();c.translate(center,h*.48);c.rotate(-.19);gem(c,-s*.5,-s*.48,s,57);c.restore();
  gem(c,center-s*.66,h*.55,s*.41,28);
  c.fillStyle='#615843';c.font='9px monospace';c.fillText('A.01',13,19);
  line(c,[[13,h-15],[60,h-15]],'#645c49');for(let i=0;i<6;i++)line(c,[[13+i*9.4,h-15],[13+i*9.4,h-19-(i%5===0?3:0)]],'#645c49');
}
root.VaultArt={gem,crystal,keeper,seal,floor,fit,plate};
})(globalThis);

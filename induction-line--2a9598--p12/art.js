// Original line engravings drawn in card coordinates. No network resources.
function engrave(canvas, suit) {
  const ctx=canvas.getContext('2d'), scale=3;
  const W=100,H=98;
  canvas.width=W*scale; canvas.height=H*scale; ctx.scale(scale,scale);
  const ink=['#9a4628','#384867','#31665b'][suit];
  ctx.strokeStyle=ink; ctx.fillStyle=ink; ctx.lineJoin='round'; ctx.lineCap='round'; ctx.lineWidth=.85;
  function line(points,fill=false) {
    ctx.beginPath(); points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));
    if(fill){ctx.closePath();ctx.fill();} else ctx.stroke();
  }
  function arc(x,y,r,from=0,to=Math.PI*2) {ctx.beginPath();ctx.arc(x,y,r,from,to);ctx.stroke();}
  function star(x,y,r) {line([[x,y-r],[x+r*.23,y-r*.2],[x+r,y],[x+r*.23,y+r*.18],[x,y+r],[x-r*.2,y+r*.2],[x-r,y],[x-r*.2,y-r*.2]],true);}
  for(const [x,y,r] of [[17,15,2.8],[81,24,2.5],[10,48,1.5],[88,58,3],[72,7,1.7],[23,76,1.5]])star(x,y,r);
  for(let i=0;i<19;i++){let x=6+(i*17)%86,y=6+(i*29)%67;if(Math.hypot(x-50,y-43)>32)arc(x,y,.45);}
  const X=50,Y=40;
  ctx.save();ctx.translate(X,Y);
  if(suit===0){
    for(let i=0;i<24;i++){
      const a=i*Math.PI/12;ctx.save();ctx.rotate(a);
      if(i%2){ctx.beginPath();ctx.moveTo(-1,-18);ctx.bezierCurveTo(-6,-23,2,-26,0,-32);ctx.bezierCurveTo(7,-24,1,-22,2,-18);ctx.stroke();}
      else line([[-2.6,-18],[0,-34],[2.6,-18]]);
      ctx.restore();
    }
    arc(0,0,17);arc(0,0,15);
    for(const x of [-7,7]){line([[x-4,-3],[x,-5],[x+4,-2]]);arc(x,-1,3,.1,Math.PI-.12);arc(x,0,1);}
    line([[0,-4],[-2,4],[1,5],[3,4]]);line([[-5,8],[0,9],[5,8]]);arc(0,8,3,.15,Math.PI-.15);
  } else if(suit===1) {
    arc(0,0,31);ctx.setLineDash([1.2,2.5]);arc(0,0,34);ctx.setLineDash([]);
    ctx.beginPath();ctx.moveTo(8,-28);ctx.bezierCurveTo(-38,-20,-30,35,13,28);
    ctx.bezierCurveTo(4,24,-3,19,-6,12);ctx.lineTo(-2,10);ctx.lineTo(-7,8);ctx.lineTo(-5,6);
    ctx.lineTo(-10,4);ctx.lineTo(-5,0);ctx.bezierCurveTo(-11,-11,-2,-25,8,-28);ctx.stroke();
    for(let i=0;i<6;i++){ctx.beginPath();ctx.moveTo(2-i*2,-25+i*1.4);ctx.bezierCurveTo(-26-i,-10,-22-i,17,4-i*2,25-i);ctx.stroke();}
    line([[-15,-6],[-12,-7],[-8,-5]]);arc(-12,-5,2,0,Math.PI);
    star(12,-8,6);star(19,7,3.5);star(7,12,2.4);
  } else {
    arc(0,0,22);arc(0,0,24);ctx.setLineDash([1,2.5]);arc(0,0,32);ctx.setLineDash([]);
    for(let i=0;i<8;i++){
      const length=i%2?24:35;ctx.save();ctx.rotate(i*Math.PI/4);
      line([[0,0],[-4.6,-7],[0,-length],[4.6,-7],[0,0]]);
      line([[0,0],[0,-length],[4.6,-7]],true);ctx.restore();
    }
    star(-26,-23,4);star(26,22,4);
  }
  ctx.restore();
  // Low hills and their etched contours, different for each house.
  for(let i=0;i<7;i++){
    const y=80+i*2;ctx.beginPath();ctx.moveTo(2,y+3);
    ctx.bezierCurveTo(18,y+6,23,y-12+suit*2,36,y-4);ctx.bezierCurveTo(52,y+6,53,y-4,65,y-5);
    ctx.bezierCurveTo(78,y-7,81,y+4,98,y-2);ctx.stroke();
  }
}
function celestial(canvas) {
 const rect=canvas.getBoundingClientRect(),w=rect.width,h=rect.height;if(!w||!h)return;
 const ctx=canvas.getContext('2d');canvas.width=w*2;canvas.height=h*2;ctx.scale(2,2);
 ctx.strokeStyle='rgba(176,181,175,.20)';ctx.fillStyle='rgba(210,190,141,.56)';ctx.lineWidth=.6;
 const x=w*.85,y=h*.71,rad=Math.min(w*.33,165);
 for(const r of [.32,.46,.68,.78,.91,1,1.04]){ctx.beginPath();ctx.arc(x,y,rad*r,0,Math.PI*2);ctx.stroke();}
 for(let i=0;i<96;i++){let a=i*Math.PI/48;const r=(i%8===0?.78:i%4===0?.93:.98);
 ctx.beginPath();ctx.moveTo(x+Math.cos(a)*rad*r,y+Math.sin(a)*rad*r);ctx.lineTo(x+Math.cos(a)*rad*1.04,y+Math.sin(a)*rad*1.04);ctx.stroke();}
 for(let i=0;i<4;i++){ctx.beginPath();ctx.ellipse(x,y,rad*1.5,rad*.30,i*.54+0.14,0,Math.PI*2);ctx.stroke();}
 for(let i=0;i<50;i++){const px=(i*173.4+9)%w,py=(i*67.34+4)%h;ctx.beginPath();ctx.arc(px,py,i%7===0?1.6:.75,0,Math.PI*2);ctx.fill();}
}

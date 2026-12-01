import { WIDTH, rowFor } from "./folio.js";

function face(ctx, points, color) {
  ctx.fillStyle=color;
  ctx.beginPath();
  points.forEach(([x,y],i)=> i ? ctx.lineTo(x,y) : ctx.moveTo(x,y));
  ctx.closePath();
  ctx.fill();
}

export function drawBook(canvas, master, state) {
  const ctx=canvas.getContext("2d");
  ctx.clearRect(0,0,canvas.width,canvas.height);
  const {count, pitch, side, fan, fault, slot}=state;
  const f = fan/100;
  const span = 920;
  const tall = 28 + 188 * f * Math.min(1.35, count*pitch/45);
  const x = 94, y=279-tall*.25, tilt = -65, dx = 79, dy = -106;
  ctx.save();
  ctx.translate(30,10);
  ctx.filter="blur(12px)";
  face(ctx, [[x+5,y+tall+15],[x+span,y+tilt+tall+22],[x+span+dx,y+tilt+tall+dy+22],[x+dx,y+tall+dy+15]],"#4d57495e");
  ctx.restore();
  const top=(px,py)=>[x+px*span+py*dx,y+px*tilt+py*dy];
  const lift=(point,amount)=>[point[0],point[1]+amount];
  const a=top(0,0), b=top(1,0), c=top(1,1), d=top(0,1);
  const base=[a,b,c,d].map(v=>lift(v,tall));
  face(ctx,base.map(v=>[v[0],v[1]+9]),"#623a2f");
  face(ctx,[base[0],base[1],lift(base[1],9),lift(base[0],9)],"#a7563d");
  face(ctx,[base[1],base[2],lift(base[2],9),lift(base[1],9)],"#693c31");
  face(ctx,[b,c,base[2],base[1]],"#caba91");
  ctx.strokeStyle="#877c62";ctx.lineWidth=.7;
  for(let i=1;i<count;i++){
    const t=tall*i/count;
    ctx.beginPath();ctx.moveTo(b[0],b[1]+t);ctx.lineTo(c[0],c[1]+t);ctx.stroke();
  }
  ctx.save();
  ctx.setTransform(1,tilt/span,0,1,x,y);
  ctx.fillStyle="#d7c8a3";ctx.fillRect(0,0,span,tall);
  const band=master.height/count;
  const stripe=tall/count;
  for(let i=0;i<count;i++){
    let leaf=side==="front"?i:count-i-1;
    if(fault && leaf===slot) leaf++;
    else if(fault && leaf===slot+1) leaf--;
    const sourceY=(rowFor(side,leaf,count)+1)*band;
    const lit=f>0 ? Math.max(1,Math.round(band*f)) : 0;
    const paper=(28/count)*(1-f) + .28;
    if(lit) ctx.drawImage(master,0,sourceY-lit,WIDTH,lit,0,i*stripe,span,Math.max(.1,stripe-paper+.15));
    ctx.fillStyle=f===0?(i%2?"#bca981":"#eee3c5"):"#f8e8c466";
    ctx.fillRect(0,(i+1)*stripe-paper,span,Math.min(paper,stripe));
  }
  ctx.restore();
  const cap=[a,b,c,d].map(v=>lift(v,-7));
  face(ctx,cap,"#8f4637");
  face(ctx,[cap[1],cap[2],c,b],"#5f382d");
  face(ctx,[cap[0],cap[1],b,a],"#773c2c");
  ctx.save();
  // Coordinates on the cloth board, with the title along the head-to-tail axis.
  ctx.transform(span/900,tilt/900,-dx/160,-dy/160,...cap[3]);
  ctx.strokeStyle="#c38b67";
  ctx.lineWidth=1.7;
  ctx.strokeRect(15,9,870,141);ctx.strokeRect(21,14,858,131);
  ctx.strokeStyle="#b37b5e";ctx.lineWidth=1;
  for(let i=0;i<15;i++){
    ctx.beginPath();ctx.moveTo(34,28+i*7.2);ctx.lineTo(40,28+i*7.2);ctx.stroke();
  }
  ctx.textAlign="center";ctx.fillStyle="#e1b998";ctx.font="22px Georgia";
  ctx.fillText("E D G E   F O L I O",450,83);
  ctx.beginPath();ctx.moveTo(397,98);ctx.lineTo(503,98);ctx.stroke();
  ctx.restore();
}

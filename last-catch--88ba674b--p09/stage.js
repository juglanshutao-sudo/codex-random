(function(){
'use strict';
const E=Trapeze, gold='#ffc27b', mint='#8cddc6';
const canvas=document.querySelector('#scene'), cx=canvas.getContext('2d');
function stroke(points,color,width=1,dash=[]){
  cx.beginPath(); cx.setLineDash(dash); cx.lineWidth=width; cx.strokeStyle=color;
  points.forEach(([x,y],i)=>i?cx.lineTo(x,y):cx.moveTo(x,y)); cx.stroke();cx.setLineDash([]);
}
function poly(points,color){cx.beginPath();points.forEach(([x,y],i)=>i?cx.lineTo(x,y):cx.moveTo(x,y));cx.closePath();cx.fillStyle=color;cx.fill();}
function ellipse(x,y,rx,ry,col){cx.beginPath();cx.ellipse(x,y,rx,ry,0,0,Math.PI*2);cx.fillStyle=col;cx.fill()}
function star(x,y,r,col){poly([[x,y-r],[x+r*.22,y-r*.22],[x+r,y],[x+r*.22,y+r*.22],[x,y+r],[x-r*.22,y+r*.22],[x-r,y],[x-r*.22,y-r*.22]],col)}
function scenery(w,h,act){
  const grad=cx.createRadialGradient(w*.53,h*.41,4,w*.5,h*.55,w*.69);
  grad.addColorStop(0,'#34454a');grad.addColorStop(.56,'#203139');grad.addColorStop(1,'#111d27');
  cx.fillStyle=grad;cx.fillRect(0,0,w,h);
  // Painted beams, distant skyline, stars and an etched crescent stay still.
  const moon=[.73,.27,.74,.23][act]*w, my=h*.26, mr=Math.min(w*.038,h*.1);
  cx.save();cx.translate(moon,my);cx.strokeStyle='#9f9273';cx.lineWidth=.65;
  for(const k of [1.18,1.27]){cx.beginPath();cx.arc(0,0,mr*k,.15,Math.PI*1.82);cx.stroke()}
  cx.beginPath();cx.arc(0,0,mr,0,2*Math.PI);cx.fillStyle='#cfb789';cx.fill();
  cx.beginPath();cx.arc(mr*.38,-mr*.23,mr*.87,0,2*Math.PI);cx.fillStyle='#304147';cx.fill();cx.restore();
  for(let i=0;i<80;i++){const x=((i*479+89)%997)/997*w,y=((i*i*27+i*41+17)%673)/673*h*.73+h*.045;
    if(i%9===0)star(x,y,1.4+h*.004,'#b6ab91');else ellipse(x,y,.6,.6,'#b6af95');}
  for(const side of [0,1]){
    const x=w*(side?.89:.11);
    poly([[x,0],[w*(side?.37:.19),h*.92],[w*(side?.77:.65),h*.92]],'#d2bd9010');
  }
  for(let i=0;i<16;i++){const x=i*w/14-w*.04,base=h*.90,peak=h*(.75+.09*Math.sin(i*2.3));
    poly([[x-w*.056,base],[x,peak],[x+w*.056,base]],'#23343b');
    stroke([[x,peak],[x,peak-9],[x+6,peak-7],[x,peak-6]],'#63706c',.8);}
  // Heavy striped tent shoulders and scalloped gold fringe.
  for(let i=0;i<22;i++){
    const a=i*w/22,b=(i+1)*w/22,ya=h*(.038+.105*Math.pow(Math.abs(2*a/w-1),1.5)),yb=h*(.038+.105*Math.pow(Math.abs(2*b/w-1),1.5));
    cx.beginPath();cx.moveTo(a-1,0);cx.lineTo(b+1,0);cx.lineTo(b,yb);cx.quadraticCurveTo((a+b)/2,Math.max(ya,yb)+h*.030,a,ya);cx.closePath();
    cx.fillStyle=i%2?'#61413c':'#8a5346';cx.fill();
    cx.beginPath();cx.moveTo(a,ya);cx.quadraticCurveTo((a+b)/2,Math.max(ya,yb)+h*.030,b,yb);cx.strokeStyle='#d5b57b';cx.lineWidth=1.5;cx.stroke();
  }
  for(let side=0;side<2;side++){cx.save();if(side){cx.translate(w,0);cx.scale(-1,1);}
    cx.beginPath();cx.moveTo(0,0);cx.lineTo(w*.12,0);cx.bezierCurveTo(w*.115,h*.18,w*.045,h*.35,w*.031,h*.49);cx.quadraticCurveTo(w*.057,h*.7,w*.064,h);cx.lineTo(0,h);cx.closePath();cx.fillStyle='#683f39';cx.fill();
    for(let j=1;j<5;j++){cx.beginPath();cx.moveTo(w*.022*j,0);cx.bezierCurveTo(w*.018*j,h*.27,w*.008*j,h*.4,w*.006*j,h*.49);cx.quadraticCurveTo(w*.008*j,h*.75,w*.012*j,h);cx.strokeStyle=j%2?'#925a49':'#3f3434';cx.lineWidth=2;cx.stroke()}
    stroke([[0,h*.49],[w*.032,h*.47],[w*.04,h*.53]],'#d3ab6c',2);cx.restore();}
  // Woven net in the foreground.
  const netY=x=>h*(.846+.076*Math.sin(Math.PI*x/w));
  for(let j=0;j<5;j++){const p=[];for(let k=0;k<=36;k++){const x=w*k/36;p.push([x,netY(x)+j*h*.019]);}stroke(p,j?'#58615e':'#a49474',j?.7:1.5);}
  for(let k=-1;k<41;k++){const x=k*w/38;stroke([[x,netY(x)],[x+w*.025,netY(x+w*.025)+h*.076]],'#73736a',.6);stroke([[x,netY(x)],[x-w*.025,netY(x-w*.025)+h*.076]],'#73736a',.6);}
  for(let k=0;k<39;k++){const x=w*k/37, y=h*(1.021-.018*Math.sin(k*4.8));ellipse(x,y,w*.018,h*.052,'#111c22');ellipse(x,y-h*.037,w*.008,h*.023,'#111c22');}
}
function flyer(p,angle=0){
  cx.save();cx.translate(p.x,p.y);cx.rotate(angle);cx.lineCap='round';cx.lineJoin='round';
  stroke([[0,0],[-6,-1],[-12,7],[-14,16]],gold,3);stroke([[-12,6],[-20,0],[-22,-9]],gold,3.1);
  poly([[-16,5],[-9,7],[-12,18],[-20,18]],'#eaa668');ellipse(-14,0,4.3,4.5,'#ffe4a8');
  stroke([[-16,17],[-20,25],[-32,25]],gold,3.5);stroke([[-16,17],[-12,28],[-18,34]],gold,3.5);
  stroke([[-20,10],[-28,14],[-32,10]],'#ce7966',2.4);star(0,0,3.6,'#ffdea0');cx.restore();
}
function catcher(p,open){
  const side=1, h=E.wrist(p,open,side);
  cx.save();cx.lineCap='round';cx.lineJoin='round';
  stroke([[p.x-8,p.y-46],[p.x-13,p.y-40],[p.x-3,p.y-29],[p.x+3,p.y-22]],mint,3.5);
  stroke([[p.x+8,p.y-46],[p.x+12,p.y-40],[p.x+5,p.y-33],[p.x-2,p.y-28]],mint,3.5);
  poly([[p.x-6,p.y-32],[p.x+3,p.y-34],[p.x+7,p.y-21],[p.x-1,p.y-17]],'#65b7a8');
  ellipse(p.x+4,p.y-14,4.5,4.8,'#b2f2d7');
  stroke([[p.x-1,p.y-23],[p.x-6,p.y-13],[h.x,h.y]],mint,3.4);
  stroke([[p.x+6,p.y-21],[p.x+14,p.y-16],[open?p.x+8:p.x+10,open?p.y-3:p.y-23]],mint,3.1);
  ellipse(h.x,h.y,3.2,3.2,'#c4f8db');cx.restore();
}
function draw(index,tick,s,windows,phase){
  const rect=canvas.getBoundingClientRect();if(!rect.width||!rect.height)return;
  const dpi=Math.min(window.devicePixelRatio||1,2),w=rect.width,h=rect.height;
  if(canvas.width!==Math.round(w*dpi)||canvas.height!==Math.round(h*dpi)){canvas.width=Math.round(w*dpi);canvas.height=Math.round(h*dpi);}
  cx.setTransform(dpi,0,0,dpi,0,0);scenery(w,h,index);
  const act=E.acts[index], xmin=-155,xmax=Math.max(act.rigs[1].x+142,(act.platform?.x||0)+48);
  const size=Math.min(w*.86/(xmax-xmin),h*.77/320);
  cx.save();cx.translate((w-(xmax-xmin)*size)/2-xmin*size,h*.095);cx.scale(size,size);
  const poses=act.rigs.map(r=>E.swing(r,tick)), open=E.isOpen(windows,tick);
  act.rigs.forEach((r,i)=>{
    const p=poses[i],offset=i===1?46:0,pts=[];
    for(let j=0;j<=36;j++){const a=-r.amp+2*r.amp*j/36;pts.push([r.x+r.len*Math.sin(a),r.y+r.len*Math.cos(a)-offset]);}
    stroke(pts,i?'#82c6b477':'#dab17d77',1.1,[3,5]);
    for(const dx of [-10,10])stroke([[r.x+dx*.3,r.y-25],[p.x+dx,p.y-offset]],'#dbc8a9',1.8);
    stroke([[p.x-13,p.y-offset],[p.x+13,p.y-offset]],i?mint:gold,3.1);
    stroke([[r.x,r.y-90],[r.x,r.y-25]],'#ad9b7d',2.4);ellipse(r.x,r.y-25,3.5,3.5,'#f2ca87');
  });
  if(act.platform){const p=act.platform;poly([[p.x-p.half,p.y],[p.x+p.half,p.y],[p.x+p.half-5,p.y+9],[p.x-p.half+4,p.y+9]],'#c89766');
    stroke([[p.x-p.half,p.y],[p.x+p.half,p.y]],gold,3);for(const dx of [-14,14])stroke([[p.x+dx,p.y+8],[p.x+dx,335]],'#aa8561',2);
    stroke([[p.x+p.half-2,p.y],[p.x+p.half-2,p.y-36]],'#dfbb8a',1.4);poly([[p.x+p.half-2,p.y-36],[p.x+p.half+17,p.y-31],[p.x+p.half-2,p.y-27]],'#d88773');}
  catcher(poses[1],open || (!s.launch && s.carrier===1));
  const tr=s.trace||[];if(tr.length>1)stroke(tr.map(q=>[q.x,q.y]),'#ffbe7fbf',1.8,[3,4]);
  let fp=poses[0],angle=0;
  if(s.launch){fp=E.flight(s.launch,Math.max(0,tick-s.launch.tick));angle=.40*Math.sin((tick-s.launch.tick)/26);}
  else if(s.carrier===1){fp=poses[1];}
  else if(s.carrier==='platform'){fp={x:act.platform.x+5,y:act.platform.y-31};}
  if(s.carrier==='platform'){
    const p=act.platform;
    cx.save();cx.translate(p.x,p.y);cx.lineCap='round';
    stroke([[-8,-1],[-2,-12],[1,-23],[9,-36]],gold,3.5);
    stroke([[5,-1],[2,-13],[-1,-21],[-11,-30]],gold,3.5);
    poly([[-4,-22],[3,-24],[5,-13],[-3,-12]],'#eaa668');ellipse(0,-28,4.5,4.8,'#ffe5af');cx.restore();
  }else flyer(fp,angle);
  if(s.status==='won'){
    const q=s.carrier==='platform'?act.platform:poses[s.carrier];
    for(let k=0;k<7;k++){
      const a=k*2*Math.PI/7;
      star(q.x+Math.cos(a)*35,q.y-12+Math.sin(a)*31,2.7,k%2?mint:gold);
    }
  }
  if(phase==='miss' && s.nearest && s.launch && !s.nearest.platform){
    const n=s.nearest,f=E.flight(s.launch,n.tick-s.launch.tick),target=act.legs[s.leg].to;
    const c=E.wrist(E.swing(act.rigs[target],n.tick),n.open,target===1?1:-1);
    stroke([[f.x,f.y],[c.x,c.y]],'#ef917e',2,[4,3]);
    [f,c].forEach(q=>{cx.beginPath();cx.arc(q.x,q.y,6,0,Math.PI*2);cx.strokeStyle='#eaa28b';cx.lineWidth=1.4;cx.stroke()});
  }
  cx.restore();
  if(phase==='curtain'){
    for(let k=0;k<26;k++){const x=(k*137%997)/997*w,y=((k*127+54)%383)/383*h*.73+h*.075;
      cx.save();cx.translate(x,y);cx.rotate(k*.7);cx.fillStyle=['#dca778','#a1c6ba','#cb8a74'][k%3];cx.fillRect(-1,-3,2,5);cx.restore();}
  }
}
window.drawTrapeze=draw;
})();

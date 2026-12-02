import {INKS,DURATION,RATE,point} from './model.mjs';
export const W=1000, H=700;
const mono='monospace';
const song='"Noto Serif CJK SC","Songti SC",serif';
const PAPER='#fff9e9', BLUE='#25485b', RED='#b64a32';
function rule(ctx,x1,y1,x2,y2,color,width=1) {
  ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke();
}
function caption(ctx,str,x,y,size,color=BLUE,font=mono, weight='400') {
  ctx.fillStyle=color;ctx.font=weight+' '+size+'px '+font;ctx.fillText(str,x,y);
}
function postmark(ctx) {
  ctx.save();ctx.translate(884,88);ctx.rotate(.09);
  ctx.strokeStyle=RED;ctx.lineWidth=1.6;
  for(const r of [37,32]) {ctx.beginPath();ctx.arc(0,0,r,0,Math.PI*2);ctx.stroke();}
  ctx.textAlign='center';caption(ctx,'POSTE',0,-8,10,RED);
  rule(ctx,-24,-2,24,-2,RED,.9);caption(ctx,'未 寄',0,15,14,RED,song);
  ctx.restore();
  for(let j=0;j<4;j++) {
    ctx.strokeStyle=RED;ctx.lineWidth=1;ctx.beginPath();
    for(let i=0;i<=96;i++) {
      const y=78+j*6+Math.sin(i/9)*3.8;
      if(i) ctx.lineTo(749+i,y); else ctx.moveTo(749,y);
    }
    ctx.stroke();
  }
}
function stationery(ctx,score) {
  ctx.fillStyle=PAPER;ctx.fillRect(0,0,W,H);
  ctx.strokeStyle='#a8b2a6';ctx.lineWidth=.85;ctx.strokeRect(23,23,W-46,H-46);
  caption(ctx,'CARTE DE CORRESPONDANCE',56,66,16,BLUE,mono,'600');
  caption(ctx,'摆 写 通 信 局',56,96,19,BLUE,song);
  postmark(ctx);
  const title=score.title;
  ctx.fillStyle=BLUE;ctx.font='600 30px '+song;
  ctx.fillText(title,55,620,600);
  caption(ctx,'PENDULUM CORRESPONDENCE',56,649,12);
  ctx.textAlign='right';
  caption(ctx,'X '+score.fx.toFixed(3)+'   /   Y '+score.fy.toFixed(3)+' Hz',944,621,16);
  caption(ctx,String(score.plates).padStart(2,'0')+' IMPRESSION'+(score.plates===1?'':'S')+'   ·   72 s',944,649,12);
  ctx.textAlign='left';rule(ctx,56,574,944,574,'#a8b2a6');
}
export function render(canvas,score,paths,elapsed=DURATION,withNib=false) {
  const ctx=canvas.getContext('2d');
  ctx.save();ctx.setTransform(canvas.width/W,0,0,canvas.height/H,0,0);
  stationery(ctx,score);
  ctx.lineWidth=1.1;ctx.lineJoin='round';ctx.lineCap='round';
  paths.forEach((strokes,k)=>{
    ctx.strokeStyle=INKS[k];ctx.globalAlpha=.88;
    ctx.beginPath();
    for(const {start,end,xy} of strokes) {
      if(start>=elapsed) break;
      const stop=Math.min(xy.length/2-1,Math.floor((elapsed-start)*RATE));
      ctx.moveTo(xy[0],xy[1]);
      for(let i=1;i<=stop;i++) ctx.lineTo(xy[2*i],xy[2*i+1]);
      if(elapsed<end) {
        const [x,y]=point(score,elapsed,k);ctx.lineTo(x,y);
      }
    }
    ctx.stroke();
  });
  if(withNib && elapsed < DURATION) {
    ctx.globalAlpha=1;
    const isDown=score.gate[Math.floor(elapsed*12/DURATION)];
    for(let k=0;k<score.plates;k++){
      const [x,y]=point(score,elapsed,k);
      ctx.beginPath();ctx.arc(x,y,4.5,0,Math.PI*2);
      ctx.fillStyle=isDown?INKS[k]:PAPER;ctx.fill();ctx.strokeStyle=INKS[k];ctx.stroke();
    }
  }
  ctx.restore();
}

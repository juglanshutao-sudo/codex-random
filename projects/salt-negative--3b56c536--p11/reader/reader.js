"use strict";
const data = JSON.parse(document.getElementById("record").textContent);
const el = id => document.getElementById(id);
const number = n => n.toLocaleString("en-US");
const W=150, H=180, apron=16, scale=4;
const names={fault:"Fault",caldera:"Caldera",shoals:"Shoals"};
const titles=["Attached","Escaped","Timed out"];
const world=el("field").getContext("2d");
const zoom=el("loupe").getContext("2d");
const bitmap=document.createElement("canvas"); bitmap.width=W; bitmap.height=H;
const bitmapContext=bitmap.getContext("2d");
const pixels=bitmapContext.createImageData(W,H);
const distance=new Uint16Array(W*H);
const ink=new Int8Array(W*H);
let record, ground, rgb, index=0, mode="deposit", timer=null, counts, attachedAt;
const rgbOf=hex=>[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16));
const maximum=()=>mode==="launch"?record.launches.length:record.events.length;
function stop(){
  if(timer!==null) clearInterval(timer);
  timer=null; el("play").textContent="Play"; el("play").setAttribute("aria-pressed","false");
}
function plate(i){
  stop(); record=data.records[i]; ground=data.grounds[record.mask];
  rgb=[...ground.slice(0,5),...data.inks].map(rgbOf);
  counts=[0]; attachedAt=[0];
  (record.launches||[]).forEach((row,i)=>{
    const attached=row[0]===0;
    counts.push(counts[i]+Number(attached)); if(attached) attachedAt.push(i+1);
  });
  Array.from(el("plates").children).forEach((button,j)=>button.setAttribute("aria-pressed",String(i===j)));
  el("mode").options[1].disabled=!record.launches;
  if(!record.launches) mode="deposit";
  el("mode").value=mode;
  el("edition").textContent="EDITION "+String(record.edition).padStart(4,"0");
  el("plateName").textContent=names[record.mask];
  el("runStatus").textContent=record.status.toUpperCase()+" · "+number(record.events.length)+"/"+number(record.target)+" deposits"+
    (record.status==="partial"?" · launch budget exhausted":"");
  go(maximum());
}
function go(n){
  index=Math.max(0,Math.min(maximum(),n));
  el("timeline").max=maximum(); el("timeline").value=index;
  el("timeline").disabled=maximum()===0;
  el("counter").textContent=number(index)+" / "+number(maximum());
  el("timeline").setAttribute("aria-valuetext",mode+" "+index+" of "+maximum());
  el("prev").disabled=index===0; el("next").disabled=el("end").disabled=index===maximum();
  el("play").disabled=maximum()===0;
  const deposited=mode==="deposit"?index:counts[index];
  const launch=mode==="launch"?index:(record.launches?attachedAt[index]:0);
  const attempt=record.launches&&launch?record.launches[launch-1]:null;
  const fate=attempt?attempt[0]:0;
  const event=deposited && (mode==="deposit"||fate===0) ?record.events[deposited-1]:null;
  const point=attempt?attempt.slice(2):(event?event.slice(0,2):null);
  const parent=event?event.slice(2):null;
  el("outcome").textContent=index?titles[fate]:"Seed mask";
  el("terminal").textContent=point?point.join(", "):"—";
  el("parent").textContent=parent?parent.join(", "):"—";
  el("travel").textContent=attempt?number(attempt[1])+" steps":"—";
  let detail="Before the first walker. "+number(record.seeds.length)+" seed cells occupy the plate.";
  if(index){
    detail=(attempt?"Launch "+number(launch)+" · ":"")+number(deposited)+" deposits visible. ";
    detail+=fate===0?"Contact added one cell.":fate===1?"The walker reached a killing boundary.":"The walker reached its step limit.";
    if(!record.launches) detail+=" This archive contains attachment records only.";
  }
  el("detail").textContent=detail;
  paint(deposited,point,parent);
}
function activeInk(n){
  ink.fill(-1);
  for(const [x,y] of record.seeds) ink[x+y*W]=0;
  for(let i=0;i<n;i++){
    const [x,y]=record.events[i]; ink[x+y*W]=Math.min(3,Math.floor(4*i/record.target));
  }
}
function makeDistance(){
  for(let i=0;i<ink.length;i++) distance[i]=ink[i]===-1?30000:0;
  for(let y=0;y<H;y++) for(let x=0;x<W;x++){
    const i=y*W+x; let d=distance[i];
    if(x>0) d=Math.min(d,distance[i-1]+10);
    if(y>0){
      d=Math.min(d,distance[i-W]+10);
      if(x>0) d=Math.min(d,distance[i-W-1]+14);
      if(x+1<W) d=Math.min(d,distance[i-W+1]+14);
    }
    distance[i]=d;
  }
  for(let y=H-1;y>=0;y--) for(let x=W-1;x>=0;x--){
    const i=y*W+x; let d=distance[i];
    if(x+1<W) d=Math.min(d,distance[i+1]+10);
    if(y+1<H){
      d=Math.min(d,distance[i+W]+10);
      if(x>0) d=Math.min(d,distance[i+W-1]+14);
      if(x+1<W) d=Math.min(d,distance[i+W+1]+14);
    }
    distance[i]=d;
  }
}
function swatch(i){
  if(ink[i]>=0) return 5+ink[i];
  const d=distance[i]; return d<18?4:d<38?3:d<71?2:d<123?1:0;
}
function ring(ctx,x,y,r){
  ctx.beginPath(); ctx.arc(x,y,r,0,Math.PI*2);
  ctx.strokeStyle="#282722"; ctx.lineWidth=4; ctx.stroke();
  ctx.strokeStyle="#fff0c8"; ctx.lineWidth=1.5; ctx.stroke();
}
function paint(n,point,parent){
  activeInk(n); makeDistance();
  for(let i=0;i<ink.length;i++){
    const c=rgb[swatch(i)], p=i*4;
    pixels.data[p]=c[0]; pixels.data[p+1]=c[1]; pixels.data[p+2]=c[2]; pixels.data[p+3]=255;
  }
  bitmapContext.putImageData(pixels,0,0);
  world.fillStyle="#e8e0cc"; world.fillRect(0,0,728,848);
  world.imageSmoothingEnabled=false;
  world.drawImage(bitmap,apron*scale,apron*scale,W*scale,H*scale);
  world.strokeStyle=ground[5]; world.globalAlpha=.52; world.lineWidth=.9; world.beginPath();
  for(let y=3;y<H-3;y+=3) for(let x=3;x<W-3;x+=3){
    const i=y*W+x, d=distance[i], h=(x*177+y*359)%37;
    if(d<22||h<Math.min(17,d/15)) continue;
    const dx=distance[i+2]-distance[i-2], dy=distance[i+W*2]-distance[i-W*2];
    const norm=Math.hypot(dx,dy); if(!norm) continue;
    const l=scale*Math.min(1.3,.6+d/220);
    const cx=(x+apron+(h%7)/9)*scale, cy=(y+apron+(h%5)/9)*scale;
    world.moveTo(cx+dy*l/norm,cy-dx*l/norm); world.lineTo(cx-dy*l/norm,cy+dx*l/norm);
  }
  world.stroke(); world.globalAlpha=1;
  if(point) ring(world,(point[0]+apron+.5)*scale,(point[1]+apron+.5)*scale,13);
  const center=point||record.seeds[Math.floor(record.seeds.length/2)], side=17;
  for(let j=0;j<11;j++) for(let i=0;i<11;i++){
    const x=center[0]+i-5, y=center[1]+j-5;
    const c=x>=0&&x<W&&y>=0&&y<H?rgb[swatch(x+y*W)]:[232,224,204];
    zoom.fillStyle="rgb("+c.join(",")+")"; zoom.fillRect(i*side,j*side,side,side);
    zoom.strokeStyle="rgba(245,239,222,.28)"; zoom.lineWidth=.7; zoom.strokeRect(i*side,j*side,side,side);
  }
  if(point) ring(zoom,5.5*side,5.5*side,7);
  if(parent){
    zoom.beginPath(); zoom.arc((5.5+parent[0]-point[0])*side,(5.5+parent[1]-point[1])*side,3.8,0,Math.PI*2);
    zoom.fillStyle="#282722"; zoom.fill(); zoom.lineWidth=1.5; zoom.strokeStyle="#fff0c8"; zoom.stroke();
  }
}
data.records.forEach((r,i)=>{
  const b=document.createElement("button"); b.textContent=String(i+1).padStart(2,"0")+" "+names[r.mask];
  b.addEventListener("click",()=>plate(i)); el("plates").append(b);
});
el("timeline").addEventListener("input",e=>{stop();go(Number(e.target.value));});
el("mode").addEventListener("change",e=>{
  stop(); const n=mode==="deposit"?attachedAt[index]:counts[index]; mode=e.target.value; go(n);
});
el("prev").onclick=()=>{stop();go(index-1);}; el("next").onclick=()=>{stop();go(index+1);};
el("end").onclick=()=>{stop();go(maximum());};
el("play").onclick=()=>{
  if(timer!==null){stop();return;}
  if(index===maximum()) go(0);
  el("play").textContent="Pause"; el("play").setAttribute("aria-pressed","true");
  timer=setInterval(()=>{go(index+1);if(index>=maximum())stop();},65);
};
plate(0);

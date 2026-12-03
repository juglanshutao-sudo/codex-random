"use strict";
const $ = s=>document.querySelector(s);
const player=$("audio"), seek=$("#seek"), play=$("#play");
const {events,tones,names,cues}=window.album;
const files=["album/six-berths.wav","album/open-tongues.wav"];
let section=-1,version=0,waiting=false,ticket=0,pending=0,continuePlay=false;
const fmt=t=>Math.floor(t/60)+":"+String(Math.floor(t%60)).padStart(2,"0");
const time=()=>waiting?pending:player.currentTime;
const markers=[0,19.2,38.4,60];
const studies = [
  {from:32,to:33.2,touch:32.8,text:"32.0 秒左手重敲 ① D3，32.4 秒右手敲 ⑥ D5。32.8 秒右手压住低音，高音向前延续。"},
  {from:32.4,to:34.2,touch:33.2,text:"32.8 秒右手接住低音。33.2 秒左手压住 ⑥ D5，此时低音仍由右手按住。33.6 秒右手先松开。"}
];
let study=-1;
const points = [
  [14.4,"15.2 秒　左手压 ① D3，⑤ G4 仍在响。"],
  [32.0,"32.8 秒　右手压 ① D3，⑥ D5 仍在响。"],
  [39.6,"40.4 秒　右手压 ⑥ D5，③ C4 仍在响。"]
];
function paint(m){
  section=m;
  $("#point-detail").textContent=points[m][1];
  $("#contact-key").hidden=version===1;
  if(study>=0)drawMeter();
  document.querySelectorAll("[data-ch]").forEach(b=>b.setAttribute("aria-pressed",+b.dataset.ch===m));
  document.querySelectorAll("[data-ver]").forEach(b=>b.setAttribute("aria-pressed",+b.dataset.ver===version));
  $("#chapter").textContent=["第一乐章 · ","第二乐章 · ","第三乐章 · "][m]+names[m];
  $("#cue").textContent=cues[m];
  $("#range").textContent=markers[m].toFixed(1)+" – "+markers[m+1].toFixed(1)+" s";
  const left=45,width=524,start=markers[m],end=markers[m+1];
  const x=t=>left+(t-start)*width/(end-start),y=i=>15+(5-i)*23;
  const parts=['<svg role="img" aria-label="本章六个音舌的敲击、余响与压音位置" viewBox="0 0 578 147"><defs><linearGradient id="fade"><stop stop-color="#e3ba86"/><stop offset="1" stop-color="#e3ba86" stop-opacity=".08"/></linearGradient></defs>'];
  for(let i=0;i<6;i++) {
    const row=y(i);
    parts.push('<text x="0" y="'+(row+4)+'" fill="#d5ded3" font-family="monospace" font-size="12">'+tones[i]+'</text><path d="M45 '+row+'h524" stroke="#54756e" stroke-width=".7"/>');
    const own=events.filter(e=>e.tongue===i+1);
    for(const e of own){
      if(e.action!=="hit" || e.sec>=end)continue;
      const press=own.find(d=>d.action==="press"&&d.tick>e.tick);
      const tailEnd=Math.min(e.sec+4.5,end,!version&&press?press.sec+.15:Infinity);
      if(tailEnd<=start)continue;
      const pos=x(Math.max(start,e.sec)),out=x(tailEnd),size=e.velocity*4;
      parts.push('<path d="M'+pos+' '+(row-size)+' L'+out+' '+row+' L'+pos+' '+(row+size)+' Z" fill="url(#fade)"/>');
      if(e.sec>=start)parts.push('<circle cx="'+pos+'" cy="'+row+'" r="'+size+'" fill="#ffe2ad"/>');
    }
    for(const e of own.filter(e=>!version&&e.action==="press"&&e.sec>=start&&e.sec<end))
      parts.push('<path d="M'+x(e.sec)+' '+(row-6)+'v12" stroke="#f68864" stroke-width="3"/>');
  }
  parts.push('<path id="now" d="M0 2v139" stroke="#e8efdf" stroke-dasharray="2 3"/></svg>');
  $("#map").innerHTML=parts.join("");
}
function update(){
  const t=time(),m=t<19.2?0:t<38.4?1:2;
  if(m!==section)paint(m);
  seek.value=t;$("#clock").textContent=fmt(t)+" / 1:00";
  $("#now").setAttribute("transform","translate("+(45+524*(t-markers[m])/(markers[m+1]-markers[m]))+" 0)");
  if(study>=0 && $("#meter-now")){
    const s=studies[study];
    $("#meter-now").setAttribute("transform","translate("+(36+540*Math.max(0,Math.min(1,(t-s.from)/(s.to-s.from))))+" 0)");
  }
  const active=waiting?continuePlay:!player.paused;
  play.textContent=active?"Ⅱ":"▶";play.setAttribute("aria-label",active?"暂停":"播放");
}
function drawMeter(){
  const s=studies[study], data=window.barLevels;
  const name=version?"open-tongues":"six-berths", curves=data.curves[name];
  const x=t=>36+540*(t-s.from)/(s.to-s.from);
  const y=db=>7+75*(Math.max(-90,Math.min(-10,db))+10)/-80;
  const svg=['<svg viewBox="0 0 590 105" role="img" aria-label="低音与高音的分频带电平曲线"><g font-family="monospace" font-size="10" fill="#40574e">'];
  for(const db of [-10,-50,-90]){
    svg.push('<text x="1" y="'+(y(db)+4)+'">'+db+'</text><path d="M36 '+y(db)+'h540" stroke="#a4b2a1" stroke-width=".7"/>');
  }
  for(let j=0;j<2;j++){
    let points=[];
    for(let k=0;k<curves[j].length;k++){
      let t=+(data.start+k*data.step).toFixed(2);
      if(t>=s.from && t<=s.to)points.push(x(t).toFixed(2)+','+y(curves[j][k]).toFixed(2));
    }
    svg.push('<polyline points="'+points.join(' ')+'" fill="none" stroke="'+(j?'#9d472a':'#194c46')+'" stroke-width="2.5" '+(j?'stroke-dasharray="5 3"':'')+'/>');
  }
  svg.push('<path d="M'+x(s.touch)+' 5v79" stroke="#6a705f" stroke-dasharray="2 3"/><text x="'+(x(s.touch)-13)+'" y="98">'+s.touch.toFixed(1)+' s</text><path id="meter-now" d="M0 5v80" stroke="#31352e" stroke-width="1.3"/></g></svg>');
  $("#meter").innerHTML=svg.join("");
  const witness=study===0?33.1:33.6;
  const sample=Math.round((witness-data.start)/data.step);
  const db=v=>v<=-100?"≤−100":v.toFixed(1);
  $("#witness").textContent=witness+" 秒　低 D "+db(curves[0][sample])+" dBFS　/　高 D "+db(curves[1][sample])+" dBFS";
  $("#meter-ver").textContent=(version?"无压音对照":"作品母带")+"　/　dBFS";
}
function setStudy(n){
  study=n;$("#detail").hidden=n<0;
  document.querySelectorAll("[data-phrase]").forEach(b=>b.setAttribute("aria-pressed",+b.dataset.phrase===n));
  if(n<0)return;
  $("#hands").textContent=studies[n].text;
  drawMeter();
}
function locate(t){setStudy(-1);go(t);}
$("#point").onclick=()=>locate(points[section][0]);
function start(){player.play().catch(e=>{if(e.name!=="AbortError")$("#error").textContent="录音未能播放，请打开底部 WAV 文件。";});}
function go(t){if(waiting)pending=t;else player.currentTime=t;update();}
document.querySelectorAll("[data-ch]").forEach(b=>b.onclick=()=>locate(markers[+b.dataset.ch]));
document.querySelectorAll("[data-ver]").forEach(b=>b.onclick=()=>{
  const n=+b.dataset.ver;
  if(n===version)return;
  pending=time();continuePlay=waiting?continuePlay:!player.paused;waiting=true;version=n;
  const id=++ticket;
  player.onloadedmetadata=()=>{
    if(ticket!==id)return;
    player.currentTime=pending;waiting=false;if(continuePlay)start();update();
  };
  player.src=files[n];player.load();paint(section);update();
});
play.onclick=()=>{if(waiting){continuePlay=!continuePlay;update();return;}if(player.paused){if(study>=0&&time()>=studies[study].to-.02)go(studies[study].from);start();}else player.pause();};
seek.oninput=()=>locate(+seek.value);
document.querySelectorAll("[data-phrase]").forEach(b=>b.onclick=()=>{
  const n=+b.dataset.phrase;
  setStudy(n);go(studies[n].from);
  if(waiting){continuePlay=true;update();}else start();
});
$("#whole").onclick=()=>{setStudy(-1);if(waiting){continuePlay=true;update();}else start();};
function limit(){
  if(study>=0&&!waiting&&!player.paused&&player.currentTime>=studies[study].to){
    player.pause();player.currentTime=studies[study].to;
    update();
  }
}
function frame(){if(player.paused)return;limit();if(!player.paused)requestAnimationFrame(frame);}
player.addEventListener("play",()=>requestAnimationFrame(frame));
player.addEventListener("timeupdate",limit);
for(const e of ["timeupdate","play","pause","ended","seeked"])player.addEventListener(e,update);
update();

"use strict";
const $ = s=>document.querySelector(s);
const player=$("audio"), seek=$("#seek"), play=$("#play");
const {events,tones,names,cues}=window.album;
const files=["album/six-berths.wav","album/open-tongues.wav"];
let section=-1,version=0,waiting=false,ticket=0,pending=0,continuePlay=false;
const fmt=t=>Math.floor(t/60)+":"+String(Math.floor(t%60)).padStart(2,"0");
const time=()=>waiting?pending:player.currentTime;
const markers=[0,19.2,38.4,60];
const points = [
  [14.4,"15.2 秒　左手压 ① D3，⑤ G4 仍在响。"],
  [32.0,"32.8 秒　右手压 ① D3，⑥ D5 仍在响。"],
  [39.6,"40.4 秒　右手压 ⑥ D5，③ C4 仍在响。"]
];
function paint(m){
  section=m;
  $("#point-detail").textContent=points[m][1];
  $("#contact-key").hidden=version===1;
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
  const active=waiting?continuePlay:!player.paused;
  play.textContent=active?"Ⅱ":"▶";play.setAttribute("aria-label",active?"暂停":"播放");
}
$("#point").onclick=()=>go(points[section][0]);
function start(){player.play().catch(e=>{if(e.name!=="AbortError")$("#error").textContent="录音未能播放，请打开底部 WAV 文件。";});}
function go(t){if(waiting)pending=t;else player.currentTime=t;update();}
document.querySelectorAll("[data-ch]").forEach(b=>b.onclick=()=>go(markers[+b.dataset.ch]));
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
play.onclick=()=>{if(waiting){continuePlay=!continuePlay;update();return;}if(player.paused)start();else player.pause();};
seek.oninput=()=>go(+seek.value);
for(const e of ["timeupdate","play","pause","ended","seeked"])player.addEventListener(e,update);
update();

"use strict";
const $=id=>document.getElementById(id);
const {compile,defaults,wav,render,names,rate}=Switchboard;
const outcomes={answer:"接通",busy:"用户占线",congested:"干线全忙",ring:"无人应答"};
const laneNames=["拨盘接点","选择臂","听筒"];
const laneColors=["#a3462e","#3e7372","#87691e"];
let score,bytes,url,mask=defaults.trunks.split(""),raf=0,solo=-1;
const player=$("audio");
function describe(e){
  if(e.port)return "干线 "+e.port+(e.kind==="hunt"?(e.blocked?" · 忙":" · 空闲"):"");
  if(e.group!==undefined)return "第 "+(e.group+1)+" 位"+(e.step?" / 步 "+e.step:" / "+e.value+" 脉冲");
  return e.phrase?"尾声 "+e.phrase:"—";
}
function ports(){
  $("ports").replaceChildren();
  mask.forEach((bit,i)=>{
    const key=document.createElement("button");
    key.type="button";key.className="port";key.setAttribute("aria-pressed",String(bit==="1"));
    key.setAttribute("aria-label","干线 "+(i+1)+(bit==="1"?" 占用":" 空闲"));
    key.textContent=(i+1)+" "+(bit==="1"?"忙":"闲");
    key.addEventListener("click",()=>{mask[i]=bit==="1"?"0":"1";ports();$("ports").children[i].focus();dirty();});
    $("ports").append(key);
  });
}
function dirty(){$("pending").textContent="接线单已修改，生成后可试听。";}
function format(t){
  return Math.floor(t/60)+":"+String(Math.floor(t)%60).padStart(2,"0")+"."+Math.floor((t*10)%10);
}
function download(blob,filename){
  const u=URL.createObjectURL(blob),a=document.createElement("a");a.href=u;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(u),2000);
}
function load(c){
  const next=compile(c), data=wav(next);
  solo=-1;$("monitor").value="-1";$("wav").innerHTML="导出 WAV <span>↓</span>";
  player.pause();if(url)URL.revokeObjectURL(url);
  score=next;bytes=data;url=URL.createObjectURL(new Blob([bytes],{type:"audio/wav"}));player.src=url;
  $("track").textContent=c.number+" / "+outcomes[score.outcome];
  $("duration").textContent=format(score.frames/rate);$("seek").max=score.frames/rate;
  const pc=score.events.filter(e=>e.kind==="pulse").length;
  $("summary").textContent=pc+" 次断路脉冲　·　"+(score.trunk?"干线 "+score.trunk:"试遍四条干线")+"　·　"+score.events.length+" 项声音事件";
  $("entries").replaceChildren(...score.events.map(e=>{
    const row=document.createElement("tr");
    for(const s of [e.frame,(e.frame/rate).toFixed(3),laneNames[e.lane],names[e.kind],describe(e)]){
      const cell=document.createElement("td");cell.textContent=s;row.append(cell);
    }
    return row;
  }));
  $("pending").textContent="";draw(0);
}
function board(canvas,w,h){
  const scale=Math.min(window.devicePixelRatio||1,2);
  canvas.width=Math.round(w*scale);canvas.height=Math.round(h*scale);
  const ctx=canvas.getContext("2d");ctx.setTransform(scale,0,0,scale,0,0);return ctx;
}
function rack(frame){
  const w=850,h=285,c=board($("rack"),w,h);
  function line(x,y,X,Y,color,width=1){c.strokeStyle=color;c.lineWidth=width;c.beginPath();c.moveTo(x,y);c.lineTo(X,Y);c.stroke();}
  function rect(x,y,W,H,color){c.fillStyle=color;c.fillRect(x,y,W,H);}
  function ellipse(x,y,rx,ry,fill,stroke){c.beginPath();c.ellipse(x,y,rx,ry,0,0,Math.PI*2);if(fill){c.fillStyle=fill;c.fill();}if(stroke){c.strokeStyle=stroke;c.lineWidth=1;c.stroke();}}
  function txt(x,y,s,color="#b9c7af",size=11){c.fillStyle=color;c.font=size+"px monospace";c.fillText(s,x,y);}
  const history=score.events.filter(e=>e.frame<=frame);
  const last=k=>history.filter(e=>e.kind===k).at(-1);
  const released=history.some(e=>e.kind==="drop");
  const level=k=>released?0:(last(k)?.step||0);
  const trunk=released?0:(last("hunt")?.port||0);
  const displayed=n=>n?String(n).padStart(2,"0"):"—";
  $("groupLevel").textContent=displayed(level("rise"));
  $("outlet").textContent=trunk ? displayed(trunk)+(last("seize")?" 已接":score.config.trunks[trunk-1]==="1"?" 忙":" 闲"):"—";
  $("finalLevel").textContent=displayed(level("level"));
  $("contact").textContent=displayed(level("rotate"));
  const ink="#9eb29b",low="#526b5d",shade="#293f37",warm="#edb36b";
  for(let x=0;x<w;x+=17)for(let y=8;y<h;y+=17)rect(x,y,1,1,"#3a5349");
  function coil(x,y){
    rect(x,y,40,21,"#374c40");
    for(let i=0;i<16;i++)line(x+1+i*2.5,y+1,x-2+i*2.5,y+20,i%2?ink:low);
    line(x-4,y-2,x-4,y+23,ink,4);line(x+42,y-2,x+42,y+23,ink,4);
  }
  function unit(x,key,lev,pos,n){
    const base=217,cx=x+104;
    // Ten curved sprung plates around a central axle, with a separate drive coil.
    rect(x+16,base,226,6,"#657d69");rect(x+26,base+6,212,6,shade);
    for(let j=0;j<10;j++){
      const y=174-j*9,hi=lev===j+1;
      ellipse(cx,y,73,13,"#274035",hi?warm:low);
      for(let k=0;k<n;k++){
        const a=.16+(k+.5)*(Math.PI-.32)/n;
        const X=cx+72*Math.cos(a),Y=y+12*Math.sin(a);
        line(X,Y,X+6*Math.cos(a),Y+2,(hi&&k+1===pos)?warm:(hi?ink:low),2);
      }
    }
    rect(cx-4,57,8,151,"#9aaf96");line(cx-3,56,cx-3,211,"#ced3af");
    for(let k=0;k<7;k++)line(cx-6,52+k,cx+5,52+k,k%2?ink:shade);
    // The wiper walks from the base to the selected level and rotary outlet.
    const py=lev?174-(lev-1)*9:198,a=.16+(Math.max(1,pos)-.5)*(Math.PI-.32)/n;
    const tip=cx+72*Math.cos(a),tipy=py+12*Math.sin(a);
    line(cx,py,tip,tipy,lev?warm:ink,3);
    ellipse(cx,py,7,3,"#768672",ink);ellipse(tip,tipy,3,2,warm,null);
    coil(x+175,177);coil(x+175,139);
    for(const Y of [148,187]){line(x+173,Y,x+145,Y-11,ink,2);line(x+145,Y-11,cx+4,Y-11,low,2);}
    for(const X of [x+27,x+226]){ellipse(X,base+3,3,2,shade,ink);}
    txt(x+19,32,key,"#cccfaf",13);txt(x+19,252,"LEVEL "+String(lev).padStart(2,"0")+"   CONTACT "+String(pos).padStart(2,"0"),ink,11);
  }
  unit(29,"A / GROUP SELECTOR",level("rise"),trunk,4);
  unit(481,"B / FINAL SELECTOR",level("level"),level("rotate"),10);
  for(let i=0;i<4;i++){
    const y=88+29*i,hi=trunk===i+1;
    line(274,y,330,y,hi?warm:low);line(330,y,356,y+10,hi?warm:low);
    line(356,y+10,417,y+10,hi?warm:low);
    ellipse(422,y+10,5,5,hi?warm:"#294039",hi?warm:ink);
    txt(435,y+14,String(i+1),hi?warm:ink,10);
  }
  txt(316,56,"TRUNK HUNT",ink,11);
  const lastEvent=history.at(-1);
  $("rackInfo").textContent=frame===0?"机架待命":(lastEvent?names[lastEvent.kind]+"　"+(describe(lastEvent)==="—"?"":describe(lastEvent)):"机架待命");
}
function tape(frame){
  const canvas=$("score"),W=Math.max(1,canvas.clientWidth),H=94,c=board(canvas,W,H);
  const x=sample=>sample*W/score.frames;
  for(let sec=0;sec<score.frames/rate;sec++){const xx=x(sec*rate);c.fillStyle="#d2cebf";c.fillRect(xx,0,1,H);}
  for(let lane=0;lane<3;lane++){c.fillStyle="#b9b9a7";c.fillRect(0,16+31*lane,W,1);}
  for(const e of score.events){
    const width=Math.max(1.4,x(e.length));
    const ht=({make:7,pulse:20,wind:10,hunt:22,voice:19,busy:14,ring:14,dial:10})[e.kind]||13;
    c.fillStyle=solo<0||solo===e.lane?laneColors[e.lane]:"#bbb9aa";c.fillRect(x(e.frame),16+31*e.lane-ht/2,width,ht);
  }
  c.fillStyle="#242d26";c.fillRect(Math.min(W-2,x(frame)),0,2,H);
}
function draw(t=player.currentTime || 0){const frame=Math.round(t*rate);rack(frame);tape(frame);$("time").textContent=format(t);$("seek").value=t;}
function update(){draw();if(!player.paused)raf=requestAnimationFrame(update);}
$("form").addEventListener("submit",e=>{e.preventDefault();try{load({number:$("number").value,trunks:mask.join(""),terminal:$("terminal").value,seed:$("seed").valueAsNumber});}catch(err){$("pending").textContent=err.message;}});
$("form").addEventListener("input",dirty);
$("play").onclick=async()=>{if(player.paused){try{if(player.ended)player.currentTime=0;await player.play();}catch(err){$("pending").textContent="播放器未启动。可导出 WAV 后试听。";}}else player.pause();};
player.onplay=()=>{$("play").innerHTML="Ⅱ <span>暂停</span>";$("play").setAttribute("aria-label","暂停声景");cancelAnimationFrame(raf);update();};
player.onpause=()=>{$("play").innerHTML="▶ <span>试听</span>";$("play").setAttribute("aria-label","播放声景");cancelAnimationFrame(raf);draw();};
$("seek").oninput=e=>{player.currentTime=Number(e.target.value);draw();};
$("score").onclick=e=>{const b=e.target.getBoundingClientRect();player.currentTime=(e.clientX-b.left)/b.width*score.frames/rate;draw();};
$("monitor").onchange=async()=>{
  const time=player.currentTime, playing=!player.paused;
  player.pause();
  solo=Number($("monitor").value);
  bytes=wav(score,render(score,solo));
  const old=url;
  url=URL.createObjectURL(new Blob([bytes],{type:"audio/wav"}));
  player.src=url;
  // Setting the pending start position before metadata arrives also survives rapid changes.
  player.currentTime=time;
  URL.revokeObjectURL(old);
  $("wav").innerHTML=(solo===-1?"导出 WAV":"导出分轨 WAV")+" <span>↓</span>";
  draw(time);
  if(playing){
    try{await player.play();}catch(error){if(error.name!=="AbortError")$("pending").textContent="声部已切换。请再次按试听。";}
  }
};
$("wav").onclick=()=>download(new Blob([bytes],{type:"audio/wav"}),"selector-"+score.config.number+"-"+score.outcome+(solo<0?"":"-"+["dial","selector","receiver"][solo])+".wav");
$("json").onclick=()=>download(new Blob([JSON.stringify(score,null,2)],{type:"application/json"}),"selector-"+score.config.number+"-score.json");
window.addEventListener("resize",()=>draw());ports();load(defaults);

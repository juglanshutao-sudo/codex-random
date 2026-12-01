"use strict";
(() => {
  const $=id=>document.getElementById(id);
  const art=$("art"), ctx=art.getContext("2d",{alpha:false});
  const frameWidth=art.width,frameHeight=art.height;
  let state=Optics.initial(), playing=false, previous=0;
  let flux=null, fieldKey="", cursor={x:0.5,y:0.5}, importToken=0;
  const announce=text=>{$("message").textContent=text};
  function draw() {
    const {seed,time,angle,strength,sources,palette}=state;
    const key=JSON.stringify([state.format,seed,time,angle,strength,sources]);
    if(key!==fieldKey) {
      flux=Optics.field(state,frameWidth,frameHeight,2);
      fieldKey=key;
    }
    ctx.putImageData(new ImageData(Optics.tint(flux,palette),frameWidth,frameHeight),0,0);
    $("time").value=time;
    $("time-out").textContent=time.toFixed(2)+" s";
  }
  function positionMarkers() {
    const host=$("positions");host.replaceChildren();
    if(!$("show").checked)return;
    state.sources.forEach((p,i)=>{
      const marker=document.createElement("span");marker.className="marker";
      marker.style.left=p.x*100+"%";marker.style.top=p.y*100+"%";
      marker.textContent=i+1;host.append(marker);
    });
  }
  function sync() {
    $("angle").value=state.angle;$("angle-out").textContent=state.angle+"°";
    $("strength").value=state.strength;$("strength-out").textContent=Math.round(state.strength*100)+"%";
    $("seed").value=state.seed;$("count").textContent=state.sources.length+" / 8";
    $("undo").disabled=!state.sources.length;$("add").disabled=state.sources.length===8;
    for(const button of $("palettes").children) button.setAttribute("aria-pressed",button.textContent===state.palette);
    positionMarkers();draw();
  }
  function run(value) {
    playing=value;previous=0;
    $("play").innerHTML=value?'<i class="pause-symbol" aria-hidden="true"></i> Pause':'<i class="play-symbol" aria-hidden="true"></i> Play';
    $("play").setAttribute("aria-pressed",value);
    $("state-label").textContent=value?"In motion":"Still frame";
    $("state-label").classList.toggle("moving",value);
  }
  function tick(now) {
    if(playing && !document.hidden) {
      if(!previous)previous=now;
      const dt=now-previous;
      if(dt>=85) {
        state.time=Number(((state.time+Math.min(0.5,dt/1000))%120).toFixed(4));
        previous=now;draw();
      }
    }
    requestAnimationFrame(tick);
  }
  function addWave(x,y) {
    if(state.sources.length===8){announce("Eight sources are active. Remove one to place another.");return}
    state.sources.push({x:Math.max(0,Math.min(1,x)),y:Math.max(0,Math.min(1,y))});
    sync();announce("Wave "+state.sources.length+" placed.");
  }
  art.addEventListener("pointerdown",e=>{
    if(e.button!==0)return;
    const b=art.getBoundingClientRect();cursor={x:(e.clientX-b.left)/b.width,y:(e.clientY-b.top)/b.height};
    $("reticle").hidden=true;addWave(cursor.x,cursor.y);
  });
  function reticle() {
    $("reticle").hidden=false;
    $("reticle").style.left=cursor.x*100+"%";$("reticle").style.top=cursor.y*100+"%";
  }
  art.addEventListener("focus",()=>{if(art.matches(":focus-visible"))reticle()});
  art.addEventListener("blur",()=>{$("reticle").hidden=true});
  art.addEventListener("keydown",e=>{
    const directions={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
    if(Object.hasOwn(directions,e.key)) {
      e.preventDefault();
      const d=directions[e.key], inc=e.shiftKey?0.1:0.025;
      cursor={x:Math.max(0,Math.min(1,cursor.x+d[0]*inc)),y:Math.max(0,Math.min(1,cursor.y+d[1]*inc))};
      reticle();
    } else if(e.key==="Enter") {e.preventDefault();addWave(cursor.x,cursor.y)}
    else if(e.code==="Space"){e.preventDefault();run(!playing)}
  });
  $("add").onclick=()=>{
    const i=state.sources.length;
    addWave((0.37+(state.seed%101)/101+i*0.618)%1,(0.41+(state.seed%79)/79+i*0.414)%1);
  };
  $("undo").onclick=()=>{state.sources.pop();sync();announce("Last wave removed.")};
  $("show").onchange=positionMarkers;
  $("play").onclick=()=>run(!playing);
  $("time").oninput=()=>{run(false);state.time=Number($("time").value);draw()};
  for(const key of ["strength","angle"]) $(key).oninput=()=>{state[key]=Number($(key).value);sync()};
  $("seed").onchange=()=>{
    const n=$("seed").valueAsNumber;
    if(!Number.isInteger(n)||n<0||n>999999){$("seed").value=state.seed;announce("Seed must be a whole number from 0 to 999999.");return}
    state.seed=n;sync();announce("Phase seed changed.");
  };
  for(const [palette,colors] of Object.entries(Optics.palettes)) {
    const b=document.createElement("button"),d=document.createElement("i");
    d.className="dot";d.style.setProperty("--a","rgb("+colors[1]+")");d.style.setProperty("--b","rgb("+colors[5]+")");
    b.append(d,palette);b.onclick=()=>{state.palette=palette;sync();announce(palette+" palette applied.")};
    $("palettes").append(b);
  }
  function download(blob,name) {
    const a=document.createElement("a"), url=URL.createObjectURL(blob);
    a.href=url;a.download=name;document.body.append(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(url),30000);
  }
  function name(){return "ripple-"+state.seed+"-"+state.time.toFixed(2)}
  $("save").onclick=()=>{
    run(false);
    download(new Blob([JSON.stringify(state,null,2)+"\n"],{type:"application/json"}),name()+".json");
    announce("Recipe saved at "+state.time.toFixed(2)+" s.");
  };
  $("open").onclick=()=>$("file").click();
  $("file").onchange=async()=>{
    const f=$("file").files[0],token=++importToken;
    $("file").value="";
    if(!f)return;
    try {
      if(f.size>64000)throw Error("Recipe is larger than 64 kB.");
      const next=Optics.check(JSON.parse(await f.text()));
      if(token!==importToken)return;
      run(false);state=next;sync();announce("Recipe opened at "+state.time.toFixed(2)+" s.");
    } catch(error){if(token===importToken)announce("Could not open recipe. "+error.message)}
  };
  $("export").onclick=()=>{
    run(false);const filename=name()+".png";
    art.toBlob(blob=>{
      if(!blob){announce("The browser could not encode this frame.");return}
      download(blob,filename);announce("PNG exported · "+frameWidth+" × "+frameHeight+" px.");
    },"image/png");
  };
  document.addEventListener("visibilitychange",()=>{previous=0});
  matchMedia("(prefers-reduced-motion: reduce)").addEventListener("change",e=>{if(e.matches)run(false)});
  sync();requestAnimationFrame(tick);
})();

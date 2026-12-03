"use strict";
const {UNIT, lanes, laneNames, feet, dirs, ticks, frac, compile, mirror}=Score;
const $=id=>document.getElementById(id);
const esc=v=>String(v).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const clone=v=>JSON.parse(JSON.stringify(v));
const wName={L:"左脚",R:"右脚",both:"双脚均分",transfer:"换重中","?":"未指定"};
const contactName=v=>v==="?"?"未指定":v?"触地":"离地";
const key="support-score.draft.v1";
let score=clone(Phrases[0]), compiled, range=null, undoState=null, pass=1, reflected=false, tick=0, bar=0, frame=0, noticeTimer;
const display=()=>reflected?mirror(score):score;
const barLength=()=>score.meter*UNIT;
function toast(msg){clearTimeout(noticeTimer);$("notice").textContent=msg;noticeTimer=setTimeout(()=>$("notice").textContent="",2800);}
function dialog(title,html){clearTimeout(noticeTimer);$("notice").textContent="";stop();$("dialogTitle").textContent=title;$("dialogBody").innerHTML=html;if(!$("modal").open)$("modal").showModal();}
function close(){$("modal").close();}
$("close").onclick=close;
$("modal").onclick=e=>{if(e.target===$("modal")){const r=$("modal").getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom) close();}};
function stop(){if(frame) cancelAnimationFrame(frame);frame=0;$("play").textContent="▶ 播放";}
const stateFoot=(s,f)=>s.air[f]?("姿态 · "+dirs[s.air[f].dir]):contactName(s.contact[f]);
function sync(){
  compiled=compile(display());range=Score.practiceRange(score);bar=Math.min(bar,score.bars-1);tick=Math.min(tick,compiled.end);
  $("undoBtn").hidden=!undoState;
  $("title").textContent=score.title;
  $("phraseMeta").textContent=score.bars+" 小节　/　"+score.meter+"/4　/　♩ "+score.bpm;
  $("instructions").textContent=reflected?"镜像复放中。左右脚与左右方向已互换，正面仍朝向上方。":score.instructions||"固定面向上方。选择符号，查看同一方向写入不同谱栏后的承重变化。";
  $("mirrorBtn").setAttribute("aria-pressed",String(reflected));$("mirrorBtn").textContent=reflected?"⇄ 恢复原谱":"⇄ 左右互换";
  $("seek").max=compiled.end;$("endLabel").textContent=frac(compiled.end)+" 拍";
  $("issues").hidden=!compiled.issues.length;
  $("issues").innerHTML=compiled.issues.length?"<strong>有 "+compiled.issues.length+" 处指令需要核对</strong>"+compiled.issues.map(x=>'<div>经过 '+frac(x.t)+' 拍 · '+esc(x.msg)+' '+x.ids.map(id=>'<button data-fix="'+esc(id)+'">'+esc(id)+' ↗</button>').join('')+'</div>').join(''):"";
  $("issues").querySelectorAll("[data-fix]").forEach(b=>b.onclick=()=>edit(b.dataset.fix));
  $("play").disabled=$("csvBtn").disabled=Boolean(compiled.issues.length);
  drawSheet();drawTable();drawTime();
}
const X=46,CW=84,Y=27,H=180,W=423,VH=231;
function glyph(e,x,y,w,h,color,gesture){
  if(e.kind==="hold") return '<path fill="none" stroke="'+color+'" stroke-width="2" d="M'+(x+w/2)+' '+(y+3)+' v'+Math.max(0,h-6)+'"/><ellipse cx="'+(x+w/2)+'" cy="'+(y+h/2)+'" rx="'+Math.min(10,w/3)+'" ry="'+Math.max(2,Math.min(10,(h-3)/2))+'" fill="#fdfbf5" stroke="'+color+'" stroke-width="2"/>';
  const clip=Math.min(9,h/3),rx=x+w,by=y+h,mx=x+w/2;
  const profiles={
    F:[[x,y+clip],[rx,y],[rx,by],[x,by]], B:[[x,y],[rx,y],[rx,by-clip],[x,by]],
    R:[[x,y],[rx,y+clip],[rx,by-clip],[x,by]],L:[[rx,y],[x,y+clip],[x,by-clip],[rx,by]],
    FR:[[x,y+clip],[mx,y+clip],[rx,y],[rx,by],[x,by]],FL:[[rx,y+clip],[mx,y+clip],[x,y],[x,by],[rx,by]],
    BR:[[x,y],[rx,y],[rx,by],[mx,by-clip],[x,by-clip]],BL:[[x,y],[rx,y],[rx,by-clip],[mx,by-clip],[x,by]],
    C:[[x,y],[rx,y],[rx,by],[x,by]]
  };
  return '<polygon points="'+profiles[e.dir].map(p=>p.join(",")).join(" ")+'" fill="'+(gesture?"#f8eddf":color)+'" stroke="'+color+'" stroke-width="1.8"/>'+(h>9?'<circle cx="'+mx+'" cy="'+(y+h/2)+'" r="2" fill="'+(gesture?color:"#fdfbf5")+'"/>':"");
}
function sheetSVG(c,sc,bi,interactive=true) {
  const base=bi*sc.meter*UNIT, length=sc.meter*UNIT,top=Y,bottom=Y+H, y=t=>bottom-(t-base)/length*H, end=base+length;
  let parts=['<rect width="423" height="231" fill="#fdfbf5"/>'];
  lanes.forEach((l,i)=>{
    const x=X+i*CW;
    parts.push('<rect x="'+x+'" y="'+top+'" width="'+CW+'" height="'+H+'" fill="'+(l[1]==="S"?"#f3f0e4":"#fbf9f1")+'"/><text x="'+(x+CW/2)+'" y="16" text-anchor="middle" font-size="12" fill="#464f44">'+laneNames[l]+'</text>');
  });
  for(let j=0;j<=sc.meter;j++) {
    const yy=y(base+j*UNIT);
    parts.push('<path d="M'+X+' '+yy+'h'+(CW*4)+'" stroke="'+(j===0||j===sc.meter?"#616959":"#bfc4b7")+'" stroke-width="'+(j===0?2:1)+'"/>');
    if(j<sc.meter) parts.push('<text x="'+(X-9)+'" y="'+(yy-4)+'" text-anchor="end" fill="#60695b" font-family="monospace" font-size="11">'+String(j+1).padStart(2,"0")+'</text>');
  }
  for(let j=0;j<=4;j++) parts.push('<path d="M'+(X+j*CW)+' '+top+'v'+H+'" stroke="'+(j===2?"#394539":"#858e7d")+'" stroke-width="'+(j===2?2:1)+'" '+(j===1||j===3?'stroke-dasharray="3 4"':'')+'/>');
  if(interactive) lanes.forEach((l,i)=>parts.push('<rect class="dropLane" data-lane="'+l+'" x="'+(X+i*CW)+'" y="'+top+'" width="'+CW+'" height="'+H+'"/>'));
  for(const e of c.events.filter(e=>e.a<end && e.b>base)) {
    const i=lanes.indexOf(e.lane),x=X+i*CW+8,yy=y(Math.min(e.b,end))+2,h=Math.max(2,y(Math.max(e.a,base))-yy-2), g=e.lane[1]==="G";
    const conflict=c.issues.some(issue=>issue.ids.includes(e.id));
    const col=conflict?"#94233d":g?"#617566":e.f==="L"?"#a94730":"#384d40";
    const label=feet[e.f]+" · "+(e.kind==="hold"?"持重":dirs[e.dir]);
    parts.push('<g class="symbol" data-id="'+e.id+'" '+(interactive?'role="button" tabindex="0" aria-label="'+esc(e.id+" "+laneNames[e.lane]+" "+label+" "+e.dur+"拍")+'"':'')+'><title>'+esc(e.id+" · "+label+" · "+e.dur+" 拍")+'</title><rect x="'+(x-4)+'" y="'+yy+'" width="'+(CW-8)+'" height="'+h+'" fill="transparent"/>'+glyph(e,x,yy,21,h,col,g)+(h>=19?'<text x="'+(x+26)+'" y="'+(yy+h/2+4)+'" font-size="11" fill="'+col+'">'+(e.kind==="hold"?"持重":dirs[e.dir])+'</text>':'')+'</g>');
  }
  parts.push('<text x="'+(X+CW*2)+'" y="226" text-anchor="middle" font-size="10" fill="#697063">身体中线</text>');
  if(interactive) parts.push('<g id="cursor" pointer-events="none"><path stroke="#bd5730" stroke-width="1.2" stroke-dasharray="3 4" d="M'+(X-2)+' 0h'+(CW*4+4)+'"/><path d="M'+(X-9)+' -3l6 3-6 3z" fill="#bd5730"/></g>');
  return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+W+' '+VH+'" font-family="Noto Sans CJK SC,sans-serif">'+parts.join("")+'</svg>';
}
function drawSheet(){
  $("barText").textContent="第 "+(bar+1)+" / "+score.bars+" 小节";$("prevBar").disabled=bar===0;$("nextBar").disabled=bar===score.bars-1;
  $("staff").innerHTML=sheetSVG(compiled,display(),bar);
  const svg=$("staff").querySelector("svg");
  let drag=null;
  svg.onpointerdown=e=>{
    const sym=e.target.closest(".symbol");if(!sym) return;
    stop();drag={id:sym.dataset.id,x:e.clientX,y:e.clientY};svg.setPointerCapture(e.pointerId);
  };
  const laneAt=e=>{
    const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse());
    return p.y>=Y && p.y<=Y+H ? lanes[Math.floor((p.x-X)/CW)] : null;
  };
  svg.onpointermove=e=>{
    if(!drag || Math.hypot(e.clientX-drag.x,e.clientY-drag.y)<5)return;
    svg.querySelectorAll(".dropLane").forEach(r=>r.classList.toggle("over",r.dataset.lane===laneAt(e)));
  };
  svg.onpointerup=e=>{
    if(!drag) return;
    const {id,x,y}=drag;drag=null;svg.querySelectorAll(".over").forEach(r=>r.classList.remove("over"));
    if(Math.hypot(e.clientX-x,e.clientY-y)<6) return edit(id);
    const lane=laneAt(e);if(!lane)return;
    const draft=clone(display());const symbol=draft.events.find(s=>s.id===id);
    if(symbol.kind==="hold" && lane[1]!=="S")return toast("持重符号应放在承重栏。");
    symbol.lane=lane;commit(draft);toast("已移至"+laneNames[lane]);
  };
  svg.onpointercancel=()=>{drag=null;svg.querySelectorAll(".over").forEach(r=>r.classList.remove("over"));};
  svg.onkeydown=e=>{if(e.target.dataset.id && ["Enter"," "].includes(e.key)){e.preventDefault();edit(e.target.dataset.id);}};
}
function drawTable(){
  const lo=bar*barLength(),hi=lo+barLength();
  $("tbody").innerHTML=compiled.rows.filter(s=>s.t>=lo&&(s.t<hi || s.t===compiled.end)).map(s=>'<tr data-t="'+s.t+'"><td><button aria-label="查看经过 '+frac(s.t)+' 拍">'+frac(s.t)+'</button></td><td>'+s.phase+'</td><td>'+stateFoot(s,"L")+'</td><td>'+stateFoot(s,"R")+'</td><td>'+wName[s.support]+'</td></tr>').join("");
  $("tbody").querySelectorAll("tr").forEach(tr=>tr.onclick=()=>{stop();seek(Number(tr.dataset.t));});
}
const soleOutline="M-4.2 12 C-7 11-7.4 7-6.4 2 C-6 -1-6.8-4-7-8 C-7.1-13-3.5-17 1-17.4 C5.5-17.5 7.3-14 7.6-10 C8-5 6.4-1 5.5 2 C4 6 5.4 10 2.4 12 Z";
function drawFloor(){
  const s=compiled.at(tick),lo=bar*barLength(),hi=lo+barLength(),w=470,h=212;
  const placed=compiled.placements.filter(p=>p.t>=lo && p.t<hi);
  const points=[...Object.values(compiled.at(lo).pos),...Object.values(s.pos),...placed.map(p=>p.p),...Object.values(s.air).map(a=>a.p)];
  const xs=points.map(p=>p[0]),ys=points.map(p=>p[1]),minX=Math.min(...xs),maxX=Math.max(...xs),minY=Math.min(...ys),maxY=Math.max(...ys);
  const scale=Math.min(70,265/Math.max(.8,maxX-minX),125/Math.max(.8,maxY-minY));
  const xy=p=>[w/2+(p[0]-(minX+maxX)/2)*scale,h/2+3-(p[1]-(minY+maxY)/2)*scale];
  let layer='<defs><pattern id="grid" width="23" height="23" patternUnits="userSpaceOnUse"><path d="M23 0H0V23" fill="none" stroke="#758b78" stroke-opacity=".22" stroke-width="1"/></pattern></defs><rect width="470" height="212" fill="url(#grid)"/><g fill="none" stroke="#97a893" opacity=".15"><circle cx="235" cy="106" r="47"/><circle cx="235" cy="106" r="90"/><path d="M235 0v212M0 106h470"/></g>';
  function print(p,f,style){
    const [x,y]=xy(p);let fill=style==="weight"?"#efad82":style==="contact"?"#e6e7cb":"none";
    const stroke=["air","past","future","free"].includes(style)?"#b1bf9f":"#283d32";
    const opacity=style==="future"?.46:style==="past"?.35:style==="free"?.55:1;
    return '<g transform="translate('+x+' '+y+') scale('+(f==="L"?"-":"")+'.80 1.10)" opacity="'+opacity+'"><path d="'+soleOutline+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width="1.8" '+(["air","future","free"].includes(style)?'stroke-dasharray="3 2"':'')+'/>'+(fill==="none"?'':'<path d="M-4 -3q4 2 9 1M-4 -6q4 2 9 1M-4 6l7 1" fill="none" stroke="#425445" opacity=".65" stroke-width="1.2"/>')+'</g>';
  }
  for(const f of ["L","R"]){
    const path=[compiled.at(lo).pos[f],...placed.filter(p=>p.f===f).map(p=>p.p)];
    if(path.length>1)layer+='<polyline points="'+path.map(p=>xy(p).join(",")).join(" ")+'" fill="none" stroke="#c3c5a1" opacity=".45" stroke-dasharray="2 5"/>';
  }
  placed.filter(p=>p.t!==tick).forEach(p=>layer+=print(p.p,p.f,p.t<tick?"past":"future"));
  for(const f of ["L","R"]){
    const p=s.air[f]?.p||s.pos[f],loaded=s.support==="both"||s.support===f||s.support==="transfer";
    const style=s.air[f]?"air":s.contact[f]!==true?"free":loaded?"weight":"contact";
    layer+=print(p,f,style);
    const [x,y]=xy(p),side=f==="L"?-1:1,dx=24*side;
    layer+='<path d="M'+(x+8*side)+' '+(y+1)+'l'+(9*side)+' 5h'+(7*side)+'" fill="none" stroke="#c6cfb5" opacity=".7"/><text x="'+(x+dx+side*3)+'" y="'+(y+9)+'" text-anchor="'+(f==="L"?"end":"start")+'" fill="#f5f0d9" font-size="11">'+feet[f]+'脚'+(s.air[f]?' · 姿态':s.contact[f]===false?' · 离地':'')+'</text>';
  }
  layer+='<g fill="#e7e9ce" font-size="11"><path d="M23 36V13m-5 8 5-8 5 8" fill="none" stroke="#d8ddc5" stroke-width="1.4"/><text x="36" y="24">身体正前</text></g><g transform="translate(12 190)"><rect width="194" height="17" rx="2" fill="#263d36"/><circle cx="8" cy="8" r="3.5" fill="#efad82"/><text x="16" y="12" fill="#dce1cd" font-size="10">承重</text><circle cx="55" cy="8" r="3.5" fill="#e6e7cb"/><text x="63" y="12" fill="#dce1cd" font-size="10">接触</text><path d="M102 8h12" stroke="#c3c5a1" stroke-dasharray="2 2"/><text x="120" y="12" fill="#dce1cd" font-size="10">示意路径</text></g>';
  $("floor").innerHTML='<svg viewBox="0 0 470 212" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="足迹俯视，'+esc(s.phase)+'，承重'+wName[s.support]+'">'+layer+'</svg>';
}
function drawTime(){
  const s=compiled.at(tick);$("phase").textContent=s.phase;$("weight").textContent=wName[s.support];
  $("clock").textContent=frac(tick)+" / "+frac(compiled.end)+" 拍";$("seek").value=tick;
  const p=tick-bar*barLength(),cursor=$("cursor");
  cursor.style.display=p>=0&&p<=barLength()?"":"none";
  cursor.setAttribute("transform","translate(0 "+(Y+H-p/barLength()*H)+")");
  $("staff").querySelectorAll(".symbol").forEach(g=>g.classList.toggle("playing",s.active.includes(g.dataset.id)));
  $("rangeInfo").textContent=range?"A "+frac(range.a)+" → B "+frac(range.b)+" 拍 · 第 "+pass+" 遍":"全曲播放";
  $("rangeA").hidden=$("rangeB").hidden=!range;
  const rows=[...$("tbody").rows];const selected=rows.findLast(tr=>Number(tr.dataset.t)<=tick);
  rows.forEach(tr=>tr.classList.toggle("current",tr===selected));
  $("prev").disabled=tick===0;$("next").disabled=tick===compiled.end;drawFloor();
}
function seek(value){
  tick=Math.min(compiled.end,Math.max(0,Math.round(value)));
  const bi=Math.min(score.bars-1,Math.floor(tick/barLength()));
  if(bar!==bi){bar=bi;drawSheet();drawTable();}
  drawTime();
}
$("prevBar").onclick=()=>{stop();seek((bar-1)*barLength());};
$("nextBar").onclick=()=>{stop();seek((bar+1)*barLength());};
$("prev").onclick=()=>{stop();seek(tick-UNIT/2);};$("next").onclick=()=>{stop();seek(tick+UNIT/2);};
$("seek").oninput=e=>{stop();seek(+e.target.value);};
$("mirrorBtn").onclick=()=>{stop();reflected=!reflected;sync();};
$("play").onclick=()=>{
  if(frame)return stop();
  if(compiled.issues.length)return;
  pass=1;
  if(range && (tick<range.a || tick>=range.b))seek(range.a);
  else if(tick>=compiled.end)seek(0);
  const start=performance.now(),initial=tick;
  $("play").textContent="Ⅱ 暂停";
  function advance(now){
    const value=Math.floor(initial+(now-start)*score.bpm*UNIT/60000);
    if(range) {
      const span=range.b-range.a;
      pass=1+Math.floor((value-range.a)/span);
      seek(range.a+(value-range.a)%span);
    } else if(value!==tick)seek(value);
    if(range || tick<compiled.end)frame=requestAnimationFrame(advance);else stop();
  }
  frame=requestAnimationFrame(advance);
};
function commit(draft){
  compile(draft);undoState={score,tick};score=reflected?mirror(draft):draft;sync();
}
$("undoBtn").onclick=()=>{
  if(!undoState)return;
  stop();const previous=undoState;undoState=null;score=previous.score;pass=1;sync();seek(previous.tick);toast("已撤销上次编辑");
};
document.addEventListener("keydown",e=>{
  if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==="z"&&!e.shiftKey&&!$("modal").open&&undoState){
    e.preventDefault();$("undoBtn").click();
  }
});
function opt(list,selected){return Object.entries(list).map(([v,label])=>'<option value="'+esc(v)+'"'+(String(selected)===v?' selected':'')+'>'+esc(label)+'</option>').join('');}
const field=(label,input,full=false)=>'<label class="field'+(full?' full':'')+'">'+label+input+'</label>';
function form(html,handler){
  $("dialogBody").innerHTML='<form id="form"><div class="formGrid">'+html+'</div><p class="formError" id="formError" role="alert"></p><div class="actions" id="actions"><button type="submit" class="primary">应用</button></div></form>';
  $("form").onsubmit=e=>{e.preventDefault();try{handler(Object.fromEntries(new FormData(e.target)));close();}catch(err){$("formError").textContent=err.message;}};
}
function edit(id){
  let draft=clone(display()),e=id?draft.events.find(e=>e.id===id):null;
  if(!e){let n=1;while(draft.events.some(s=>s.id==="s"+n))n++;e={id:"s"+n,lane:"LS",kind:"move",dir:"F",at:frac(Math.min(compiled.end-UNIT,Math.floor(tick/2)*2)),dur:"1"};draft.events.push(e);}
  dialog(id?"编辑符号 · "+id:"加入符号","");
  form(field("谱栏",'<select name="lane">'+opt(laneNames,e.lane)+'</select>')+
    field("动作",'<select name="kind">'+opt({move:"方向符号",hold:"持重"},e.kind)+'</select>')+
    field("方向（相对身体）",'<select name="dir">'+opt(dirs,e.dir)+'</select>',true)+
    field("起点（经过拍数）",'<input name="at" required value="'+esc(e.at)+'">')+
    field("时长（拍）",'<input name="dur" required value="'+esc(e.dur)+'">'),
    data=>{Object.assign(e,data);if(e.kind==="hold")e.dir="C";commit(draft);seek(ticks(e.at));});
  if(id){const del=document.createElement("button");del.type="button";del.className="danger";del.textContent="移除符号";del.onclick=()=>{draft.events=draft.events.filter(s=>s.id!==id);commit(draft);close();};$("actions").prepend(del);}
}
$("addBtn").onclick=()=>edit(null);
$("settingsBtn").onclick=()=>{
  const d=clone(display());dialog("谱面设置","");
  form(field("短句名称",'<input name="title" maxlength="72" required value="'+esc(d.title)+'">',true)+field("每小节拍数",'<select name="meter">'+opt({2:"2/4",3:"3/4",4:"4/4",6:"6/4"},d.meter)+'</select>')+
    field("小节数",'<input name="bars" type="number" min="1" max="8" required value="'+d.bars+'">')+
    field("起始承重",'<select name="initial">'+opt({L:"左脚",R:"右脚",both:"双脚均分","?":"未指定"},d.initial)+'</select>')+
    field("速度（BPM）",'<input name="bpm" type="number" required min="30" max="200" value="'+d.bpm+'">')+
    field("示意步幅（相对单位）",'<input name="stride" type="number" min=".4" max="1.6" step=".1" required value="'+d.stride+'">')+
    field("跟练说明",'<input name="instructions" maxlength="240" value="'+esc(d.instructions||"")+'">',true),
    data=>{Object.assign(d,data,...["meter","bars","bpm","stride"].map(k=>({[k]:+data[k]})));commit(d);});
};
function loadScore(s){compile(s);clearTimeout(noticeTimer);$("notice").textContent="";stop();score=clone(s);reflected=false;undoState=null;pass=1;tick=0;bar=0;sync();close();}
$("libraryBtn").onclick=()=>{
  dialog("短句谱库",'<p class="ds">选择一份原创短句或空白谱页。切换前可在「文件」保存当前谱。</p><div class="libList">'+Phrases.map((p,i)=>'<button data-p="'+i+'"><strong>'+esc(p.title)+'</strong><small>'+p.bars+' 小节　·　'+p.meter+'/4　·　♩ '+p.bpm+'</small></button>').join('')+'<button id="isolate"><strong>同一张向前卡</strong><small>一小节换栏练习 · 右脚起始承重</small></button><button id="blank">＋ 新建空白谱页</button></div>');
  $("dialogBody").querySelectorAll("[data-p]").forEach(b=>b.onclick=()=>loadScore(Phrases[+b.dataset.p]));
  $("isolate").onclick=()=>loadScore({...Phrases[0],bars:1,title:"同一张向前卡",instructions:"先走两拍，再把向前符号拖到左腿姿态栏，逐半拍比较左右脚。",events:[Phrases[0].events[0]]});
  $("blank").onclick=()=>loadScore({...Phrases[0],title:"我的短句",instructions:"",events:[]});
};
function download(text,type,suffix){
  const a=document.createElement("a"),url=URL.createObjectURL(new Blob([text],{type}));a.href=url;a.download=score.title.replace(/[\\/:*?"<>|]/g,"_")+(reflected?"-镜像":"")+suffix;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function csv(segment=false){
  if(compiled.issues.length) return toast("先修正谱面冲突再导出。");
  const value=v=>'"'+String(v).replaceAll('"','""')+'"';
  const samples=segment?Score.practiceRows(compiled,range):compiled.rows;
  const headings=["经过拍数","小节","阶段","左脚","右脚","承重","活动符号"];
  if(segment)headings.unshift("片段内拍数");
  const rows=[headings,...samples.map(s=>{
    const row=[frac(s.t),Math.min(score.bars,Math.floor(s.t/barLength())+1),s.phase,stateFoot(s,"L"),stateFoot(s,"R"),wName[s.support],s.active.join(" ")];
    if(segment)row.unshift(frac(s.t-range.a));
    return row;
  })];
  download("\uFEFF"+rows.map(row=>row.map(value).join(",")).join("\r\n"),"text/csv;charset=utf-8",segment?"-排练片段.csv":"-拍位.csv");
}
$("csvBtn").onclick=()=>csv();
$("rangeA").onclick=()=>{stop();pass=1;seek(range.a);};
$("rangeB").onclick=()=>{stop();seek(range.b);};
$("rangeBtn").onclick=()=>{
  const draft=clone(display()),original=range||{a:bar*barLength(),b:(bar+1)*barLength()};
  dialog("片段排练","");
  form(field("A · 起点（全曲拍数）",'<input name="from" required value="'+frac(original.a)+'">')+
       field("B · 交接点（全曲拍数）",'<input name="to" required value="'+frac(original.b)+'">')+
       '<div class="rangePreview full" id="rangePreview" aria-live="polite"></div>',
       data=>{draft.rehearsal=data;commit(draft);pass=1;seek(range.a);});
  const formEl=$("form"),preview=$("rangePreview");
  const show=()=>{
    try{
      const r=Score.practiceRange({...draft,rehearsal:Object.fromEntries(new FormData(formEl))});
      preview.innerHTML=[["入段",r.a],["交接",r.b]].map(([label,t])=>{
        const s=compiled.at(t),barNo=Math.min(score.bars,1+Math.floor(t/barLength()));
        return '<div><b>'+label+'</b> 第 '+barNo+' 小节 · '+s.phase+' · '+wName[s.support]+'</div>';
      }).join("")+'<small>循环 '+frac(r.b-r.a)+' 拍。B 为下一动作的交接点，回放到此从 A 重新开始。</small>';
    }catch(err){preview.textContent=err.message;}
  };
  formEl.oninput=show;show();$("actions").querySelector('[type="submit"]').textContent="设为循环";
  if(range){
    const clear=document.createElement("button");clear.type="button";clear.className="danger";clear.id="clearRange";clear.textContent="恢复全曲";
    clear.onclick=()=>{delete draft.rehearsal;pass=1;commit(draft);close();};
    const exp=document.createElement("button");exp.type="button";exp.className="outline";exp.id="rangeCsv";exp.textContent="导出已设片段 CSV";exp.disabled=!!compiled.issues.length;exp.onclick=()=>csv(true);
    $("actions").prepend(clear,exp);
  }
};
function svgExport(){
  const sc=display(),cols=Math.min(2,sc.bars),width=cols*443+24,height=Math.ceil(sc.bars/cols)*273+104;
  const panels=Array.from({length:sc.bars},(_,i)=>'<g transform="translate('+(12+(i%cols)*443)+' '+(84+Math.floor(i/cols)*273)+')"><text x="10" y="16" font-size="15">第 '+(i+1)+' 小节</text>'+sheetSVG(compiled,sc,i,false).replace('<svg ','<svg x="0" y="23" width="423" height="231" ')+'</g>');
  const title=esc(sc.title+(reflected?" · 镜像":""));download('<svg xmlns="http://www.w3.org/2000/svg" width="'+width+'" height="'+height+'" viewBox="0 0 '+width+' '+height+'" font-family="Noto Sans CJK SC,sans-serif"><title>'+title+'</title><rect width="100%" height="100%" fill="#fdfbf5"/><text x="20" y="33" font-size="24">'+title+'</text><text x="20" y="58" font-size="13">'+sc.meter+'/4　 ♩ '+sc.bpm+'　起始承重 '+wName[sc.initial]+'　｜　各小节由下向上读谱 · 单人足部教学简谱</text>'+panels.join("")+'</svg>',"image/svg+xml","-谱页.svg");
}
$("fileBtn").onclick=()=>{
  dialog("谱稿文件",'<div class="fileList"><button id="saveLocal">保存当前谱到本机草稿</button><button id="restore">重开本机草稿</button><hr><button id="json">下载可编辑 JSON</button><label class="fileInput">打开舞谱 JSON<input type="file" id="import" accept=".json,application/json"></label><button id="exportSvg">下载完整谱页 SVG</button><button id="exportCsv">下载全曲拍位 CSV</button></div><p class="formError" id="fileError" role="alert"></p>');
  $("exportCsv").disabled=$("exportSvg").disabled=!!compiled.issues.length;
  $("saveLocal").onclick=()=>{try{localStorage.setItem(key,JSON.stringify(display()));toast("已保存本机草稿");close();}catch(err){$("fileError").textContent="本机存储不可用，请下载 JSON。";}};
  $("restore").onclick=()=>{try{const raw=localStorage.getItem(key);if(!raw)throw Error("本机尚无已保存的草稿。");loadScore(JSON.parse(raw));}catch(err){$("fileError").textContent=err.message;}};
  $("json").onclick=()=>download(JSON.stringify(display(),null,2)+"\n","application/json",".json");
  $("exportCsv").onclick=()=>csv();$("exportSvg").onclick=svgExport;
  $("import").onchange=async ev=>{try{const f=ev.target.files[0];if(!f)return;if(f.size>150000)throw Error("单份谱文件上限为 150 KB。");loadScore(JSON.parse(await f.text()));toast("舞谱已打开");}catch(err){$("fileError").textContent="打开失败。"+err.message;ev.target.value="";}};
};
sync();

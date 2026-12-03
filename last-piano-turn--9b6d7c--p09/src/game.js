"use strict";
const $=id=>document.getElementById(id);
const storageKey="last-piano-turn/1";
const fresh=()=>({format:storageKey,acts:[[]],ended:false});
let record=fresh(),pivot="T",state,preview=null,message="";
try{const prior=localStorage.getItem(storageKey);if(prior)record=PianoRules.readRecord(LEVELS,JSON.parse(prior));}catch{}
const names={U:"上移",R:"右移",D:"下移",L:"左移","T+":"固定琴尾，顺时针转","T-":"固定琴尾，逆时针转","K+":"固定琴键，顺时针转","K-":"固定琴键，逆时针转"};
const level=()=>LEVELS[record.acts.length-1];
const moves=()=>record.acts.at(-1);
const count=()=>record.acts.reduce((s,a)=>s+a.length,0);
function save(){try{localStorage.setItem(storageKey,JSON.stringify(record));}catch{}}
function clearTip(){preview=null;message="";}
function draw(){
  study.sync();
  const l=level(),done=PianoRules.won(state,l);
  $("spread").hidden=record.ended;$("ending").hidden=!record.ended;
  $("track").innerHTML=LEVELS.map(v=>'<i class="'+(v.id<=l.id?'lit':'')+'"></i>').join("")+'<span>'+String(l.id).padStart(2,"0")+" / 05</span>";
  if(record.ended){$("endart").innerHTML=StageArt.plate("piano");$("finalcount").textContent="五幕收工，共 "+count()+" 步。";return;}
  $("extraAdvice").textContent=l.hint;
  $("act").textContent="ACT "+["I","II","III","IV","V"][l.id-1]+" / 第"+"一二三四五"[l.id-1]+"幕";
  $("plate").innerHTML=StageArt.plate(l.art);$("title").textContent=l.title;$("english").textContent=l.english;
  $("story").textContent=l.story;$("advice").textContent=l.hint;$("step").textContent=String(moves().length).padStart(2,"0")+" 步";
  $("T").setAttribute("aria-pressed",pivot==="T");$("K").setAttribute("aria-pressed",pivot==="K");
  $("undo").disabled=!moves().length;$("hint").disabled=done;
  document.querySelectorAll(".console button").forEach(b=>b.disabled=done);
  $("next").hidden=!done;$("next").textContent=l.id===5?"送琴入库 →":"前往下一幕 →";
  const swapped=PianoRules.equal(state[0],l.goal[1])&&PianoRules.equal(state[1],l.goal[0]);
  $("status").textContent=done?"两端对齐，琴已落位。":message||(swapped?"琴身已就位，两端朝向相反。请掉头。":l.id===1&&!moves().length?"把琴送到绿印上。圆点是琴尾，白键要对准键纹。":"圆环标出固定端。转动要腾出整块 2×2 空地。");
  const fixed=state[pivot==="T"?0:1],endName=pivot==="T"?"琴尾":"琴键";
  $("pin").textContent="轴 · "+endName+" "+position(fixed);
  $("scan").disabled=done;
  const direction=$("scan").value;
  const candidate=!done && direction ? PianoRules.probe(l,state,pivot+direction) : null;
  $("scanNote").hidden=!candidate || Boolean(preview);
  if(candidate){
    const directionName=direction==="+"?"顺转":"逆转";
    const inside=([x,y])=>x>=0&&y>=0&&y<l.rows.length&&x<l.rows[0].length;
    $("scanNote").textContent=directionName+"预览 · "+(candidate.blocked.some(p=>!inside(p))?"扫角超出舞台。":candidate.blocked.length?"斜纹处 "+candidate.blocked.map(position).join("、")+" 有"+l.prop+"阻挡。":"橙框内四格够用，可以转动。");
  }
  paintBoard($("board"),l,state,pivot,preview||candidate);
}
function restore(){study.latest();pivot="T";$("scan").value=level().id===1&&!moves().length?"+":"";state=PianoRules.replay(level(),moves());clearTip();draw();}
function play(action){
  if(record.ended||PianoRules.won(state,level()))return;
  const result=PianoRules.probe(level(),state,action);
  clearTip();
  if(result.blocked.length){
    preview=result;
    const outside=result.blocked.some(([x,y])=>y<0||x<0||y>=level().rows.length||x>=level().rows[0].length);
    message=outside?"到舞台边了，换个位置再试。":(result.sweep.length?"转不过去，2×2 扫角碰到":"前路被挡在 ")+result.blocked.map(position).join("、")+"。";
  }else{
    if(moves().length>=20000){message="本幕已达到记录上限，请撤销后继续。";draw();return;}
    state=result.next;moves().push(action);save();
  }
  draw();
}
for(const [action,icon] of [["U","↑"],["L","←"],["D","↓"],["R","→"]]){
  const b=document.createElement("button");b.id="move"+action;b.textContent=icon;b.setAttribute("aria-label",names[action]);b.onclick=()=>play(action);$("translations").append(b);
}
$("scan").onchange=()=>{clearTip();draw();};
for(const end of ["T","K"])$(end).onclick=()=>{pivot=end;clearTip();draw();};
$("ccw").onclick=()=>play(pivot+"-");$("cw").onclick=()=>play(pivot+"+");
$("undo").onclick=()=>{if(!moves().length)return;moves().pop();state=PianoRules.replay(level(),moves());clearTip();save();draw();};
$("hint").onclick=()=>{const a=PianoRules.nextHint(level(),state);message=a?"试试"+names[a]+"。":"这里无法通向落位，请撤销。";preview=null;draw();};
$("next").onclick=()=>{if(!PianoRules.won(state,level()))return;if(level().id===5)record.ended=true;else record.acts.push([]);save();restore();};
$("again").onclick=()=>{record=fresh();save();restore();};
$("save").onclick=()=>{
  const url=URL.createObjectURL(new Blob([JSON.stringify(record)],{type:"application/json"}));
  const a=document.createElement("a");a.href=url;a.download="散场后搬琴-步法.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),3000);
};
$("load").onclick=()=>$("file").click();
$("file").onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  try{
    if(file.size>1000000)throw Error("文件超过 1 MB");
    const next=PianoRules.readRecord(LEVELS,JSON.parse(await file.text()));
    record=next;save();restore();$("filemsg").textContent="已逐步校验并恢复步法。";
  }catch(err){$("filemsg").textContent="导入失败："+err.message;}
  e.target.value="";
};
document.addEventListener("keydown",e=>{
  if(e.repeat||e.altKey||e.metaKey||e.ctrlKey||record.ended||(e.target.matches("input,textarea,select")||e.target.closest("#study")))return;
  const map={ArrowUp:"moveU",ArrowLeft:"moveL",ArrowDown:"moveD",ArrowRight:"moveR","1":"T","2":"K",q:"ccw",e:"cw",z:"undo"};
  const id=map[e.key]||map[e.key.toLowerCase()];if(id){e.preventDefault();$(id).click();}
});
const study=createStudy(()=>record,LEVELS,names);
restore();

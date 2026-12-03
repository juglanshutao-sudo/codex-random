"use strict";
const el = id => document.getElementById(id);
const ink="#173e38", paper="#faf8ef", orange="#bd4829", muted="#9ea99a";
const results={"south-arrival":"南方抵达北终点","north-arrival":"北方抵达南终点","south-blockade":"南方封锁获胜","north-blockade":"北方封锁获胜","draw-repetition":"三次重复 · 和棋"};
let score, board, cursor=0, selection=[], mode="local", reviewing=false, busy=false;
const sideName=s=>s==="south"?"南方":"北方";
const matching=()=>board.routes.filter(r=>selection.every((p,i)=>r.path[i]===p));
const complete=()=>matching().find(r=>r.path.length===selection.length);
const writable=()=>!busy&&!reviewing&&!board.result&&!(mode==="cpu"&&board.turn==="north");
const nextStops=()=>new Set(matching().map(r=>r.path[selection.length]).filter(Boolean));

async function request(s,index,cpu=false){
  const response=await fetch("/board",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({score:s,cursor:index,computer:cpu})});
  const data=await response.json();
  if(!response.ok)throw Error(data.error||"无法读取棋谱");
  return data;
}
async function change(fn){
  if(busy)return;
  busy=true;el("error").textContent="";
  if(board)render();
  try{await fn()}catch(error){el("error").textContent="操作未完成 · "+error.message}
  finally{busy=false;if(board)render()}
}
async function update(s,index,review){
  const next=await request(s,index);
  score=s;cursor=index;reviewing=review;board=next;selection=[];
}
async function replyIfNeeded(){
  if(mode==="cpu"&&board.turn==="north"&&!reviewing&&!board.result){
    render();
    const data=await request(score,cursor,true);
    const advanced={...score,moves:[...score.moves,data.suggestion]};
    await update(advanced,advanced.moves.length,false);
  }
}
async function openLine(id){
  const response=await fetch("/examples/"+id+".json");
  if(!response.ok)throw Error("未找到线路");
  const data=await response.json();
  await update(data,0,data.moves.length>0);
  el("line").value=id;
  await replyIfNeeded();
}

const svgNS="http://www.w3.org/2000/svg";
function svg(parent,tag,attrs,text){
  const node=document.createElementNS(svgNS,tag);
  Object.entries(attrs).forEach(([k,v])=>node.setAttribute(k,String(v)));
  if(text!==undefined)node.textContent=text;
  parent.append(node);return node;
}
function station(x,y){return String.fromCharCode(65+x)+(y+1)}
function point(name){
  const n=board.size;
  if(name==="N")return [270,34];
  if(name==="S")return [270,459];
  const c=name.charCodeAt(0)-65,r=Number(name.slice(1))-1;
  return [78+384*c/(n-1),101+291*r/(n-1)];
}
function track(map,a,b,attrs={}){
  const [x1,y1]=point(a),[x2,y2]=point(b);
  svg(map,"line",{x1,y1,x2,y2,stroke:muted,"stroke-width":2,...attrs});
}
function paint(){
  const map=el("map"), n=board.size;
  map.replaceChildren();
  const allowed=writable()?nextStops():new Set();
  const route=selection.length?selection:(reviewing&&board.last?board.last.path:[]);
  const relays=selection.length?(matching()[0]?.relays||[]).filter(p=>selection.includes(p)):(reviewing&&board.last?board.last.relays:[]);
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){
    const p=station(x,y);
    if(x+1<n)track(map,p,station(x+1,y));
    if(y+1<n)track(map,p,station(x,y+1));
    if(!y)svg(map,"text",{x:point(p)[0]+(x===Math.floor(n/2)?13:0),y:74,fill:"#64776b","font-size":14,"text-anchor":"middle"},String.fromCharCode(65+x));
    if(!x)svg(map,"text",{x:35,y:point(p)[1]+4,fill:"#64776b","font-size":13,"text-anchor":"middle"},y+1);
  }
  track(map,"N",station(Math.floor(n/2),0));
  track(map,"S",station(Math.floor(n/2),n-1));
  for(let i=1;i<route.length;i++){
    const [ax,ay]=point(route[i-1]),[bx,by]=point(route[i]);
    track(map,route[i-1],route[i],{stroke:orange,"stroke-width":6,"stroke-linecap":"round"});
    const angle=Math.atan2(by-ay,bx-ax)*180/Math.PI;
    svg(map,"path",{d:"M -3 -5 L 3 0 L -3 5",transform:"translate("+((ax+bx)/2)+" "+((ay+by)/2)+") rotate("+angle+")",fill:"none",stroke:paper,"stroke-width":2.4,"stroke-linejoin":"round"});
  }
  const names=["N",...Array.from({length:n*n},(_,i)=>station(i%n,Math.floor(i/n))),"S"];
  for(const p of names){
    const [x,y]=point(p),gate=p==="N"||p==="S",tile=board.stations[p],hot=allowed.has(p),on=route.includes(p);
    const g=svg(map,"g",{transform:"translate("+x+" "+y+")",class:"node"+(hot?" hot":""),"data-station":p});
    const accessible=p+(gate?" 终点":" 站")+(tile?"，正面 "+tile[0]+"，背面 "+tile[1]:"，空")+(hot?"，可选":"");
    svg(g,"title",{},accessible);
    if(hot){
      svg(g,"rect",{x:-33,y:-33,width:66,height:66,fill:"transparent"});
      g.setAttribute("role","button");g.setAttribute("aria-label",accessible);g.setAttribute("tabindex","0");
      g.onclick=()=>selectStop(p,false);
      g.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();selectStop(p,true)}};
    }
    svg(g,"rect",{x:gate?-54:-27,y:-24,width:gate?108:54,height:48,rx:8,fill:"transparent",class:"halo",stroke:hot?orange:"none","stroke-width":1.8,"stroke-dasharray":"3 3"});
    if(gate){
      svg(g,"rect",{x:-49,y:-16,width:98,height:32,rx:14,fill:on?orange:ink});
      svg(g,"text",{x:0,y:5,fill:paper,"font-size":14,"font-weight":700,"text-anchor":"middle"},p==="N"?"N 北终点":"S 南终点");
    }else if(tile){
      svg(g,"rect",{x:-23,y:-18,width:46,height:36,rx:5,fill:hot||on?"#f6ddae":ink,stroke:on||hot?orange:ink,"stroke-width":2});
      svg(g,"text",{x:-6,y:8,"font-size":23,fill:hot||on?ink:paper,"text-anchor":"middle","font-weight":700},tile[0]);
      svg(g,"text",{x:12,y:7,"font-size":13,fill:hot||on?"#645034":"#d6e6c7","text-anchor":"middle"},"›"+tile[1]);
    }else{
      svg(g,"circle",{r:hot?11:on?8:6,fill:on?orange:hot?"#f6ddae":paper,stroke:hot||on?orange:muted,"stroke-width":hot?3:2});
    }
    if(relays.includes(p))svg(g,"circle",{cx:20,cy:-16,r:4,stroke:paper,fill:orange,"stroke-width":1.5});
  }
}
function selectStop(p,keyboard){
  if(!writable()||!nextStops().has(p))return;
  selection.push(p);render();
  if(keyboard){const next=document.querySelector("#map .hot");(next||el("send")).focus()}
}
function presentRoute(route,relays){
  if(!route.length)return "待规划";
  return route.map((p,i)=>p+(relays.includes(p)&&i>0?" ↻":"")).join(" → ");
}
function render(){
  const live=writable(), result=board.result, chosen=complete(), matches=matching();
  el("lineName").textContent=typeof score.title==="string"?score.title:"自定线路";
  el("scale").textContent=board.size+" × "+board.size+" / "+score.opening.turn.toUpperCase()+" START";
  el("turnNumber").textContent=String(cursor+(result?0:1)).padStart(2,"0");
  el("statusTag").textContent=result?"终局 / ARRIVED":reviewing?"棋谱回放 / REPLAY":board.turn==="south"?"北行 ↑ NORTHBOUND":"南行 ↓ SOUTHBOUND";
  el("turn").textContent=results[result]||(sideName(board.turn)+"发车");
  el("help").textContent=result?(result.endsWith("blockade")?"轮到的一方在最近有牌横排无路可走。":result.startsWith("draw")?"相同牌面、位置与行棋方第三次出现。":"列车在最后一步准确驶入对侧终点。"):
    reviewing?"使用下方行车记录逐手回放，或从此处开始对弈。":busy?"正在核对行车路线…":!selection.length?"从橙框站牌出发，或在清单选择完整路线。":chosen?"本条路线已完整，可确认发车。":"在图上点选下一站，虚线框标出合法接续。";
  const path=selection.length?selection:(reviewing&&board.last?board.last.path:[]);
  const relays=selection.length?(matches[0]?.relays||[]).filter(p=>selection.includes(p)):(reviewing&&board.last?board.last.relays:[]);
  el("itinerary").textContent=presentRoute(path,relays);
  const detail=document.createElement("small");
  if(selection.length){
    const pivot=relays.length?relays[relays.length-1]:selection[0];
    const startIndex=relays.length?selection.indexOf(pivot):0;
    const used=selection.length-1-startIndex;
    detail.textContent="第 "+(relays.length+1)+" 段　"+used+" / "+board.stations[pivot][0]+" 步";
    if(relays.length)detail.textContent+="　·　落定翻面 "+relays.map(p=>p+" "+board.stations[p].split("").join("→")).join("、");
  }
  else if(!path.length)detail.textContent="大数为行程，右侧小数为背面";
  else if(reviewing&&board.last)detail.textContent=board.last.relays.length?"已翻面　"+board.last.relays.map(p=>p+" "+board.stations[p][1]+"→"+board.stations[p][0]).join(" · "):"本手没有接力翻面";
  if(detail.textContent)el("itinerary").append(detail);
  const picker=el("routes");picker.replaceChildren(new Option(!live?"当前不可发车":"选择路线（"+matches.length+" 条）",""));
  if(live)matches.forEach(r=>{const option=new Option(presentRoute(r.path,r.relays),String(board.routes.indexOf(r)));if(chosen===r)option.selected=true;picker.append(option)});
  picker.disabled=!live;el("send").disabled=!live||!chosen;el("back").disabled=!live||!selection.length;
  for(const id of ["cpu","local"]){el(id).setAttribute("aria-pressed",String(mode===id));el(id).disabled=busy}
  el("modeNote").textContent=mode==="cpu"?"你执南方，电脑执北方。":"两位玩家在本机交替发车。";
  el("prev").disabled=busy||cursor===0;el("next").disabled=busy||cursor===score.moves.length;
  el("branch").disabled=busy||!reviewing||!!result;el("restart").disabled=busy;el("line").disabled=busy;
  el("upload").disabled=busy;el("download").disabled=busy;
  el("cursor").textContent="第 "+cursor+" / "+score.moves.length+" 手";
  el("story").textContent=typeof score.note==="string"?score.note:"";
  el("lastRun").textContent=board.last?"上一手　"+presentRoute(board.last.path,board.last.relays):"尚未发车";
  paint();
}
el("routes").onchange=e=>{if(e.target.value!==""&&writable()){selection=[...board.routes[Number(e.target.value)].path];render()}};
el("back").onclick=()=>{selection.pop();render()};
el("send").onclick=()=>{if(!writable()||!complete())return;const path=[...selection];change(async()=>{const next={...score,moves:[...score.moves,path]};await update(next,next.moves.length,false);await replyIfNeeded()})};
for(const id of ["cpu","local"])el(id).onclick=()=>change(async()=>{mode=id;await replyIfNeeded()});
el("line").onchange=e=>{const id=e.target.value;change(()=>openLine(id))};
el("prev").onclick=()=>change(()=>update(score,cursor-1,true));
el("next").onclick=()=>change(()=>update(score,cursor+1,true));
el("branch").onclick=()=>change(async()=>{await update({...score,moves:score.moves.slice(0,cursor)},cursor,false);await replyIfNeeded()});
el("restart").onclick=()=>change(async()=>{await update({...score,moves:[]},0,false);await replyIfNeeded()});
el("upload").onclick=()=>el("file").click();
el("file").onchange=e=>{
  const file=e.target.files[0];if(!file)return;
  change(async()=>{if(file.size>2000000)throw Error("棋谱超过 2 MB");const data=JSON.parse(await file.text());await update(data,0,data.moves?.length>0);el("line").selectedIndex=-1;await replyIfNeeded()});
  e.target.value="";
};
el("download").onclick=()=>{const url=URL.createObjectURL(new Blob([JSON.stringify(score,null,2)+"\n"],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="rebound-score.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};
el("rulesBtn").onclick=()=>el("rules").showModal();
el("closeRules").onclick=()=>el("rules").close();
change(()=>openLine("opening"));

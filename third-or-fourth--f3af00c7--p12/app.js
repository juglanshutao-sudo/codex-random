"use strict";
const $=id=>document.getElementById(id);
const color=p=>p===1?"白":"黑";
const outlook=s=>s===1?"可胜":s===0?"可和":"必败";
const storageKey="third-or-fourth.1";
let base=[], variation=[], cursor=0, active="forcing", expanded=false, explained=false, proofURL;
function parse(text) {
  const parts=text.toUpperCase().trim().match(/^([^|@]*)\|([^|@]*)@(\d+)$/);
  if(!parts) throw Error("格式示例：A3 B3 | C4 @1");
  const split=t=>t.trim()?t.trim().split(/\s+/):[];
  const opening=split(parts[1]), line=split(parts[2]), at=Number(parts[3]);
  if(at>line.length || opening.length+line.length>19) throw Error("手数超出棋谱长度");
  if(Hex.replay(opening).end) throw Error("起局必须尚未终局");
  Hex.replay(opening.concat(line));
  return {opening,line,at};
}
function notation(){return base.join(" ")+" | "+variation.join(" ")+" @"+cursor}
function choose(id) {
  active=id;
  base=studies.find(s=>s.id===id)?.base.slice()||[];
  variation=[];cursor=0;expanded=false;explained=false;
  $("feedback").textContent="";$("record").value="";render();
}
function restore(text) {
  const {opening,line,at}=parse(text);
  base=opening;variation=line;cursor=at;expanded=false;explained=false;
  active=studies.find(s=>s.base.join(" ")===opening.join(" "))?.id || (opening.length?"custom":"free");
}
function jump(at) {
  cursor=at;
  if(!cursor)explained=false;
  const redrawFocus=document.activeElement?.classList.contains("trailStep");
  render();
  if(redrawFocus)$("trail").children[cursor-1]?.focus();
  else if(document.activeElement===document.body) {
    const target=cursor ? $("back") : $("forward");
    if(!target.disabled)target.focus();
  }
}
function place(move, fromKeyboard=false) {
  const line=variation.slice(0,cursor).concat(move);
  Hex.replay(base.concat(line));
  if(!cursor)explained=false;
  variation=line;cursor++;render();
  if(fromKeyboard){
    const playable=[...$("board").querySelectorAll("button:enabled")];
    const after=playable.find(b=>b.dataset.cell>move);
    (after || playable[0] || $("back")).focus();
  }
}
function button(name,action,cls) {
  const b=document.createElement("button");b.textContent=name;b.className=cls;b.onclick=action;return b;
}
const option=(value,title)=>new Option(title,value);
studies.forEach((s,i)=>$("study").add(option(s.id,String(i+1).padStart(2,"0")+"　"+s.title)));
$("study").add(option("free","双人自由对弈"));
$("study").onchange=e=>choose(e.target.value);
$("rulesBtn").onclick=()=>{const hidden=!$("rules").hidden;$("rules").hidden=hidden;$("rulesBtn").setAttribute("aria-expanded",!hidden)};
$("back").onclick=()=>jump(cursor-1);$("forward").onclick=()=>jump(cursor+1);$("reset").onclick=()=>jump(0);
$("exportRec").onclick=()=>{$("record").value=notation();$("feedback").textContent="已写出当前棋谱，可复制保存。"};
$("importRec").onclick=()=>{
  try{restore($("record").value);render();$("feedback").textContent="已载入，可逐手回放。"}
  catch(e){$("feedback").textContent=e.message}
};
$("reveal").onclick=()=>{expanded=!expanded;render()};
function drawBoard(board,turn,end,last) {
  $("board").replaceChildren();
  for(const [i,c] of Hex.cells.entries()){
    const piece=board[i], b=button("",e=>place(c.id,e.detail===0),"cell");
    const stone=document.createElement("span");
    stone.className="stone "+["empty","white","black"][piece];stone.textContent=c.id;b.append(stone);
    b.style.left=(50+19.6*(c.q+c.r/2))+"%";
    b.style.top=(50+18.8*c.r)+"%";
    b.disabled=!!piece || !!end;
    b.setAttribute("aria-label",c.id+" "+(piece?color(piece)+"子":"空位"));
    b.dataset.cell=c.id;
    if(c.id===last)b.classList.add("last");
    for(const l of end?.lines||[]) if(l.includes(i)) b.classList.add(l.length>=4?"win":"loss");
    $("board").append(b);
  }
  $("space").textContent=board.filter(x=>!x).length+" 处空位";
  $("status").textContent=end ? end.winner ? color(end.winner)+"方获胜" : "满盘和棋" : "轮到"+color(turn)+"方落子";
  const lines=end?.lines.map(l=>l.map(i=>Hex.cells[i].id).join(" – ")).join("　/　");
  $("witness").textContent=end ? ({four:end.lines.some(l=>l.length===3)?"三四同成 · 四连优先":"四连取胜",three:"三连自陷",draw:"满盘无连线"}[end.reason])+(lines?"　"+lines:"") : (last?"末手 "+last+" · 虚线圈标记":"点选金色坐标落子");
}
function drawAnalysis(board,turn,end) {
  const open=board.filter(x=>!x).length;
  const available=!end && open<=7;
  $("reveal").disabled=!available;
  $("reveal").textContent=end?"本变化已终局":open>7?"剩余七格时可穷举评析":expanded?"收起落点评析":"展开落点评析";
  $("reveal").setAttribute("aria-expanded",available&&expanded);
  $("analysis").hidden=!(available&&expanded);
  if(proofURL) {URL.revokeObjectURL(proofURL);proofURL=null}
  if($("analysis").hidden)return;
  const nodes=Hex.tree(board,turn);
  $("analysisNote").textContent="按"+color(turn)+"方视角，双方均走最佳应手。点击落点可进入该分支。";
  $("branches").replaceChildren();
  for(const n of nodes){
    const b=button("",e=>place(n.move,e.detail===0),"branch"), coord=document.createElement("strong");
    coord.textContent=n.move;b.append(coord,document.createTextNode(outlook(n.score)+" · "+n.plies+"手"));$("branches").append(b);
  }
  const proof={format:"third-or-fourth/proof-1",base:base.concat(variation.slice(0,cursor)),branches:nodes};
  proofURL=URL.createObjectURL(new Blob([JSON.stringify(proof)],{type:"application/json"}));
  $("download").href=proofURL;$("download").download=active+"-"+cursor+".json";
}
$("explain").onclick=()=>{explained=!explained;render()};
function drawLesson(study) {
  $("assessment").hidden=!(study && cursor);
  if($("assessment").hidden)return;
  const {node,passed,reason,turn}=Lesson.assess(study,variation[0]);
  $("verdict").textContent=node.move+" · "+(passed?"首手达成目标":"首手未达目标");
  $("assessment").classList.toggle("missed",!passed);
  $("reason").textContent=reason;
  $("explain").textContent=explained?"收起最佳变化":"查看这手的最佳变化";
  $("explain").setAttribute("aria-expanded",explained);
  $("exampleLine").hidden=!explained;
  $("proofOpen").hidden=!explained;
  if(!explained)return;
  const line=Lesson.principal(node),end=Hex.replay(base.concat(line)).end;
  const reply=line.length>1 ? (passed?"对方最佳应手":"对方可以应")+line[1]+"。" : "";
  const recorded=line.map((m,i)=>color(i%2?3-turn:turn)+m).join(" → ");
  const terminal=end.winner ? color(end.winner)+"方胜" : "满盘和棋";
  $("exampleLine").textContent=reply+recorded+"，"+terminal+"。";
}
function render() {
  const current=base.concat(variation.slice(0,cursor)),{board,turn,end}=Hex.replay(current);
  const study=studies.find(s=>s.id===active);
  const custom=$("study").querySelector('[value="custom"]');
  if(active==="custom" && !custom)$("study").add(option("custom","导入的自编局面"));
  if(active!=="custom")custom?.remove();
  $("study").value=active;
  $("title").textContent=study?.title || (active==="free"?"双人对弈":"自编局面");
  $("goal").textContent=study?.goal || "同屏交替落子。可退回任意一手，改走另一条变化。";
  $("pageNo").textContent=study?"局 "+(studies.indexOf(study)+1)+" / "+studies.length:"自由棋谱";
  drawBoard(board,turn,end,variation[cursor-1]);
  drawLesson(study);
  $("count").textContent=cursor+" / "+variation.length+" 手";
  $("back").disabled=cursor===0;$("forward").disabled=cursor===variation.length;$("reset").disabled=!cursor;
  $("trail").replaceChildren();
  if(!variation.length)$("trail").textContent="尚未落子";
  variation.forEach((move,i)=>{const b=button((i+1)+". "+move,()=>jump(i+1),"trailStep"+(i+1===cursor?" active":""));$("trail").append(b)});
  drawAnalysis(board,turn,end);
  try{localStorage.setItem(storageKey,notation())}catch{}
}
try{const saved=localStorage.getItem(storageKey);if(saved)restore(saved);else base=studies[0].base.slice()}catch{base=studies[0].base.slice()}
render();

// The modal has its own cursor. Closing it restores the learner's live variation.
let proofState=null;
function showProofStep() {
  const {path,step}=proofState;
  const {board,end}=Hex.replay(base.concat(path.slice(0,step)));
  const last=path[step-1];
  const preview=$("proofPreview");preview.replaceChildren();
  for(const [i,c] of Hex.cells.entries()) {
    const cell=document.createElement("span");
    cell.className="cell proofCell"+(last===c.id?" last":"");
    cell.style.left=(50+19.6*(c.q+c.r/2))+"%";
    cell.style.top=(50+18.8*c.r)+"%";
    for(const l of end?.lines||[])if(l.includes(i))cell.classList.add(l.length>=4?"win":"loss");
    const stone=document.createElement("span");
    stone.className="stone "+["empty","white","black"][board[i]];
    stone.textContent=c.id;cell.append(stone);preview.append(cell);
  }
  $("proofAt").textContent="第 "+step+" / "+path.length+" 手 · "+last+
    (end? " · "+(end.winner?color(end.winner)+"方胜":"满盘和棋"):"");
  $("proofPrev").disabled=step<=1;$("proofNext").disabled=step>=path.length;
}
function selectExample(idx) {
  const {node,turn}=proofState;
  const reply=node.replies?.[idx];
  const path=reply?[node.move,...Lesson.principal(reply)]:[node.move];
  proofState.path=path;proofState.step=1;
  const {end}=Hex.replay(base.concat(path));
  const lines=end.lines.map(l=>l.map(i=>Hex.cells[i].id).join("–")).join(" / ");
  const explain=end.reason==="three"?"三连自陷":end.reason==="four"?"四连取胜":"盘满无连线";
  $("proofSummary").textContent="例证："+path.map((m,i)=>color(i%2?3-turn:turn)+m).join(" → ")+
    "。收束于"+explain+(lines?"（"+lines+"）":"")+"。";
  showProofStep();
}
$("proofOpen").onclick=()=>{
  const study=studies.find(s=>s.id===active);
  const {node,turn}=Lesson.assess(study,variation[0]);
  proofState={node,turn};
  $("proofHeading").textContent=node.move+" 的应对表";
  $("proofIntro").textContent=node.replies?
    "列出对方全部 "+node.replies.length+" 个应手，结果从首手"+color(turn)+"方看。选择任意应手，逐手检查双方此后最佳行棋的一条例证。":
    "首手已终局。检查棋盘上的判定线段。";
  const sel=$("replyChoice");sel.replaceChildren();sel.disabled=!node.replies;
  if(node.replies) {
    const best=Hex.preferred(node.replies);
    node.replies.forEach((r,i)=>{
      sel.add(option(String(i),color(3-turn)+r.move+" · "+color(turn)+"方"+outlook(-r.score)+" · "+r.plies+"手"+(r===best?"（最佳应手例）":"")));
      if(r===best)sel.value=String(i);
    });
  }else sel.add(option("0","已终局，无后续应手"));
  selectExample(Number(sel.value));$("proofDialog").showModal();
};
$("replyChoice").onchange=e=>selectExample(Number(e.target.value));
$("proofPrev").onclick=()=>{proofState.step--;showProofStep()};
$("proofNext").onclick=()=>{proofState.step++;showProofStep()};
$("closeProof").onclick=()=>$("proofDialog").close();

"use strict";
const $=id=>document.getElementById(id);
const color=p=>p===1?"白":"黑";
const outlook=s=>s===1?"可胜":s===0?"可和":"必败";
const storageKey="third-or-fourth.1";
let base=[], variation=[], cursor=0, active="forcing", expanded=false, proofURL;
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
  variation=[];cursor=0;expanded=false;
  $("feedback").textContent="";$("record").value="";render();
}
function restore(text) {
  const {opening,line,at}=parse(text);
  base=opening;variation=line;cursor=at;expanded=false;
  active=studies.find(s=>s.base.join(" ")===opening.join(" "))?.id || (opening.length?"custom":"free");
}
function jump(at) {cursor=at;render()}
function place(move) {
  const line=variation.slice(0,cursor).concat(move);
  Hex.replay(base.concat(line));
  variation=line;cursor++;render();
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
    const piece=board[i], b=button("",()=>place(c.id),"cell");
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
  $("witness").textContent=end ? ({four:"四连优先",three:"三连自陷",draw:"满盘无连线"}[end.reason])+(lines?"　"+lines:"") : (last?"末手 "+last+" · 虚线圈标记":"点选金色坐标落子");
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
    const b=button("",()=>place(n.move),"branch"), coord=document.createElement("strong");
    coord.textContent=n.move;b.append(coord,document.createTextNode(outlook(n.score)+" · "+n.plies+"手"));$("branches").append(b);
  }
  const proof={format:"third-or-fourth/proof-1",base:base.concat(variation.slice(0,cursor)),branches:nodes};
  proofURL=URL.createObjectURL(new Blob([JSON.stringify(proof)],{type:"application/json"}));
  $("download").href=proofURL;$("download").download=active+"-"+cursor+".json";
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

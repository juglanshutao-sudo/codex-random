"use strict";
const {square,parse,sign,setups,start,rays,moves,groups,key,step,replay,notation,computer}=Loa;
const $=id=>document.getElementById(id);
let setup="classic", mode="ai", states=[], journal=[], idx=0;
let selected=null, direction=null, focusId=parse("b8"), message="", timer, alertTimer;
const cells=[];
const isLive=()=>idx===states.length-1;
const isAuto=s=>isLive() && s.winner===null && mode==="ai" && s.side===-1;
function notify(text) {
  clearTimeout(alertTimer); $("notice").textContent=text;
  alertTimer=setTimeout(()=>$("notice").textContent="",5000);
}
function reset(id) {
  clearTimeout(timer); setup=id; states=[start(id)]; journal=[]; idx=0;
  selected=null; direction=null; message="";
  const position=states[0];
  const preferred=parse("b8");
  focusId=position.board[preferred]===position.side
    ? preferred
    : position.board.findIndex(piece=>piece===position.side);
  $("setup").value=id; render(); schedule();
}
function visit(n) {
  clearTimeout(timer); idx=n; selected=null; direction=null; message="";
  render(); schedule();
}
function perform(note) {
  const s=step(states.at(-1),note,states.map(key));
  states.push(s); journal.push(note); idx=states.length-1;
  selected=null; direction=null; message=""; render(); schedule();
}
function schedule() {
  clearTimeout(timer);
  const s=states[idx];
  if (!isLive() || s.winner!==null) return;
  if (!moves(s.board,s.side).length) {
    timer=setTimeout(()=>perform("pass"),400);
  } else if (isAuto(s)) timer=setTimeout(()=>perform(computer(s)),300);
}
function analyze(selectedRay,s) {
  const {steps,dir,occupied,issue,to,capture}=selectedRay;
  const members=occupied.map(square).sort().join("、");
  if (issue) return dir+"线共 "+steps+" 子（"+members+"）。"+issue+"。";
  const trial=step(s,notation(selectedRay),states.slice(0,idx+1).map(key));
  const outcome=trial.winner===null?"":trial.winner===0?" 这手将成和棋。":" 走后"+sign(trial.winner)+"胜。";
  return dir+"线共 "+steps+" 子（"+members+"）。"+(capture?"可吃 ":"可到 ")+square(to)+"。"+outcome;
}
function revealLine(origin, ray) {
  if (!window.matchMedia("(max-width:740px)").matches) return;
  const visible=[cells[origin], $("lensText"), cells[ray.to]].filter(Boolean);
  const bounds=visible.map(element=>element.getBoundingClientRect());
  const top=Math.min(...bounds.map(rect=>rect.top))-10;
  const bottom=Math.max(...bounds.map(rect=>rect.bottom))+10;
  if (bottom-top>window.innerHeight) return;
  if (top<0) window.scrollBy(0,top);
  else if (bottom>window.innerHeight) window.scrollBy(0,bottom-window.innerHeight);
}
function handleCell(id) {
  const s=states[idx]; focusId=id;
  if (!isLive()) {notify("正在复盘，回到当前可继续对局。");return;}
  if (s.winner!==null) {notify("此局已结束，可回看棋谱或重开。");return;}
  if (isAuto(s)) {notify("朱砂正在思考。");return;}
  if (s.board[id]===s.side) {
    selected=id===selected?null:id; direction=null; message=""; render(); return;
  }
  const path=selected===null?null:rays(s.board,selected).find(r=>r.to===id&&!r.issue);
  if (path) return perform(notation(path));
  message=selected===null?"请先选一枚"+sign(s.side)+"棋子。":"这里不是合法落点。点圆点或带框敌子，也可选方向查原因。";
  render();
}
function buildBoard() {
  const rankBar=document.querySelector(".ranks"), fileBar=document.querySelector(".files");
  for (let y=7;y>=0;y--) {
    const rank=document.createElement("span"); rank.textContent=y+1; rankBar.append(rank);
    for(let x=0;x<8;x++) {
      const id=x+y*8, btn=document.createElement("button"); cells[id]=btn;
      btn.type="button"; btn.dataset.cell=square(id);
      btn.onclick=()=>handleCell(id);
      btn.onfocus=()=>{cells[focusId].tabIndex=-1;focusId=id;btn.tabIndex=0;};
      btn.onkeydown=e=>{
        const d={ArrowRight:[1,0],ArrowLeft:[-1,0],ArrowUp:[0,1],ArrowDown:[0,-1]}[e.key];
        if (!d) return;
        e.preventDefault();
        const xx=Math.max(0,Math.min(7,x+d[0])), yy=Math.max(0,Math.min(7,y+d[1]));
        cells[xx+yy*8].focus();
      };
      $("board").append(btn);
    }
  }
  for (const file of "abcdefgh") {const span=document.createElement("span");span.textContent=file;fileBar.append(span);}
}
function render() {
  const s=states[idx], b=s.board, counts=[groups(b,1),groups(b,-1)], labels={};
  counts.forEach(parts=>parts.forEach((part,j)=>part.forEach(id=>labels[id]=j+1)));
  const paths=selected===null?[]:rays(b,selected);
  const aim=paths[direction], legal=new Set(paths.filter(r=>!r.issue).map(r=>r.to));
  const last=idx && journal[idx-1]!=="pass"?journal[idx-1].split("-").map(parse):[];
  for(let id=0;id<64;id++) {
    const el=cells[id],classes=["sq"];
    if ((id%8+(id>>3))%2) classes.push("alt");
    if (legal.has(id)) classes.push("dest");
    if (id===selected) classes.push("selected");
    if (aim?.line.includes(id)) classes.push("line");
    if (last.includes(id)) classes.push("last");
    el.className=classes.join(" "); el.tabIndex=id===focusId?0:-1;
    el.setAttribute("aria-label",square(id)+" "+(b[id]?sign(b[id])+"棋，分组 "+labels[id]:"空格")+(legal.has(id)?"，可落子":""));
    el.replaceChildren();
    if (b[id]) {
      const piece=document.createElement("span");piece.className="piece "+(b[id]===1?"black":"red");
      if ($("showGroups").checked) {const n=document.createElement("b");n.textContent=labels[id];piece.append(n);}
      el.append(piece);
    }
  }
  $("tableTitle").textContent=setups[setup][0];
  counts.forEach((parts,i)=>$("count"+(i+1)).textContent=parts.flat().length+" 子 · "+parts.length+" 队");
  $("turnCounter").textContent=s.winner!==null?"终局 / 共 "+idx+" 手":(isLive()?"对局":"复盘")+" / 第 "+(idx+1)+" 手";
  $("turnHeading").textContent=s.winner===null?sign(s.side)+(isAuto(s)?"思考中":"行棋"):s.winner===0?"和棋":sign(s.winner)+"胜";
  $("status").textContent=message||s.reason||(!isLive()?"使用棋谱前后键重看每一手。":idx===0?setups[setup][1]:"选一枚"+sign(s.side)+"棋子，再点合法落点。");
  $("lensHeading").textContent=selected===null?"读线":"读线 · "+square(selected);
  $("lensText").textContent=aim?analyze(aim,s):selected===null?"选子后可看八个方向的步幅和封路原因。":"盘上标出 "+legal.size+" 个合法落点。点方向可先预读结果。";
  $("rays").replaceChildren();
  paths.forEach((r,i)=>{
    const btn=document.createElement("button");btn.textContent=r.dir+" "+r.steps;
    btn.className=(r.issue?"":"valid")+(i===direction?" active":"");btn.setAttribute("aria-pressed",String(i===direction));
    btn.onclick=()=>{
      direction=i;
      render();
      $("rays").children[i].focus({preventScroll:true});
      revealLine(selected,r);
    };
    $("rays").append(btn);
  });
  $("records").replaceChildren();
  if(!journal.length) $("records").textContent="双方尚未落子";
  journal.forEach((note,i)=>{
    const btn=document.createElement("button");btn.textContent=(i+1)+". "+(note==="pass"?"跳过":note);
    btn.className=i+1===idx?"current":"";btn.onclick=()=>visit(i+1);
    $("records").append(btn);
  });
  $("studyOpen").disabled=s.winner!==null || isAuto(s);
  $("cursor").textContent=idx+" / "+journal.length;
  $("prev").disabled=idx===0; $("next").disabled=isLive(); $("live").disabled=isLive();
}
buildBoard();
Object.entries(setups).forEach(([id,[title]])=>$("setup").add(new Option(title,id)));
$("setup").onchange=e=>reset(e.target.value);
$("mode").onchange=e=>{mode=e.target.value; selected=null;direction=null;message="";render();schedule();};
$("showGroups").onchange=render;
$("prev").onclick=()=>visit(idx-1); $("next").onclick=()=>visit(idx+1); $("live").onclick=()=>visit(states.length-1);
$("restart").onclick=()=>reset(setup);
$("rulesBtn").onclick=()=>$("rules").showModal();
$("save").onclick=()=>{
  const doc={format:"gather-lines/1",setup,moves:journal};
  const url=URL.createObjectURL(new Blob([JSON.stringify(doc,null,2)+"\n"],{type:"application/json"}));
  const a=document.createElement("a");a.href=url;a.download="gather-lines-"+setup+".json";a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
};
$("load").onclick=()=>$("file").click();
$("file").onchange=async e=>{
  const f=e.target.files[0];if(!f)return;
  try {
    if (f.size>100000) throw Error("文件过大");
    const data=JSON.parse(await f.text());const verified=replay(data);
    clearTimeout(timer); setup=data.setup; journal=data.moves.slice(); states=verified;
    mode="local";$("mode").value=mode;$("setup").value=setup;
    visit(states.length-1);notify("已校验并读入 "+journal.length+" 手。");
  } catch(err) {notify("棋谱未读入 · "+err.message);}
  e.target.value="";
};
reset("classic");

"use strict";
const E=Hinge, B=Book, $=id=>document.getElementById(id);
const demo={stage:"needle",moves:[["r",11,16],["p",3,8],["p",12,13],["r",7,6],["p",20,21]]};
const storageKey="one-hinge/live/1";
let game={stage:"needle",moves:[]}, view=null, at=0, selected=null, tip=null, focusCell=0, machineTimer=null;
let notice="", storageWarning="", boardFeedback="", analysisKey="";
try {
  const raw=localStorage.getItem(storageKey);
  if (raw) game=B.decode(raw);
} catch {storageWarning="无法读取本机存档。你仍可导出棋谱。";}
const book=()=>view||game;
const position=()=>B.stateAt(book().stage,book().moves,view?at:game.moves.length);
function save() {
  try {localStorage.setItem(storageKey,B.encode(game.stage,game.moves));}
  catch {storageWarning="本机存档不可用，请导出棋谱。";}
}
function note(message) {notice=message; $("response").textContent=[notice,storageWarning].filter(Boolean).join(" ");}
function clearPick() {selected=null;tip=null;notice="";boardFeedback="";}
function cancelPick() {
  const anchor=selected;
  if(anchor===null) return;
  clearPick();
  boardFeedback="已取消 "+E.coord(position(),anchor)+" 的选择，转轴额度未变。";
  render();
  $("squares").children[anchor].focus({preventScroll:true});
}
const touching=(move,cell)=>move[0]==="p" ? move[1]===cell||move[2]===cell : move[1]===cell;
const endpoint=(m,anchor)=>m[1]===anchor?m[2]:m[1];
function drawBoard(s,legal) {
  const restore=document.activeElement?.classList.contains("square");
  const occ=E.cells(s),goals=selected===null?[]:legal.filter(m=>touching(m,selected)).map(m=>endpoint(m,selected));
  $("pieces").replaceChildren(); $("squares").replaceChildren();
  for (const [p,a,b] of s.tiles) {
    const horizontal=Math.floor(a/s.w)===Math.floor(b/s.w),block=document.createElement("div");
    block.className="piece "+(p===0?"h":"v");
    block.style.gridColumn=(a%s.w+1)+" / span "+(horizontal?2:1);
    block.style.gridRow=(Math.floor(a/s.w)+1)+" / span "+(horizontal?1:2);
    if(horizontal) block.style.gridTemplateColumns="1fr 1fr";else block.style.gridTemplateRows="1fr 1fr";
    block.append(document.createElement("i"),document.createElement("i"));$("pieces").append(block);
  }
  for(let i=0;i<occ.length;i++){
    const btn=document.createElement("button"),piece=s.tiles[occ[i]],coord=E.coord(s,i);
    btn.type="button";btn.className="square"+(!piece?" empty":"")+(i===selected?" chosen":"")+
      (goals.includes(i)?" target":"")+(tip?.slice(1).includes(i)?" tip":"");
    btn.tabIndex=i===focusCell?0:-1;
    let contents="空格";
    if(piece) contents=(piece[0]===0?"横方":"竖方")+"骨牌，另一端 "+E.coord(s,piece[1]===i?piece[2]:piece[1]);
    btn.setAttribute("aria-label",coord+"，"+contents+(goals.includes(i)?"，可选目标":"")+(i===selected?"，已选":""));
    btn.onclick=()=>pick(i);
    btn.onfocus=()=>{focusCell=i;for (const b of $("squares").children)b.tabIndex=b===btn?0:-1;};
    btn.onkeydown=ev=>{
      const d={ArrowUp:-5,ArrowDown:5,ArrowLeft:-1,ArrowRight:1}[ev.key];
      if(d){ev.preventDefault();if(E.adjacent(s,i,i+d)) $("squares").children[i+d].focus();}
      if(ev.key==="Escape"){ev.preventDefault();cancelPick();}
    };
    $("squares").append(btn);
  }
  if(restore)$("squares").children[focusCell].focus({preventScroll:true});
}
function updateBoardCaption(s, legal, record, n) {
  const status=$("turn").textContent;
  $("board-turn").textContent=status+" · 我的轴"+(s.pins[0]?"可用":"已用");
  $("cancel-selection").hidden=selected===null;
  let message;
  if(selected!==null) {
    const choices=legal.filter(m=>touching(m,selected));
    const anchor=E.coord(s,selected);
    const targets=choices.map(m=>E.coord(s,endpoint(m,selected))).join("、");
    message=choices[0][0]==="r"
      ? "固定 "+anchor+"。点 "+targets+" 花 1 枚轴；再点 "+anchor+" 可取消。"
      : "已选 "+anchor+"。点 "+targets+" 放置；再点原格可取消。";
  } else if(tip) {
    message=notice;
  } else if(boardFeedback) {
    message=boardFeedback;
  } else if(view) {
    message=n ? "第 "+n+" 手 · "+E.label(s,record.moves[n-1]) : "从此局面开始复盘。";
  } else if(n && s.turn===0) {
    message="机器应手 · "+E.label(s,record.moves[n-1])+"。";
  } else if(n && s.turn===1) {
    message="你已"+E.label(s,record.moves[n-1])+"。";
  } else {
    message=legal.some(m=>m[0]==="p") ? "点空格开始放置，或点己方端点转轴。" : "没有横向空位。点己方端点选择转轴。";
  }
  $("board-guide").textContent=message;
}

const studyNotes={
  needle:"双方都留轴时，横方只有固定 B3 转到 B4 能赢。双方都用过轴时，唯一胜着变成横放 A5–B5。",
  reserve:"即使胜着还是横放 B3–C3，横方手里的轴也有价值。只给竖方留轴，横方的两种放置都会输。",
  last:"恢复竖方的轴，横方的六个转轴全都失去胜势。实局中只有横方有轴，固定 E3 往上或往下都能赢。"
};
function updateAnalysis() {
  if(!$("analysis").open) return;
  const id=book().stage;
  const starting=$("analysis-scope").value==="start";
  const s=starting ? B.base(id) : position();
  const cacheKey=[id,starting,E.key(s)].join(" / ");
  if(analysisKey===cacheKey) return;
  analysisKey=cacheKey;
  const side=s.turn===0?"横方":"竖方";
  const name=B.scenarios[id].title+" · "+(starting?"起始盘":"当前盘");
  const rows=E.comparePins(s);
  $("analysis-rows").replaceChildren();
  $("analysis-table").hidden=!rows;
  $("analysis-intro").textContent=rows
    ? name+"，"+side+"先行。棋子与轮次固定。标有「实局」的是实际额度，其余三行是假设。"
    : name+"的空格超过九格。可选一个残局，或在自由局剩九格以内时查看当前盘。";
  $("analysis-reading").textContent="";
  if(!rows) return;
  $("analysis-caption").textContent=side+"先行 · 各资源组合的终局搜索";
  for(const row of rows) {
    const tr=document.createElement("tr");
    tr.classList.toggle("actual",row.actual);
    for(const available of row.pins) {
      const td=document.createElement("td");td.textContent=available?"可用":"已用";tr.append(td);
    }
    const cell=document.createElement("td");
    cell.textContent=!row.exact ? "搜索达上限，未判定" : !row.legalCount ? "无合法行动，立即负" :
      row.winners.length ? row.winners.map(move=>E.label(s,move)).join("；") : "有合法行动，最佳应对下均负";
    if(row.actual) {
      const badge=document.createElement("strong");badge.className="actual-label";badge.textContent="实局";cell.prepend(badge);
    }
    tr.append(cell);$("analysis-rows").append(tr);
  }
  if(starting && studyNotes[id]) $("analysis-reading").textContent=studyNotes[id];
}

function render(){
  const r=book(),cfg=B.scenarios[r.stage],s=position(),legal=E.moves(s),n=view?at:r.moves.length;
  $("stage").value=r.stage;$("stage-stamp").textContent=cfg.mark;$("board-stage").textContent=cfg.title;
  $("desk-title").textContent=cfg.title;$("objective").textContent=cfg.note;
  for(const [i,id] of ["humanpin","aipin"].entries()){
    $(id).textContent=s.pins[i]?"可用":"已用";$(id).parentElement.previousElementSibling.classList.toggle("spent",!s.pins[i]);
  }
  $("turn").textContent=!legal.length?(s.turn===1?"终局 · 横方胜":"终局 · 竖方胜"):view?"复盘 · 第 "+n+" 手":s.turn===0?"轮到横方":"机器思考中";
  let guide=!legal.length?"轮到的一方已无合法放置或转轴。":view?"使用上一手、下一手或棋谱条目查看局面。":s.turn===1?"机器正在选择落点。":selected!==null?"请选择虚线圈内的目标。再点原格可取消。":legal.some(m=>m[0]==="p")?(s.pins[0]?"点空格放置；点自己的骨牌端点转轴。":"转轴已用。点一个空格，再点相邻空格放置。"):"已无横向空位。点自己的骨牌端点转轴。";
  $("guide").textContent=guide;$("lamp").style.background=s.turn===0?"var(--blue)":"var(--orange)";
  $("hint").disabled=Boolean(view)||s.turn!==0||!legal.length;
  $("recordcount").textContent=(view?"复盘":"对局")+" · "+n+" / "+r.moves.length+" 手";
  $("prev").disabled=n===0;$("next").disabled=!view||n===r.moves.length;$("live").disabled=!view;
  $("response").textContent=[notice,storageWarning].filter(Boolean).join(" ");
  updateBoardCaption(s,legal,r,n);
  drawBoard(s,legal);
  updateAnalysis();
  $("line").replaceChildren();
  for(let i=0;i<=r.moves.length;i++) {
    const li=document.createElement("li"),button=document.createElement("button");
    button.textContent=i===0?"起始局面":i+" "+(i%2===1?"横":"竖")+" · "+E.label(s,r.moves[i-1]);
    if(i===n){button.className="active";button.setAttribute("aria-current","step");}
    button.onclick=()=>review(r,i);li.append(button);$("line").append(li);
  }
}
function schedule(){
  clearTimeout(machineTimer);
  if(view)return;
  const s=position();
  if(s.turn!==1||!E.moves(s).length)return;
  machineTimer=setTimeout(()=>{
    const answer=E.advise(s);
    if (!answer.move)return;
    game.moves.push(answer.move);save();clearPick();
    notice="机器"+E.label(s,answer.move)+"。"+(answer.exact?"本手按终局搜索。":"本手按两层机动性估计。");render();
  },260);
}
function pick(i){
  const s=position(),legal=E.moves(s);focusCell=i;
  if(view||s.turn!==0||!legal.length)return;
  if(selected===i){cancelPick();return;}
  if(selected!==null){
    const chosen=legal.find(m=>touching(m,selected)&&endpoint(m,selected)===i);
    if(chosen){game.moves.push(chosen);save();clearPick();render();schedule();return;}
  }
  const available=legal.filter(m=>touching(m,i));
  if(!available.length) {$("board-guide").textContent=selected!==null?"此格不可用。请点虚线目标，或再点固定端取消。":"此格不能作为起点。点可用空格或己方端点。";note("此格不能作为这一步的起点。"+(selected!==null?"请点虚线目标或重新选格。":"请选择空格或可转动的己方端点。"));return;}
  selected=i;tip=null;boardFeedback="";notice="已选 "+E.coord(s,i)+" · "+(available[0][0]==="p"?"放置":"固定端");render();
}
function review(r,n) {
  clearTimeout(machineTimer);view=r;at=n;clearPick();render();
}
function restart(stage) {
  clearTimeout(machineTimer);view=null;game={stage,moves:[]};focusCell=0;clearPick();save();render();
}
$("rules-link").onclick=()=>{
  $("rules").open=true;
  $("rules").querySelector("summary").focus({preventScroll:true});
};
$("cancel-selection").onclick=cancelPick;
$("analysis").ontoggle=updateAnalysis;
$("analysis-scope").onchange=updateAnalysis;
$("stage").onchange=e=>restart(e.target.value);
$("reset").onclick=()=>restart(book().stage);
$("hint").onclick=()=>{
  const s=position(),answer=E.advise(s);selected=null;boardFeedback="";tip=answer.move;
  const reason=answer.exact?(answer.scores.some(x=>x.v===1)?"可迫使对方最终无步可走。":"所有应手都可能被对方逼停。"):"基于未来两手的可行动数。";
  notice=(answer.exact?"终局搜索":"机动性估计")+" · "+E.label(s,tip)+"。"+reason;render();
};
$("prev").onclick=()=>review(book(),(view?at:game.moves.length)-1);
$("next").onclick=()=>review(book(),at+1);
$("live").onclick=()=>{view=null;clearPick();render();schedule();};
$("demo").onclick=()=>review(demo,0);
function showIO(read){
  $("io").hidden=false;$("read").hidden=!read;$("filemsg").textContent="";
  $("notation").value=read?"":B.encode(book().stage,book().moves);
  $("notation").readOnly=!read;$("notation").focus();
  if(!read){$("notation").select();$("filemsg").textContent="可复制整份棋谱，或保存为 .json 文件。";}
}
$("export").onclick=()=>showIO(false);$("import").onclick=()=>showIO(true);
$("read").onclick=()=>{try{
  const r=B.decode($("notation").value);review(r,0);$("io").hidden=true;note("棋谱已打开。按下一手查看。");
}catch(e){$("filemsg").textContent=e.message;}};
$("close").onclick=()=>{$("io").hidden=true;$("import").focus();};
render();schedule();

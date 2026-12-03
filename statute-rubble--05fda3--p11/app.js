const e=Statutes, books=Archives.map(e.compile), $=id=>document.getElementById(id);
const ordinals=["壹","贰","叁"], labels={U:"↑",D:"↓",L:"←",R:"→",S0:"印水",S1:"印山"};
let index=0,board,state,history=[],selected=0,movie=null,notice="";
function chooseLevel(i) {
  index=i;board=books[i];state=e.initial(board);history=[];selected=0;movie=null;
  notice="用方向键移动印官，碰到法条即可推移。";render();
}
function act(action) {
  if(movie) return;
  const result=e.turn(board,state,action);
  if(result.reason){notice=result.reason+"。";render();return;}
  history.push({before:state,action});
  state=result.state;
  const pushed=board.laws.findIndex((_,i)=>state.bars[i]!==history.at(-1).before.bars[i]);
  if(pushed>=0)selected=pushed;
  if(action.startsWith("S")){
    const i=Number(action[1]);selected=i;
    notice=board.laws[i].words+"已凝墙，"+board.laws[i].gate+"已开。";
  }else if(e.won(board,state))notice=index===2?"三卷已结。可重放实录，查验每次封墙。":"出关成功。可进入下一卷，或重放行棋。";
  else notice=pushed>=0?"整条已推移。落印位置随法条移动。":"印官位于 "+e.coord(board,state.actor)+"。";
  render();
}
function undo(){
  if(movie||!history.length)return;
  const last=history.pop();state=last.before;
  if(last.action.startsWith("S"))selected=Number(last.action[1]);
  notice="已撤回"+labels[last.action]+"。";render();
}
function replay(own) {
  if(movie)return;
  const path=own?history.map(h=>h.action):e.solve(board).path;
  const snapshots=[e.initial(board)], selections=[0];
  for(const a of path){
    const before=snapshots.at(-1), next=e.turn(board,before,a).state;
    const moved=board.laws.findIndex((_,i)=>before.bars[i]!==next.bars[i]);
    const law=a.startsWith("S")?Number(a[1]):moved;
    selections.push(law>=0?law:selections.at(-1));
    snapshots.push(next);
  }
  movie={path,snapshots,selections,at:0,own,inspect:null};notice=own?"正在重放本局实录。":"正在逐步重演从开局出发的最短解。";
  render();$("board").scrollIntoView({block:"center"});
}
function img(name,alt="",cls=""){const image=document.createElement("img");image.src="art/"+name+".png";image.alt=alt;image.className=cls;return image;}
function firstLesson() {return !movie && index===0 && !history.length;}
function renderGrid(s,grid=$("board"),forecast=null) {
  const frag=document.createDocumentFragment(),desc=[];
  for(let p=0;p<board.tiles.length;p++) {
    const tile=board.tiles[p],cell=document.createElement("div"),law=e.owner(board,s,p);
    cell.className="cell"+(tile==="#"?" stone":"");
    const names=[], c=e.coord(board,p);
    if(grid.id==="board" && firstLesson() && c==="C4")cell.classList.add("pushHere");
    if(e.eyeCount(board,s)===board.eyes.length && !e.won(board,s) && tile===">")cell.classList.add("readyExit");
    if(forecast && forecast.includes(p))cell.classList.add("affected");
    if(tile==="#")names.push("界石");
    const gateIndex="ab".indexOf(tile);
    if(gateIndex>=0){
      const closed=e.gateClosed(board,s,p);
      cell.append(img(closed?"gate":"open"));
      if(!closed)cell.classList.add("openGate");
      const tag=document.createElement("span");tag.className="gatechar";tag.textContent=board.laws[gateIndex].gate[0];cell.append(tag);
      names.push(board.laws[gateIndex].gate+(closed?"闭":"开"));
    }else if(tile===">"){cell.append(img("exit"));names.push("出口");}
    else if(tile==="*"){cell.append(img("eye"));names.push("镇眼");}
    else if(tile==="+"){cell.append(img("marker"));names.push("护碑");}
    if(law>=0){
      const sealed=e.sealed(s,law),place=e.cells(board,s,law).indexOf(p);
      const block=document.createElement("span");block.className=["bar",sealed?"sealed":"",board.laws[law].vertical?"vertical":"",place===0?"start":place===2?"end":""].join(" ");
      block.textContent=board.laws[law].words[place];
      cell.append(block);
      names.push((sealed?"废法墙":"法条")+board.laws[law].words+"第"+(place+1)+"字");
      if("*+".includes(tile)){const mark=document.createElement("span");mark.className="symbol"+(tile==="+"?" protect":"");mark.textContent=tile==="*"?"◇":"护碑";cell.append(mark);}
    }
    if(p===s.actor){cell.append(img("officer","","actor"));names.push("印官");}
    cell.title=c+" "+(names.join(" · ")||"空地");
    if(names.length && tile!=="#")desc.push(cell.title);
    frag.append(cell);
  }
  grid.replaceChildren(frag);grid.setAttribute("aria-label","六乘六棋盘。"+desc.join("。"));
}
function render(){
  const s=movie?movie.snapshots[movie.at]:state;
  const shown=movie?(movie.inspect??movie.selections[movie.at]):selected;
  $("volumeNo").textContent="第"+ordinals[index]+"卷";
  $("locale").textContent=board.subtitle;$("levelTitle").textContent=board.name;$("brief").textContent=board.brief;
  $("count").textContent=String(movie?movie.at:history.length).padStart(2,"0");
  $("eyes").textContent=e.eyeCount(board,s)+" / "+board.eyes.length;
  $("mobileGoal").textContent="压住全部镇眼，再走到出口　"+$("eyes").textContent;
  [...$("volumes").children].forEach((btn,i)=>btn.setAttribute("aria-current",String(i===index)));
  renderGrid(s);
  $("laws").replaceChildren();
  board.laws.forEach((law,i)=>{
    const button=document.createElement("button");button.className="lawbtn";button.textContent=law.words+(e.sealed(s,i)?" · 废":"");
    button.setAttribute("aria-pressed",String(i===shown));button.onclick=()=>{if(movie)movie.inspect=i;else selected=i;render();$("laws").children[i].focus()};$("laws").append(button);
  });
  const law=board.laws[shown],coords=e.cells(board,s,shown).map(p=>e.coord(board,p));
  const sealed=e.sealed(s,shown);
  $("lawStatus").textContent=sealed?"废止 · "+law.gate+"已开":"生效 · "+law.gate+"关闭";
  $("preview").textContent=(sealed?"墙源「"+law.words+"」":"落印成墙")+"　"+coords.join(" · ")+(sealed?"。":"。"+(e.preview(board,s,shown)||"可落印。"));
  const blocked=e.preview(board,s,shown);
  $("trySeal").hidden=sealed||!!movie;
  $("stamp").hidden=sealed;
  $("stamp").classList.toggle("blocked",!!blocked);
  $("stamp").setAttribute("aria-label",blocked?"查看暂缓落印原因":"废止落印");
  $("stamp").innerHTML=blocked?"暂缓落印":"废止落印 <kbd>X</kbd>";
  $("sealOutcome").hidden=!sealed;
  const ready=e.eyeCount(board,s)===board.eyes.length;
  $("sealOutcome").textContent=law.gate+"已开 · "+(ready?"前往出口":"继续安置另一条法");
  const showPrompt=firstLesson() || (ready && !movie && !e.won(board,s));
  $("actionPrompt").hidden=!showPrompt;
  $("actionPrompt").textContent=firstLesson()?"先按 ↑，把法条推离护碑、移上镇眼。":"镇眼已压住，前往金框标出的出口。";
  document.querySelector('[data-move=U]').classList.toggle("firstMove",firstLesson());
  $("stamp").disabled=!!movie||sealed||e.won(board,state);$("undo").disabled=!!movie||!history.length;
  $("reset").disabled=!!movie;$("status").textContent=notice;
  document.querySelectorAll("[data-move]").forEach(b=>b.disabled=!!movie||e.won(board,state));
  $("recordCount").textContent=movie?"回放中":"本局 "+history.length+" 步";
  $("log").textContent=history.length?history.map(h=>labels[h.action]).join("　"):"尚未行棋。移动、推条与落印都会逐步记下。";
  $("next").hidden=!!movie||!e.won(board,state)||index===books.length-1;
  $("replay").disabled=!!movie||!history.length;$("solution").disabled=!!movie;$("hint").disabled=!!movie;$("movie").hidden=!movie;
  if(movie){
    $("movieText").textContent=(movie.own?"本局实录":"最短解")+" · "+movie.at+" / "+movie.path.length+"　"+(movie.at?labels[movie.path[movie.at-1]]:"起局")+(e.won(board,s)?" · 已出关":"");
    $("back").disabled=movie.at===0;$("forward").disabled=movie.at===movie.path.length;
  }
}

let trial=null;
function drawTrial(after) {
  const law=board.laws[selected],s=after?trial.result.state:state;
  const changed=trial.result.reason?[]:[...trial.footprint,trial.gate];
  renderGrid(s,$("trialBoard"),changed);
  $("showNow").setAttribute("aria-pressed",String(!after));
  $("showAfter").setAttribute("aria-pressed",String(after));
  $("trialState").textContent=trial.result.reason?"印被驳回，棋盘保持原状。":
    (after?"试印后":"试印前")+" · 金框圈出法条与"+law.gate+"。";
}
function openTrial() {
  if(movie || e.sealed(state,selected))return;
  const law=board.laws[selected],result=e.turn(board,state,"S"+selected);
  const footprint=e.cells(board,state,selected),gate=board.tiles.indexOf("ab"[selected]);
  trial={result,footprint,gate};
  const letters=footprint.map((p,j)=>law.words[j]+" "+e.coord(board,p)).join("、");
  const before=e.eyeCount(board,state),after=e.eyeCount(board,result.state);
  $("trialLaw").textContent=law.words+" · 第"+(history.length+1)+"步假设";
  $("trialWalls").textContent=result.reason?result.reason+"；三字仍可移动。":law.words+" → "+letters+" 三格固定。";
  $("trialGate").textContent=e.coord(board,gate)+" "+law.gate+(result.reason?"保持关闭。":"由关闭变为开放。");
  const covered=footprint.filter(p=>board.eyes.includes(p)).map(p=>e.coord(board,p));
  $("trialEyes").textContent=(covered.length&&!result.reason?covered.join("、")+" 新承墙。":"无新增承墙。")+"全院 "+before+" → "+after+" / "+board.eyes.length;
  $("judge").hidden=!!result.reason;$("verdict").textContent="";
  $("showAfter").disabled=!!result.reason;
  drawTrial(!result.reason);$("trial").showModal();
}
$("trySeal").onclick=openTrial;
$("showNow").onclick=()=>drawTrial(false);$("showAfter").onclick=()=>drawTrial(true);
$("judge").onclick=()=>{
  const r=e.solve(board,trial.result.state);
  $("verdict").textContent=r.path?"此处落印后仍可通关，最少还需 "+r.path.length+" 步。":
    "此处落印后无解。已查尽全部 "+r.visited+" 个可达局面。";
};
$("closeTrial").onclick=()=>$("trial").close();
$("trial").addEventListener("close",()=>{trial=null;});

books.forEach((b,i)=>{const button=document.createElement("button");const n=document.createElement("b");n.textContent=ordinals[i];button.append(n,b.name);button.onclick=()=>chooseLevel(i);$("volumes").append(button)});
$("undo").onclick=undo;$("reset").onclick=()=>chooseLevel(index);$("next").onclick=()=>chooseLevel(index+1);
$("stamp").onclick=()=>act("S"+selected);$("help").onclick=()=>$("manual").showModal();$("closeHelp").onclick=()=>$("manual").close();
document.querySelectorAll("[data-move]").forEach(b=>b.onclick=()=>act(b.dataset.move));
$("hint").onclick=()=>{notice=board.tip;render();$("status").scrollIntoView({block:"nearest"})};
$("solution").onclick=()=>replay(false);$("replay").onclick=()=>replay(true);
$("forward").onclick=()=>{movie.at++;movie.inspect=null;render()};$("back").onclick=()=>{movie.at--;movie.inspect=null;render()};
$("closeMovie").onclick=()=>{movie=null;notice="已回到自己的局面。";render()};
document.addEventListener("keydown",event=>{
  if(event.metaKey||event.altKey||event.ctrlKey||$("manual").open||$("trial").open||movie)return;
  const k=event.key.toLowerCase(),a={arrowup:"U",arrowdown:"D",arrowleft:"L",arrowright:"R",w:"U",s:"D",a:"L",d:"R"}[k];
  if(a){event.preventDefault();act(a);}else if(k==="x"){event.preventDefault();act("S"+selected);}else if(k==="z"){event.preventDefault();undo();}
});
chooseLevel(0);

"use strict";
const $=id=>document.getElementById(id), C=Cairn;
const names={W:"盐白",B:"墨绿",A:"锚石"};
let study="fork", moves=[], state, source, candidate=null, pinned=null, witness=null, focusKey="C3", note="";
const cache=new Map();
function initialSource() {
  const initial=C.studies[study].start;
  return !moves.length && initial && C.goals(state,initial).length ? initial : null;
}
function opening(id) {
  study=id; moves=[]; state=C.create(id); resetPreview(); render();
}
function resetPreview() {
  source=initialSource(); candidate=null; pinned=null; witness=null; note="";
  focusKey=source || C.actions(state)[0]?.[0] || Object.keys(state.board)[0];
}
function choose(k) {
  focusKey=k;
  if (state.passes===2) return;
  const stack=state.board[k];
  if (source && C.goals(state,source).includes(k)) {
    candidate=[source,k]; witness=null;note="";
  } else if (C.goals(state,k).length) {
    source=k;candidate=null;witness=null;note="";
  } else {
    note=!stack ? k+" 是空格。" : k+" · "+stack.map(id=>names[id[0]]).join(" / ")+"（底至顶）。此堆不能作为当前起点。";
  }
  render();
}
function apply(move) {
  state=C.step(state,move).state; moves.push(move);resetPreview(); render();
}
function pos(k) {
  const [q,r]=C.xy(k); return [250+Math.sqrt(3)*42*(q+r/2),196+63*r];
}
function points(x,y) {
  return Array.from({length:6},(_,i)=>{const a=Math.PI*(i/3-1/6);return (x+42*Math.cos(a))+","+(y+42*Math.sin(a));}).join(" ");
}
function tile(k,preview) {
  const [x,y]=pos(k), goals=source?C.goals(state,source):[];
  let stack=state.board[k], dropped=false;
  if (preview) {stack=preview.state.board[k] || preview.lost[k];dropped=Object.hasOwn(preview.lost,k);}
  const label=stack?names[C.side(stack)]+"，"+stack.length+" 层"+(stack.some(id=>id[0]==="A")?"，含锚":""):"空格";
  let art="";
  if (stack) {
    const side=C.side(stack), fills={W:"#fbf3d5",B:"#345345",A:"#b64d35"}, edges={W:"#a89f7c",B:"#193c30",A:"#813c2a"};
    const y1=y-3, layers=Math.min(3,stack.length);
    art+='<ellipse cx="'+(x+2)+'" cy="'+(y1+6)+'" rx="21" ry="16.5" fill="#6f7360" opacity=".25"/>';
    for (let i=layers-1;i>=0;i--) {
      const c=i===0?side:stack[stack.length-1-i][0];
      art+='<ellipse cx="'+x+'" cy="'+(y1+i*3)+'" rx="20" ry="17" fill="'+fills[c]+'" stroke="'+edges[c]+'" stroke-width="1.5"/>';
    }
    art+='<ellipse cx="'+x+'" cy="'+(y1-1)+'" rx="16.4" ry="13.6" fill="none" stroke="'+edges[side]+'" opacity=".4"/>';
    art+='<text class="number" x="'+x+'" y="'+(y1+6)+'" fill="'+(side==="W"?"#3c4638":"#fff7df")+'">'+stack.length+'</text>';
    if (stack.some(id=>id[0]==="A")) art+='<path class="anchorDiamond" d="M '+(x+15)+' '+(y1-16)+' l 5 5 -5 5 -5 -5 z"/>';
  } else art+='<circle cx="'+x+'" cy="'+(y-1)+'" r="2" fill="#b6bcab"/>';
  if (goals.includes(k)) art+='<ellipse class="target" cx="'+x+'" cy="'+(y-3)+'" rx="25" ry="22"/>';
  if (source===k || candidate?.[1]===k) art+='<ellipse class="selected" cx="'+x+'" cy="'+(y-3)+'" rx="28" ry="25"/>';
  if (dropped) art+='<path class="loss" d="M '+(x-19)+' '+(y-21)+' l 38 36 M '+(x+19)+' '+(y-21)+' l -38 36"/>';
  return '<g class="cell" role="button" tabindex="'+(focusKey===k?0:-1)+'" data-key="'+k+'" aria-label="'+k+'，'+label+(dropped?"，将消失":"")+'"><polygon points="'+points(x,y)+'" fill="transparent"/>'+art+'<text class="coord" x="'+x+'" y="'+(y+30)+'">'+k+'</text></g>';
}
function draw(preview) {
  let svg=C.cells.map(k=>{const [x,y]=pos(k);return '<g class="cell '+(k===source?'active':'')+'"><polygon class="tile" points="'+points(x,y)+'"/></g>';}).join("");
  if (preview&&witness) {const route=preview.paths[witness];if (route) svg+='<polyline class="path" fill="none" points="'+route.map(k=>pos(k).join(",")).join(" ")+'"/>';}
  svg+=C.cells.map(k=>tile(k,preview)).join("");
  $("board").innerHTML=svg;
}
function countLost(p) {return Object.values(p.lost).reduce((sum,s)=>sum+s.length,0);}
function signed(n) {return n>0?"+"+n:String(n);}
function branch(move,label) {
  if (!move) return '<div class="branch"><b>'+label+'</b><p>请再选一个不同的落点或起点。</p></div>';
  const p=C.step(state,move), margin=C.solve(p.state,cache), loc=move[1], route=p.paths[loc];
  return '<div class="branch"><b>'+label+'　'+move.join(" → ")+'</b><p>移除 '+countLost(p)+' 子 · 最优终局白方分差 '+signed(margin)+'</p><span>落点'+(route?'通锚　'+route.join(" → "):'随孤岛消失')+'</span></div>';
}
function render() {
  const info=C.studies[study], actual=C.scores(state.board), legal=C.actions(state),
    end=state.passes===2, pass=legal.length===1&&legal[0]===null;
  const preview=candidate?C.step(state,candidate):null;
  if (preview&&!preview.paths[witness]) witness=preview.paths[candidate[1]]?candidate[1]:Object.keys(preview.paths).sort()[0];
  $("study").value=study;$("heading").innerHTML=info.name+' <em>'+info.english+'</em>';$("objective").textContent=info.aim;
  $("turn").textContent=end?(actual.W===actual.B?"平局":(actual.W>actual.B?"盐白":"墨绿")+"胜出"):names[state.turn]+"行棋";
  $("turnmark").className=state.turn==="W"?"w":"b";$("ply").textContent=end?"终局":"第 "+(moves.length+1)+" 手";
  const goals=source?C.goals(state,source):[];
  $("instruction").textContent=note || (end?"连续两次停手。最终子数为 "+actual.W+" 比 "+actual.B+"。":pass?"当前无合法移动，请停手。":source?
    source+" · "+state.board[source].length+" 层。"+(candidate?"下方为这手的预计结果。":"挑一个落点预演。"):"选择一个己方棋堆开始预演。");
  $("destinations").innerHTML=goals.map(k=>'<button data-goal="'+k+'" aria-pressed="'+(candidate?.[1]===k)+'">'+k+'</button>').join("");
  if (preview) {
    const keys=Object.keys(preview.lost).sort(), lost=countLost(preview), routes=Object.keys(preview.paths).sort();
    $("preview").innerHTML='<div class="preview-info"><strong>'+(lost?"将移除 "+lost+" 子":"无棋子消失")+'</strong>'+ (lost?'　'+keys.join(" · "):'')+
      '<div class="witness"><label for="witness">通锚路径</label><select id="witness">'+routes.map(k=>'<option '+(k===witness?'selected':'')+'>'+k+'</option>').join("")+'</select><span>'+preview.paths[witness].join(" → ")+'</span></div></div>';
    $("witness").onchange=e=>{witness=e.target.value;render();$("witness").focus();};
  } else $("preview").replaceChildren();
  $("play").disabled=end || (!pass&&!candidate);$("play").textContent=pass?"停手换方":"确认落子";
  $("pin").disabled=!candidate;$("undo").disabled=!moves.length;$("clear").disabled=!source;
  $("sw").textContent=actual.W;$("sb").textContent=actual.B;
  $("history").textContent=moves.length?moves.map((m,i)=>(i+1)+". "+(m?m.join(" → "):"停手")).join("　 /　 "):"尚未落子";
  $("comparison").hidden=!pinned;
  if (pinned) {
    const different=candidate&&candidate.join()!==pinned.join();
    $("branches").innerHTML=branch(pinned,"已钉住")+branch(different?candidate:null,"试算");
  }
  draw(preview);
}
$("study").innerHTML=Object.entries(C.studies).map(([k,s],i)=>'<option value="'+k+'">0'+(i+1)+'　'+s.name+'</option>').join("");
$("study").onchange=e=>opening(e.target.value);
$("board").onclick=e=>{const cell=e.target.closest("[data-key]");if(cell){choose(cell.dataset.key);$("board").querySelector('[data-key="'+focusKey+'"]').focus({preventScroll:true});}};
$("board").onkeydown=e=>{
  const cell=e.target.closest("[data-key]");if (!cell) return;
  if (e.key==="Enter" || e.key===" ") {e.preventDefault();choose(cell.dataset.key);}
  else {
    const arrows={ArrowRight:[1,0],ArrowLeft:[-1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
    if (!Object.hasOwn(arrows,e.key)) return;
    e.preventDefault();const [q,r]=C.xy(cell.dataset.key),[dq,dr]=arrows[e.key],next=C.cells.find(k=>{const [x,y]=C.xy(k);return x===q+dq&&y===r+dr;});
    if (next) {focusKey=next;draw(candidate?C.step(state,candidate):null);}
  }
  $("board").querySelector('[data-key="'+focusKey+'"]').focus({preventScroll:true});
};
$("destinations").onclick=e=>{if(e.target.dataset.goal){const k=e.target.dataset.goal;choose(k);$("destinations").querySelector('[data-goal="'+k+'"]').focus({preventScroll:true});}};
$("clear").onclick=()=>{source=null;candidate=null;note="";render();};
$("play").onclick=()=>{if (!$("play").disabled) apply(candidate);};
$("pin").onclick=()=>{pinned=candidate.slice();candidate=null;witness=null;note="已钉住。挑另一个落点，或重选起点。";render();};
$("unpin").onclick=()=>{pinned=null;note="";render();};
$("undo").onclick=()=>{moves.pop();state=C.readReplay({format:"cairn-drift/1",study,moves}).state;resetPreview();render();};
$("rules").onclick=()=>$("help").showModal();
document.querySelectorAll("[data-close]").forEach(b=>b.onclick=()=>b.closest("dialog").close());
function serialized(){return JSON.stringify({format:"cairn-drift/1",study,moves},null,2);}
$("file").onclick=()=>{$("json").value=serialized();$("filemsg").textContent="";$("replay").showModal();};
$("load").onclick=()=>{
  try {
    if ($("json").value.length>16000) throw Error("棋谱过长");
    const loaded=C.readReplay(JSON.parse($("json").value));
    study=loaded.study;state=loaded.state;moves=loaded.moves;resetPreview();render();$("replay").close();
  } catch(error) {$("filemsg").textContent="未载入："+error.message;}
};
$("download").onclick=()=>{
  const url=URL.createObjectURL(new Blob([serialized()],{type:"application/json"}));
  const a=document.createElement("a");a.href=url;a.download=study+"-cairn.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
opening("fork");

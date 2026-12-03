"use strict";
const el = id => document.getElementById(id);
const escapeText = value => String(value).replace(/[&<>"']/g, char => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[char]);
const key = "sink-bell.active.v1";
let book = [], level, state, tape, busy = false, frame = 0;
const bell = '<svg class="bell" viewBox="0 0 40 36" aria-hidden="true"><path d="M7 26c4-3 4-7 5-13 1-5 4-8 8-8s7 3 8 8c1 6 1 10 5 13l1 2H6zM16 31q4 6 8 0M19 2h2" fill="none" stroke="currentColor" stroke-width="2.7" stroke-linecap="round" stroke-linejoin="round"/></svg>';
function notify(text) { el("notice").textContent = text; }
async function post(url, obj) {
  const res = await fetch(url, {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(obj)});
  const out = await res.json();
  if (!res.ok) throw Error(out.error || "读取失败");
  return out;
}
async function guard(run) {
  if (busy) return;
  busy = true;
  notify("");
  try { await run(); }
  catch (err) { notify("操作未完成。"+err.message); }
  finally { busy = false; if (level) el("level").value = level.id; }
}
function apply(out) {
  tape = out.tape; state = out.state;
  level = book.find(row => row.id === tape.level);
  el("level").value = level.id;
  el("replayArea").hidden = true;
  try { localStorage.setItem(key, JSON.stringify(tape)); }
  catch { notify("浏览器存储不可用，可导出文件保留进度。"); }
  render();
}
async function update(id, moves) { apply(await post("/turns", {level:id, moves})); }
function move(letter) {
  guard(async () => { if (state.status === "playing") await update(level.id, [...tape.moves, letter]); });
}
function drawMap() {
  const pos = Object.fromEntries(level.sites.map((s,i) => [s, level.positions[i]]));
  pos.S = level.sink;
  const lines = level.edges.map(([a,b]) => '<line x1="'+pos[a][0]+'%" y1="'+pos[a][1]+'%" x2="'+pos[b][0]+'%" y2="'+pos[b][1]+'%" class="'+([a,b].includes("S")?"sinkLine":"")+'"/>').join("");
  const map = el("map");
  map.innerHTML = '<svg class="edges" aria-hidden="true">'+lines+'</svg>';
  for (const [i,s] of level.sites.entries()) {
    const btn = document.createElement("button");
    btn.dataset.site = s;
    btn.className = "site" + (tape.moves.at(-1) === s ? " last" : "");
    btn.style.left = pos[s][0]+"%"; btn.style.top = pos[s][1]+"%";
    btn.disabled = state.status !== "playing" || !state.bag[i];
    btn.innerHTML = s+'<small>'+state.board[i]+" / "+state.degree[i]+'</small>';
    btn.setAttribute("aria-label","向 "+s+" 投币，站内 "+state.board[i]+"，阈值 "+state.degree[i]);
    btn.addEventListener("click", () => move(s));
    map.append(btn);
  }
  const sink = document.createElement("div");
  sink.className = "outlet";
  sink.style.left = pos.S[0]+"%"; sink.style.top = pos.S[1]+"%";
  sink.innerHTML = bell+"<span>S · 汇铃</span>";
  map.append(sink);
}
function render() {
  const previousFocus = document.activeElement;
  const focusPanel = previousFocus.closest("#coins, #map");
  const keepVisible = previousFocus.matches(":focus-visible");
  const k = tape.moves.length, n = level.score.length, done = state.status !== "playing";
  const order = book.indexOf(level);
  el("chapter").textContent = "SCORE "+String(order+1).padStart(2,"0")+" / "+String(book.length).padStart(2,"0");
  el("title").textContent = level.title; el("subtitle").textContent = level.subtitle;
  el("capacity").textContent = "余币 "+state.bag.reduce((a,b)=>a+b,0)+" 枚";
  el("beat").textContent = "已演 "+k+" / "+n+" 拍";
  el("music").style.setProperty("--count",n);
  const labels = level.score.map((_,i)=>'<span class="headcell">'+String(i+1).padStart(2,"0")+'</span>').join("");
  const notes = level.score.map(x=>'<span class="note">'+x+'</span>').join("");
  const actual = level.score.map((x,i)=>{
    const value = state.turns[i]?.loss;
    const match = value === undefined ? "" : (value === x ? " hit" : " miss");
    return '<span class="note actual'+match+'">'+(value??"·")+'</span>';
  }).join("");
  el("music").innerHTML = '<span class="rlabel">拍</span>'+labels+'<span class="rlabel">目标</span>'+notes+'<span class="rlabel">实际</span>'+actual;
  const row = (label, cells) => "<tr><th>"+label+"</th>"+cells.map(x=>"<td>"+x+"</td>").join("")+"</tr>";
  const goals = level.goals || [level.goal];
  const goalRows = goals.map((g,i) => row(goals.length === 1 ? "目标" : "候选 "+(i+1),g));
  el("ledger").innerHTML = row("站",level.sites)+row("当前",state.board)+goalRows.join("");
  const burn = state.burning;
  const gatePath = ["S",...burn.layers.map(layer=>layer.join("、"))].join(" → ");
  const inventory = goals.length > 1
    ? (state.goal_match ? "库存符合候选 "+state.goal_match : "终局满足任一候选即可")
    : "终局须逐站吻合";
  const blocked = burn.blocked.length ? "，未烧 "+burn.blocked.join("、") : "";
  el("gate").textContent = inventory + (level.burn_gate
    ? "。烧灼门 · "+(burn.recurrent?"全站烧通　":"尚未烧通　")+gatePath+blocked : "");
  el("result").className = state.status === "won" ? "win" : "";
  el("result").textContent = done ? (state.status === "won"?"通关 · ":"失手 · ")+state.reason : "";
  el("summary").textContent = k ? "第 "+k+" 拍投 "+state.turns.at(-1).site+"，入汇 "+state.turns.at(-1).loss+" 枚。放电顺序："+(state.turns.at(-1).trace.join(" → ")||"无放电")+"。" : "点击站点或下方筹码投一枚。首拍目标为 "+level.score[0]+"。";
  el("history").innerHTML = state.turns.map((t,i)=>"<span>"+(i+1)+". "+t.site+" → "+t.loss+"</span>").join("");
  el("coins").replaceChildren();
  level.sites.forEach((site,i)=>{
    const btn = document.createElement("button");
    btn.dataset.site = site;
    btn.className = "coin"; btn.disabled = done || !state.bag[i];
    btn.innerHTML = "<b>"+site+"</b><span>×"+state.bag[i]+"</span>";
    btn.setAttribute("aria-label","投 "+site+"，余 "+state.bag[i]+" 枚");
    btn.onclick = ()=>move(site);
    el("coins").append(btn);
  });
  el("undo").disabled = !k; el("hint").disabled = done;
  el("next").hidden = state.status !== "won" || order === book.length-1;
  el("lesson").textContent = level.lesson;
  drawMap();
  if (focusPanel && previousFocus.dataset.site) {
    const controls = Array.from(focusPanel.querySelectorAll("button"));
    const start = controls.findIndex(btn => btn.dataset.site === previousFocus.dataset.site);
    const ordered = controls.slice(start).concat(controls.slice(0,start));
    const nextControl = ordered.find(btn => !btn.disabled);
    const terminal = state.status === "lost" ? el("undo") : (el("next").hidden ? el("restart") : el("next"));
    (nextControl || terminal).focus({preventScroll:!keepVisible});
  } else if (previousFocus === el("undo") && el("undo").disabled ||
             previousFocus === el("next") && el("next").hidden) {
    el("map").querySelector("button:not(:disabled)")?.focus({preventScroll:!keepVisible});
  }
}
function showFrame() {
  const item = state.turns[frame-1], counts = item ? item.board : level.initial;
  const values = level.sites.map((s,i)=>s+counts[i]).join(" · ");
  el("frame").textContent = (item ? "第 "+frame+" 拍：投 "+item.site+"，入汇 "+item.loss+"，放电 "+(item.trace.join(" → ")||"无") : "第 0 帧：初始局面")+"。站内 "+values;
  el("prevFrame").disabled = frame===0; el("nextFrame").disabled = frame===state.turns.length;
}
el("level").onchange = e => guard(()=>update(e.target.value, []));
el("restart").onclick = ()=>guard(()=>update(level.id, []));
el("undo").onclick = ()=>guard(()=>update(level.id,tape.moves.slice(0,-1)));
el("next").onclick = ()=>guard(()=>update(book[book.indexOf(level)+1].id, []));
el("hint").onclick = ()=>guard(async ()=>{
  const h = await post("/hint",tape);
  notify(h.next.length?"可尝试 "+h.next.join(" 或 ")+"。当前前缀有 "+h.count+" 种完整解。":"此前缀无法通关。撤回一拍，改变较早的投币。");
});
el("rulesOpen").onclick = ()=>el("rules").showModal();
el("closeRules").onclick = ()=>el("rules").close();
el("replay").onclick = ()=>{frame=0;el("replayArea").hidden=false;showFrame();};
el("nextFrame").onclick = ()=>{frame++;showFrame();};
el("prevFrame").onclick = ()=>{frame--;showFrame();};
el("save").onclick = ()=>{
  if (!tape) return;
  const href = URL.createObjectURL(new Blob([JSON.stringify(tape,null,2)+"\n"],{type:"application/json"}));
  const a = document.createElement("a"); a.href=href; a.download="sink-bell-"+level.id+".json"; a.click();
  setTimeout(()=>URL.revokeObjectURL(href),3000);
};
el("file").onchange = e=>guard(async ()=>{
  const f = e.target.files[0]; e.target.value="";
  if (!f) return;
  if (f.size > 8192) throw Error("存档超过 8 KiB");
  apply(await post("/load",JSON.parse(await f.text())));
  notify("已读入存档，按规则重算了 "+tape.moves.length+" 拍。");
});
guard(async ()=>{
  const res = await fetch("/book"); if (!res.ok) throw Error("无法载入曲目");
  book = await res.json();
  el("level").innerHTML = book.map((l,i)=>'<option value="'+escapeText(l.id)+'">'+(i+1)+" · "+escapeText(l.title)+'</option>').join("");
  let saved, warn;
  try { saved = localStorage.getItem(key); } catch { warn="浏览器存储不可用。"; }
  if (saved) {
    try { apply(await post("/load",JSON.parse(saved))); return; }
    catch {warn="旧存档无法匹配，已打开第一曲。";}
  }
  await update(book[0].id,[]);
  if (warn) notify(warn);
});

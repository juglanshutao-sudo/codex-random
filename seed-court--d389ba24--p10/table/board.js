"use strict";
const $ = id => document.getElementById(id);
const fresh = () => ({format:"seed-court/kalah-six-v1", seeds:4, moves:[]});
const key = "seed-court/board-v1";
let record = fresh(), view, busy = true;

async function query(match, analyse=false) {
  const result = await fetch("/position", {
    method:"POST", headers:{"Content-Type":"application/json"},
    body:JSON.stringify({...match, analyse})
  });
  if (!result.ok) throw Error(await result.text());
  return result.json();
}

function drawPit(index, north) {
  const n = view.board[index], pit = north ? index-6 : index+1;
  const button = document.createElement("button");
  button.className = "pit"; button.disabled = busy || north || !view.legal.includes(pit) || view.seat !== 0;
  button.dataset.pit = pit;
  button.setAttribute("aria-label", (north?"北":"南")+pit+"坑，"+n+"粒");
  const seeds = document.createElement("span"); seeds.className = "seeds";
  const visible = Math.min(n,18);
  for (let i=0;i<visible;i++) {
    const angle = i*2.39996+index, r = Math.sqrt((i+.4)/Math.max(visible,4))*39;
    const seed = document.createElement("i"); seed.className = "seed";
    seed.style.left = (40+r*Math.cos(angle))+"%"; seed.style.top=(42+r*Math.sin(angle))+"%";
    seed.style.transform = "rotate("+(i*57+index*13)+"deg)"; seeds.append(seed);
  }
  const badge = document.createElement("span"); badge.className="badge"; badge.textContent=n;
  const number = document.createElement("span");
  number.className = "pit-number";
  number.textContent = pit;
  button.append(seeds,badge,number);
  if (!north) button.onclick=()=>act(async()=>advance({...record,moves:[...record.moves,pit]}));
  return button;
}

function draw() {
  if (!view) return;
  $("north").replaceChildren(...[12,11,10,9,8,7].map(i=>drawPit(i,true)));
  $("south").replaceChildren(...[0,1,2,3,4,5].map(i=>drawPit(i,false)));
  for(const [id,label,n] of [["northStore","北仓",view.board[13]],["southStore","南仓",view.board[6]]]) {
    const text=document.createElement("small"), score=document.createElement("b");
    text.textContent=label; score.textContent=n; $(id).replaceChildren(text,score);
  }
  $("status").textContent=view.outcome || (view.seat ? "北方思考中" : "轮到南方");
  $("score").textContent="南 "+view.board[6]+"  ∶  "+view.board[13]+" 北";
  $("count").textContent=record.moves.length+" 手";
  $("log").replaceChildren(...view.log.slice(-40).reverse().map(s=>{
    const item=document.createElement("li"); item.textContent=s; return item;
  }));
  $("log").start=record.moves.length;
  $("hint").disabled=busy||view.ended||view.seat!==0;
  $("undo").disabled=busy||!view.sides.includes(0);
  for(const id of ["restart","download","upload"]) $(id).disabled=busy;
}

function accept(match,state) {
  record={format:match.format,seeds:match.seeds,moves:[...match.moves]};
  view=state;
  try {localStorage.setItem(key,JSON.stringify(record));} catch { /* Export remains available. */ }
  draw();
}

async function advance(match) {
  let state=await query(match,true);
  accept(match,state);
  while(!state.ended && state.seat===1) {
    await new Promise(resolve=>setTimeout(resolve,220));
    match={...match,moves:[...match.moves,state.choice]}; state=await query(match,true);
    accept(match,state);
  }
  $("message").textContent=state.log.at(-1) || "选择南方一坑开始播种。";
}

async function act(action) {
  if (busy) return;
  busy=true; draw();
  try {await action();} catch(error) {$("message").textContent=error.message;}
  finally {busy=false; draw();}
}

$("hint").onclick=()=>act(async()=>{
  const {choice}=await query(record,true);
  $("message").textContent="按未来四手估值，建议播南方第 "+choice+" 坑。";
});
$("undo").onclick=()=>act(()=>advance({...record,moves:record.moves.slice(0,view.sides.lastIndexOf(0))}));
$("restart").onclick=()=>act(()=>advance(fresh()));
$("download").onclick=()=>{
  const url=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)+"\n"],{type:"application/json"}));
  const a=document.createElement("a"); a.href=url; a.download="seed-court.json"; a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
};
$("upload").onchange=()=>{
  const file=$("upload").files[0]; if(!file) return;
  act(async()=>{
    if(file.size>131072) throw Error("棋谱超过 128 KiB");
    await advance(JSON.parse(await file.text()));
  }); $("upload").value="";
};
(async()=>{
  let saved;
  try {saved=JSON.parse(localStorage.getItem(key));} catch {}
  try {await advance(saved||fresh());}
  catch (e) {
    try {await advance(fresh()); $("message").textContent="旧存档不可读，已重开。";}
    catch { $("message").textContent=e.message; }
  }
  busy=false; draw();
})();

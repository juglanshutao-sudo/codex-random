"use strict";
const $ = id => document.getElementById(id);
const key = "orchard-commons.v1";
const palette = [
  ["#d4dfad","#546e43"],["#e8c59a","#986442"],["#c1d6d6","#547878"],
  ["#dfbfca","#935e76"],["#e6db9a","#8d803e"],["#cbc8df","#726c91"]
];
const letter = id => String.fromCharCode(65 + id);
const mark = n => ["一","二","三","四","五","六"][n];
const tint = (node,id) => {
  node.style.setProperty("--tint",palette[id][0]);
  node.style.setProperty("--edge",palette[id][1]);
};
const svgSign = name => '<svg class="sign" aria-hidden="true"><use href="#'+name+'"/></svg>';
let saved = {};
try { saved = JSON.parse(localStorage.getItem(key)) || {}; } catch { saved = {}; }
if (typeof saved !== "object" || !saved) saved = {};
let active = Number.isInteger(saved.active) && LEVELS[saved.active] ? saved.active : 0;
let maps = LEVELS.map((lvl,i) => Orchard.valid(lvl,saved.maps?.[i]) ? saved.maps[i] : Orchard.blank(lvl));
let undoStacks = LEVELS.map(() => []);
// Read old unified saves once; newer saves belong to individual maps.
const mapKey = i => key + ".map." + i;
try {
  const chapter = JSON.parse(sessionStorage.getItem(key + ".active"));
  if (Number.isInteger(chapter) && LEVELS[chapter]) active = chapter;
  LEVELS.forEach((level,i) => {
    const raw = localStorage.getItem(mapKey(i));
    if (raw !== null) {
      try {
        const data=JSON.parse(raw);
        maps[i]=Orchard.valid(level,data) ? data : Orchard.blank(level);
      } catch { maps[i]=Orchard.blank(level); }
    }
  });
} catch { /* The current tab can still play with memory-only state. */ }
let selected = 0;
let focusCell = LEVELS[active].wells[0];
let storeOK = true;
function persist() {
  try { localStorage.setItem(mapKey(active),JSON.stringify(maps[active])); }
  catch { storeOK = false; }
}
function saveMove(next) {
  undoStacks[active].push(maps[active]);
  if (undoStacks[active].length > 160) undoStacks[active].shift();
  maps[active] = next;
  persist();
}
function draw() {
  const level = LEVELS[active], map = maps[active], result = Orchard.examine(level,map);
  const chunks = [document.createDocumentFragment(),document.createDocumentFragment(),document.createDocumentFragment()];
  LEVELS.forEach((p,i) => {
    const btn = document.createElement("button");
    btn.textContent = p.name;
    btn.dataset.level = i;
    if (i === active) btn.setAttribute("aria-current","page");
    if (Orchard.examine(p,maps[i]).won) btn.classList.add("complete");
    btn.onclick = () => changeLevel(i,true);
    chunks[0].append(btn);
  });
  $("chapters").replaceChildren(chunks[0]);
  $("plate-code").textContent = "PLATE "+String(active+1).padStart(2,"0")+"   /   "+level.terrain;
  $("map-title").textContent = level.name;
  $("size").textContent = level.w+" × "+level.h+"   ·   "+level.wells.length+" 口井";
  $("board").style.setProperty("--cols",level.w);
  const asLabel = (c,id) => {
    const type = level.wells.includes(c) ? "水井" : level.flowers.includes(c) ? "授粉树" : "地块";
    return (Math.floor(c/level.w)+1)+" 行 "+(c%level.w+1)+" 列，"+type+"，"+(id<0?"未划区":letter(id)+" 区");
  };
  map.forEach((id,c) => {
    const btn = document.createElement("button");
    btn.className = "cell";
    btn.dataset.cell = c;
    btn.tabIndex = c === focusCell ? 0 : -1;
    btn.setAttribute("aria-label",asLabel(c,id));
    btn.title=asLabel(c,id);
    btn.style.setProperty("--angle",["35deg","-38deg","20deg","-25deg"][(c*7+active)%4]);
    const sign = level.wells.includes(c) ? "well" : level.flowers.includes(c) ? "flower" : "";
    btn.innerHTML = '<span class="fieldmarks"></span>'+(sign ? svgSign(sign):"")+
      '<span class="cell-num">'+String(c+1).padStart(2,"0")+'</span>';
    if (id >= 0) {
      btn.classList.add("owned");
      tint(btn,id);
      const zone = document.createElement("span");
      zone.className = "zone-id";
      zone.textContent = letter(id);
      btn.appendChild(zone);
      const x = c%level.w, y = Math.floor(c/level.w);
      const neighbour = [y>0?map[c-level.w]:-2,x<level.w-1?map[c+1]:-2,
        y<level.h-1?map[c+level.w]:-2,x>0?map[c-1]:-2];
      btn.style.borderWidth = neighbour.map(n => n===id?"1px":"2px").join(" ");
      btn.style.borderColor = neighbour.map(n=> n===id?"#9b9f83":palette[id][1]).join(" ");
    }
    btn.onclick = () => {
      focusCell = c;
      const well = level.wells.indexOf(c);
      if (well >= 0) selected = well;
      else {
        const next = map.slice();
        next[c] = id===selected ? -1 : selected;
        saveMove(next);
      }
      draw();
      cellFocus(c);
    };
    chunks[1].append(btn);
  });
  $("board").replaceChildren(chunks[1]);
  result.regions.forEach((r,i) => {
    const btn = document.createElement("button");
    btn.className = "region";
    btn.dataset.region = i;
    btn.setAttribute("aria-pressed",String(i===selected));
    const fault = r.area>level.quota || r.blooms>1 || !r.connected;
    const state = r.done ? "合格" : !r.connected ? "断开" : r.area>level.quota ? "超格" : r.blooms>1 ? "多树" : "";
    btn.innerHTML = '<span class="swatch">'+letter(i)+'</span><strong>'+mark(i)+'号井</strong>'+
      '<span class="numbers'+(fault?" fault":"")+'">'+state+' '+r.area+'/4 格 · '+r.blooms+' 树</span>';
    tint(btn,i);
    btn.onclick = () => {
      selected=i; draw();
      $("regions").querySelectorAll("button")[i].focus({preventScroll:true});
    };
    chunks[2].append(btn);
  });
  $("regions").replaceChildren(chunks[2]);
  $("progress").textContent="已划 "+result.filled+" / "+map.length+" 格";
  const warn = result.regions.flatMap((r,i)=> {
    const issues=[];
    if(!r.connected) issues.push("地块断开");
    if(r.area>level.quota) issues.push("多出 "+(r.area-level.quota)+" 格");
    if(r.blooms>1) issues.push("有 "+r.blooms+" 棵授粉树");
    return issues.length?[letter(i)+" 区"+issues.join("、")]:[];
  });
  const allDone = LEVELS.every((p,i)=>Orchard.examine(p,maps[i]).won);
  $("status").textContent = (allDone?"四张地籍图全部完成。可重新选择任一张。":result.won?"分畦完成！所有井区均已连通，且各有一棵授粉树。":
    warn.length?warn.join("；")+"。可继续修改。":"正在划 "+letter(selected)+" 区 · "+mark(selected)+"号井。")+
    (!storeOK?" 当前浏览器仅保留本次操作。":"");
  $("undo").disabled = !undoStacks[active].length;
  $("clear").disabled = result.filled === level.wells.length;
  const pending = LEVELS.map((p,i)=>!Orchard.examine(p,maps[i]).won);
  const nextIndex = [...Array(LEVELS.length)].map((_,j)=>(active+j+1)%LEVELS.length).find(i=>pending[i]);
  $("next").hidden=!result.won || nextIndex===undefined;
  $("next").onclick=()=>changeLevel(nextIndex,true);
}
function changeLevel(i,focusChapter) {
  if (!LEVELS[i]) return;
  active=i; selected=0; focusCell=LEVELS[i].wells[0];
  try {sessionStorage.setItem(key+".active",JSON.stringify(active));} catch {storeOK=false;}
  draw();
  if(focusChapter) $("chapters").querySelectorAll("button")[i].focus({preventScroll:true});
}
function cellFocus(c) {
  const board=$("board");
  for(const btn of board.children) btn.tabIndex=Number(btn.dataset.cell)===c?0:-1;
  board.children[c].focus({preventScroll:true});
}
function undo() {
  if(!undoStacks[active].length) return;
  maps[active]=undoStacks[active].pop();
  persist(); draw();
}
window.addEventListener("storage", event => {
  const i=LEVELS.findIndex((_,id) => mapKey(id)===event.key);
  if (i<0) return;
  let value;
  try {value=JSON.parse(event.newValue);} catch {return;}
  if (!Orchard.valid(LEVELS[i],value)) return;
  maps[i]=value; undoStacks[i]=[]; draw();
});
$("check").onclick=()=>{
  const level=LEVELS[active], map=maps[active];
  const possible=Orchard.complete(level,map);
  if (possible) {
    $("status").textContent=Orchard.examine(level,map).won ? "这张地籍图已完成。" : "现有划分可以完成，可继续划畦。";
  } else {
    // Find a single incompatible assignment. If the contradiction is joint,
    // disclose that explicitly instead of blaming an arbitrary square.
    const base=Orchard.blank(level);
    const cell=map.findIndex((id,cell)=>{
      if (id<0 || base[cell]>=0) return false;
      const just=base.slice(); just[cell]=id;
      return !Orchard.complete(level,just);
    });
    $("status").textContent=cell<0 ? "这些标记共同导致无解，试着撤销一笔。" :
      "第 "+(cell+1)+" 格划进 "+letter(map[cell])+" 区后，没有能覆盖全图的分法。";
  }
};
$("undo").onclick=undo;
$("clear").onclick=()=>{saveMove(Orchard.blank(LEVELS[active]));draw();};
document.addEventListener("keydown",event=>{
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase()==="z") {
    event.preventDefault(); const atBoard=event.target.closest("#board"); undo();
    if (atBoard) cellFocus(focusCell);
    return;
  }
  if(event.metaKey || event.altKey || event.ctrlKey) return;
  const idx = Number(event.key)-1;
  if(/^[1-6]$/.test(event.key) && idx < LEVELS[active].wells.length) {
    const onBoard=Boolean(event.target.closest("#board"));
    event.preventDefault();selected=idx;draw();
    if(onBoard) cellFocus(focusCell);else $("regions").children[idx].focus();
    return;
  }
  const btn=event.target.closest(".cell");
  if(!btn || !event.key.startsWith("Arrow")) return;
  const w=LEVELS[active].w, c=Number(btn.dataset.cell);
  const moves={ArrowLeft:c%w?c-1:c,ArrowRight:c%w<w-1?c+1:c,ArrowUp:c-w,ArrowDown:c+w};
  const next=moves[event.key];
  if(next===undefined) return;
  event.preventDefault();
  if(next>=0 && next<maps[active].length) {focusCell=next;cellFocus(next);}
});
draw();

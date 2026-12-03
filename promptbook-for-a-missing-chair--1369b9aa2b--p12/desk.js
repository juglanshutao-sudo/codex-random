"use strict";
const find = id => document.getElementById(id);
const {roles, scenes, objects, witness} = PLAY;
const shelf = "dijiao-late-broadcast-route-v1";
let choices = [];
let finished = false;
let edition = 3;
function trace(indices) {
  let key = "on";
  const route = [];
  for (const i of indices) {
    if (!Number.isInteger(i) || !scenes[key].choices[i]) throw Error("bad choice");
    route.push({key, line: scenes[key].choices[i]});
    key = scenes[key].choices[i][2];
  }
  return {key, route};
}
// The working copy belongs to this tab. Completed routes are independent records.
const draft = "dijiao-rehearsal-draft-v2";
const archivePrefix = "dijiao-broadcast-v2/";
function valid(saved) {
  if (!saved || !Array.isArray(saved.choices) || saved.choices.length > 4) return false;
  try {
    const end = trace(saved.choices).key;
    return typeof saved.finished === "boolean" && (!saved.finished || scenes[end].choices.length === 0);
  } catch { return false; }
}
function read(store, key) {
  try { return JSON.parse(store.getItem(key)); } catch { return null; }
}
function archiveItems() {
  const list = [];
  try {
    for (const key of Object.keys(localStorage)) {
      if (!key.startsWith(archivePrefix)) continue;
      const item = read(localStorage, key);
      if (valid(item) && item.finished && Number.isFinite(item.time)
          && key === archiveKey(item.choices, item.edition)) list.push(item);
    }
  } catch {}
  return list.sort((a,b) => b.time-a.time);
}
function archiveKey(bits, version) {
  return archivePrefix + (version === 3 ? "v3/" : "") + bits.join("");
}
function storeProgramme() {
  const item = {choices, finished:true, edition, time:Date.now()};
  localStorage.setItem(archiveKey(choices, edition), JSON.stringify(item));
}
function saveDraft() {
  sessionStorage.setItem(draft, JSON.stringify({choices, finished, edition}));
}
try {
  const old = read(localStorage, shelf);
  const current = read(sessionStorage, draft);
  const saved = valid(current) ? current : (archiveItems()[0] || old);
  if (valid(saved)) {
    choices = saved.choices;
    finished = saved.finished;
    edition = saved.edition === 3 ? 3 : (saved === old || saved.edition === 1 ? 1 : 2);
    if (finished && !localStorage.getItem(archiveKey(choices,edition))) storeProgramme();
  }
  saveDraft();
} catch {}
function update() {
  try { saveDraft(); } catch {}
  if (finished) {
    try { storeProgramme(); } catch {}
  }
  render(true);
}
function evidenceLine(key, bits, version) {
  return version === 3 && witness[key] && bits.length ? witness[key][bits[0]] : "";
}
function downloadProgramme(bits,version) {
  const {key, route} = trace(bits);
  const text = "缺席者的提词本　／　本场节目单\n\n" + [...route,{key,line:null}].map(({key:k,line},i)=> (i+1)+"　"+roles[scenes[k].role][0]+"　"+scenes[k].title+"\n"+(evidenceLine(k,bits,version) ? evidenceLine(k,bits,version)+"\n" : "")+(line?line[0]+line[1]+"。":"堤脚广播站，收播。")).join("\n\n");
  const url=URL.createObjectURL(new Blob([text],{type:"text/plain;charset=utf-8"}));
  const a=document.createElement("a");
  a.href=url;
  a.download="堤脚广播站-"+bits.join("")+"-节目单.txt";
  a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function renderArchive() {
  const items = archiveItems();
  const archive = find("archive");
  archive.hidden = !items.length;
  archive.querySelector("summary").textContent = "本机已收节目单（"+items.length+"）";
  const list = archive.querySelector(".saved-list");
  list.replaceChildren();
  for (const item of items) {
    const {key, route} = trace(item.choices);
    const div=document.createElement("div");
    div.className="saved";
    const label=document.createElement("span");
    label.textContent=(item.edition === 3 ? "" : "早期场次　")+route.map(entry=>entry.line[1]).join(" → ")+"　／　"+scenes[key].title;
    const download=button("下载",()=>downloadProgramme(item.choices,item.edition));
    download.setAttribute("aria-label","下载 "+label.textContent);
    div.append(label,download);
    list.append(div);
  }
}
window.addEventListener("storage",event=>{
  if (!event.key || event.key.startsWith(archivePrefix)) renderArchive();
});
function button(label, action, cls = "") {
  const el = document.createElement("button");
  el.className = cls;
  el.textContent = label;
  el.addEventListener("click", action);
  return el;
}
function render(move = false) {
  const {key, route} = trace(choices);
  const sc = scenes[key], [name, role] = roles[sc.role];
  const stage = route.length + 1;
  const cue = route.length ? route[route.length - 1].line[1] : "三人就位";
  find("position").textContent = finished ? "播出留底" : "节目段 " + stage + " / 5";
  find("meter").textContent = "0" + stage + " / 05";
  find("needle").style.left = (stage - 1) * 24.6 + "%";
  find("actions").replaceChildren(); find("history").replaceChildren();
  const scene = find("scene");
  const memory=evidenceLine(key, choices, edition);
  if (finished) {
    scene.innerHTML = '<p class="cue">堤脚广播站　／　末班播出留底</p><h2>本场节目单</h2><p class="closing">收播 · '+sc.title+'</p>'+(memory ? '<p class="memory"><b>物证回声 · '+objects[choices[0]]+'</b><br>'+memory+'</p>' : '')+'<ol class="program">'+
      [...route, {key, line:null}].map(({key:k,line}) => '<li>'+scenes[k].title+'<small>'+roles[scenes[k].role][0]+'　／　'+(line?'递出「'+line[1]+'」':'收播')+'</small></li>').join("")+'</ol>';
  } else {
    const paras=sc.paragraphs.map(p=>'<p>'+p+'</p>');
    if (memory) {
      const echo='<div class="memory"><small>物证句 · '+objects[choices[0]]+'</small><p>'+memory+'</p></div>';
      paras.splice(sc.choices.length ? paras.length : paras.length-1,0,echo);
    }
    scene.innerHTML = '<p class="cue">'+ role +' · '+name+'　／　接入「'+cue+'」</p><h2>'+sc.title+'</h2><p class="direction">默看　'+sc.direction+'</p><div class="lines">'+
      paras.join("")+'</div>';
    const head = document.createElement("p");
    head.className="actiontitle";
    head.textContent=sc.choices.length ? "任选一句念出，点它交麦" : "念完最后一句，结束本场";
    find("actions").append(head);
    sc.choices.forEach(([prefix,word],i)=>{
      const el=button("",()=>{choices.push(i);update();},"choice");
      el.append(prefix);
      const b=document.createElement("b"); b.textContent=word+"。";
      el.append(b); find("actions").append(el);
    });
    if (!sc.choices.length) find("actions").append(button("收播并看节目单",()=>{finished=true;update();},"choice"));
  }
  const tools = document.createElement("div"); tools.className="tools";
  if (finished) {
    tools.append(button("下载本场节目单",()=>downloadProgramme(choices,edition)),button("再演一场",()=>{choices=[];finished=false;edition=3;update();}));
  }
  if (choices.length) tools.append(button(finished?"回到收播台词":"退回上一次交麦",()=>{if(finished) finished=false;else choices.pop();update();}));
  find("history").append(tools);
  renderArchive();
  if (move) scene.focus();
}
render();

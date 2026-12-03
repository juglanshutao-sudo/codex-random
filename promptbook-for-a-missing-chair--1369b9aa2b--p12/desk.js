"use strict";
const find = id => document.getElementById(id);
const {roles, scenes} = PLAY;
const shelf = "dijiao-late-broadcast-route-v1";
let choices = [];
let finished = false;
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
try {
  const saved = JSON.parse(localStorage.getItem(shelf));
  if (saved && Array.isArray(saved.choices) && saved.choices.length <= 4) {
    const end = trace(saved.choices).key;
    choices = saved.choices;
    finished = saved.finished === true && scenes[end].choices.length === 0;
  }
} catch {}
function update() {
  try { localStorage.setItem(shelf, JSON.stringify({choices, finished})); } catch {}
  render(true);
}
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
  if (finished) {
    scene.innerHTML = '<p class="cue">堤脚广播站　／　末班播出留底</p><h2>本场节目单</h2><p class="closing">收播 · '+sc.title+'</p><ol class="program">'+
      [...route, {key, line:null}].map(({key:k,line}) => '<li>'+scenes[k].title+'<small>'+roles[scenes[k].role][0]+'　／　'+(line?'递出「'+line[1]+'」':'收播')+'</small></li>').join("")+'</ol>';
  } else {
    scene.innerHTML = '<p class="cue">'+ role +' · '+name+'　／　接入「'+cue+'」</p><h2>'+sc.title+'</h2><p class="direction">默看　'+sc.direction+'</p><div class="lines">'+
      sc.paragraphs.map(p=>'<p>'+p+'</p>').join("")+'</div>';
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
    tools.append(button("下载本场节目单",()=>{
      const text = "缺席者的提词本　／　本场节目单\n\n" + [...route,{key,line:null}].map(({key:k,line},i)=> (i+1)+"　"+roles[scenes[k].role][0]+"　"+scenes[k].title+"\n"+(line?line[0]+line[1]+"。":"堤脚广播站，收播。")).join("\n\n");
      const url=URL.createObjectURL(new Blob([text],{type:"text/plain;charset=utf-8"}));
      const a=document.createElement("a"); a.href=url; a.download="堤脚广播站-本场节目单.txt"; a.click(); setTimeout(()=>URL.revokeObjectURL(url),1000);
    }),button("再演一场",()=>{choices=[];finished=false;update();}));
  }
  if (choices.length) tools.append(button(finished?"回到收播台词":"退回上一次交麦",()=>{if(finished) finished=false;else choices.pop();update();}));
  find("history").append(tools);
  if (move) scene.focus();
}
render();

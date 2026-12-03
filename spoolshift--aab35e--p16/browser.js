"use strict";
const E = createSpoolShift(), C = createConsole(E);
const get = id => document.getElementById(id);
let desk, sourceRevision=0;
function button(parent,label,fn) {
  const b=document.createElement("button");
  b.type="button"; b.textContent=label; b.addEventListener("click",fn);parent.appendChild(b);return b;
}
function render() {
  const v=E.view(desk.state.s);
  for(const b of get("tools").querySelectorAll("[data-auto]")) b.hidden=v.done || Boolean(desk.state.lastFork);
  const compare=get("tools").querySelector("[data-compare]");
  if(compare) compare.hidden=!v.done || !desk.state.original;
  get("clock").textContent="t="+v.t;
  get("board").textContent=desk.dispatch("status").split("\n").filter(line=>
    !/^\s+\d+\./.test(line) && !line.startsWith("t=")).join("\n");
  get("options").replaceChildren();
  for(const cmd of desk.options()) button(get("options"),cmd,()=>execute(cmd));
}
function showComparison() {
  const {s,original}=desk.state, c=E.compare(original,s);
  const cut=c.before.t;
  get("cut").textContent="分歧 #"+c.index+" · t="+cut+" · "+c.before.command+" → "+c.after.command;
  const metric=(name,line)=>{const m=E.stats(line);return name+" "+m.clock+" 拍，挂/卸 "+m.mounts+"/"+m.unloads+"，逾期 "+m.missed;};
  get("totals").textContent=metric("原班",original)+"　/　"+metric("改班",s);
  const readers=get("readers");readers.replaceChildren();
  function add(parent,tag,text) {
    const el=document.createElement(tag);if(text!==undefined)el.textContent=text;
    parent.appendChild(el);return el;
  }
  const signed=n=>n>0?"+"+n:String(n);
  const ordered=c.jobs.slice().sort((a,b)=>Math.abs(b.endDelta)-Math.abs(a.endDelta));
  for(const job of ordered) {
    const card=add(readers,"article");card.className="reader";card.dataset.request=job.id;
    const title=add(card,"h3",job.id);
    const table=add(card,"table");table.setAttribute("aria-label",title.textContent+" 原班与改班");
    const header=add(add(table,"thead"),"tr");
    for(const label of ["指标","原班","改班"]) add(header,"th",label).scope="col";
    const tbody=add(table,"tbody");
    for(const [label,key] of [["首读","first"],["完成","end"],["逾期刻","miss"],["等待","wait"]]) {
      const row=add(tbody,"tr");add(row,"th",label).scope="row";
      for(const side of [job.before,job.after]) add(row,"td",side[key]??"准时");
    }
    add(card,"p","等待差 "+signed(job.waitDelta)+" 拍 · 完成差 "+signed(job.endDelta)+" 拍").className="delta";
  }
  get("comparison").hidden=false;get("comparison-title").focus();
  return "原班 "+C.chart(original,cut)+"\n改班 "+C.chart(s,cut);
}
function execute(cmd) {
  try {
    const out=desk.dispatch(cmd);
    get("comparison").hidden=true;
    get("result").textContent=cmd.trim()==="compare"?showComparison():out;
    get("message").textContent="> "+cmd;
    render();
  } catch(err) {get("message").textContent="! "+err.message;}
}
for(const [id,scene] of Object.entries(SPOOL_CASES)) {
  const o=document.createElement("option");o.value=id;o.textContent=scene.name;get("scene").appendChild(o);
}
function openShift() {
  sourceRevision++;
  desk=C.session(SPOOL_CASES[get("scene").value]);
  get("comparison").hidden=true;
  get("message").textContent="已接班";
  get("result").textContent="从值班台选择挂卷、读取或等待。输入 help 可查看命令。";
  render();
}
for(const [label,cmd] of [["FIFO 至首逾期","auto fifo"],["聚单至首逾期","auto batch"],
    ["调度点","points"],["交班成绩","score"],["设备时间图","chart"],["两线对照","compare"],["命令帮助","help"]]) {
  const b=button(get("tools"),label,()=>execute(cmd));
  if(cmd.startsWith("auto ")) b.dataset.auto="";
  if(cmd==="compare") b.dataset.compare="";
}
get("scene").addEventListener("change",openShift);
get("runner").addEventListener("submit",event=>{
  event.preventDefault();const cmd=get("cmd").value.trim();if(cmd)execute(cmd);get("cmd").value="";
});
openShift();

get("source").addEventListener("change",async event=>{
  const file=event.target.files[0];
  if(!file) return;
  const revision=++sourceRevision;
  try {
    const text=await file.text();
    if(revision!==sourceRevision) return;
    let next;
    if(file.name.toLowerCase().endsWith(".csv")) {
      const config=JSON.parse(get("settings").value);
      next=C.session(E.parseCSV(text,config.tapes,config.params,config.name||file.name));
    } else {
      const data=JSON.parse(text);
      next=data && Object.hasOwn(data,"version") ? C.session(null,data) : C.session(data);
    }
    desk=next;get("scene").selectedIndex=-1;get("comparison").hidden=true;
    get("result").textContent="";get("message").textContent="已打开 "+file.name;render();
  } catch(err) {if(revision===sourceRevision) get("message").textContent="! "+err.message;}
  if(revision===sourceRevision) event.target.value="";
});
get("save").addEventListener("click",()=>{
  const text=JSON.stringify(desk.save(),null,2)+"\n";
  const url=URL.createObjectURL(new Blob([text],{type:"application/json"}));
  const a=document.createElement("a");a.href=url;a.download="spoolshift-record.json";
  document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
});

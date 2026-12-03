"use strict";
const E = createSpoolShift(), C = createConsole(E);
const get = id => document.getElementById(id);
let desk;
function button(parent,label,fn) {
  const b=document.createElement("button");
  b.type="button"; b.textContent=label; b.addEventListener("click",fn);parent.appendChild(b);
}
function render() {
  const v=E.view(desk.state.s);
  get("clock").textContent="t="+v.t;
  get("board").textContent=C.board(desk.state.s).split("\n").filter(line=>
    !/^\s+\d+\./.test(line) && !line.startsWith("t=")).join("\n");
  get("options").replaceChildren();
  for(const cmd of E.choices(v)) button(get("options"),cmd,()=>execute(cmd));
}
function execute(cmd) {
  try {
    const out=desk.dispatch(cmd);
    get("result").textContent=out;
    get("message").textContent="> "+cmd;
    render();
  } catch(err) {get("message").textContent="! "+err.message;}
}
for(const [id,scene] of Object.entries(SPOOL_CASES)) {
  const o=document.createElement("option");o.value=id;o.textContent=scene.name;get("scene").appendChild(o);
}
function openShift() {
  desk=C.session(SPOOL_CASES[get("scene").value]);
  get("message").textContent="已接班";
  get("result").textContent="从值班台选择挂卷、读取或等待。输入 help 可查看命令。";
  render();
}
for(const [label,cmd] of [["FIFO 至首逾期","auto fifo"],["聚单至首逾期","auto batch"],
    ["调度点","points"],["交班成绩","score"],["设备时间图","chart"],["两线对照","compare"],["命令帮助","help"]]) {
  button(get("tools"),label,()=>execute(cmd));
}
get("scene").addEventListener("change",openShift);
get("runner").addEventListener("submit",event=>{
  event.preventDefault();const cmd=get("cmd").value.trim();if(cmd)execute(cmd);get("cmd").value="";
});
openShift();

get("source").addEventListener("change",async event=>{
  const file=event.target.files[0];
  if(!file) return;
  try {
    const text=await file.text();
    let next;
    if(file.name.toLowerCase().endsWith(".csv")) {
      const config=JSON.parse(get("settings").value);
      next=C.session(E.parseCSV(text,config.tapes,config.params,config.name||file.name));
    } else {
      const data=JSON.parse(text);
      next=data.version===1 ? C.session(null,data) : C.session(data);
    }
    desk=next;get("scene").selectedIndex=-1;
    get("result").textContent="";get("message").textContent="已打开 "+file.name;render();
  } catch(err) {get("message").textContent="! "+err.message;}
  event.target.value="";
});
get("save").addEventListener("click",()=>{
  const text=JSON.stringify(E.save(desk.state.s),null,2)+"\n";
  const url=URL.createObjectURL(new Blob([text],{type:"application/json"}));
  const a=document.createElement("a");a.href=url;a.download="spoolshift-record.json";
  document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
});

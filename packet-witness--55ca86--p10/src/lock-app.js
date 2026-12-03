"use strict";
const el=id=>document.getElementById(id);
const store="packet-witness-lock-v1";
let memory={stage:1,signed:false};
try{
  const saved=JSON.parse(localStorage.getItem(store));
  if([1,2].includes(saved?.stage)&&typeof saved.signed==="boolean")memory=saved;
}catch{}
function save(){try{localStorage.setItem(store,JSON.stringify(memory));}catch{}}
function title(h,d){return (h==="LR"?"先左后右":"先右后左")+" · "+(d==="E"?"朝东":"朝西");}
function trial(){
  const r=PaperLock.route(el("history").value,el("direction").value);
  el("lockDiagram").innerHTML=LockDraw.topPlate(r);
  const row=PaperLock.candidates(undefined,memory.stage).find(item=>item.key===r.key);
  const verdict=memory.signed?(row.conflict?" 本次试折与物证 "+row.conflict+" 冲突。":" 本次试折符合已开物证。"):"";
  el("trial").textContent="窗心 x="+r.windowX+"，最上层 "+r.top+"。展开对应原纸 ("+r.original.join(", ")+") mm，开窗可读 "+r.window+"。"+verdict;
}
function show(){
  const s=memory.stage,rows=PaperLock.candidates(undefined,s),passed=memory.signed;
  el("level").textContent="物证 "+s+" / 2　·　"+(s===1?"开窗拓记":"追加透光描图");
  el("lockTitle").textContent=s===1?"孔窗里有一枚圆印":"箭尖压在哪侧？";
  el("evidence").textContent="K　档案员从带窗看见圆形 ○。"+(s===2?"　T　保持北边朝上透光描边，背面箭尖位于西缝以西。":"保持北边朝上，交换折翼次序与锁带方向，再比较窗口。");
  el("options").innerHTML='<legend>勾选所有相容的折翼与穿带组合</legend>'+rows.map(r=>'<label class="option"><input type="checkbox" value="'+r.key+'">'+title(r.history,r.direction)+'</label>').join("");
  el("lockForm").hidden=passed;el("open").hidden=!(s===1&&passed);
  el("result").textContent=passed?(s===1?"初判已签署。圆印留下两种组合。":"结案。先右后左，再从东向西穿带；孔窗中露出左翼背面的圆印，箭尖停在西缝外。"):"";
  trial();
}
el("lockForm").oninput=()=>el("result").textContent="";
el("lockForm").onsubmit=e=>{
  e.preventDefault();
  const checked=new Set([...el("options").querySelectorAll(":checked")].map(b=>b.value));
  const rows=PaperLock.candidates(undefined,memory.stage);
  const bad=rows.find(r=>r.conflict&&checked.has(r.key));
  if(bad){el("result").textContent=title(bad.history,bad.direction)+"与物证 "+bad.conflict+" 冲突："+(bad.conflict==="K"?"会露出三角印 △。":"箭尖会落到东缝外。");return;}
  if(rows.some(r=>!r.conflict&&!checked.has(r.key))){el("result").textContent="至少一个相容组合还未登记。交换折翼与穿带方向再试。";return;}
  memory.signed=true;save();show();
};
el("open").onclick=()=>{memory={stage:2,signed:false};save();show();};
el("restart").onclick=()=>{memory={stage:1,signed:false};el("history").value="LR";el("direction").value="E";save();show();};
if(memory.signed&&memory.stage===2){el("history").value="RL";el("direction").value="W";}
el("history").onchange=trial;el("direction").onchange=trial;show();

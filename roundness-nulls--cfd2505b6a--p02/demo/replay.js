"use strict";
const tabs = [...document.querySelectorAll('[role="tab"]')];
function activate(tab){
  for(const t of tabs){
    const selected = tab===t;
    t.setAttribute("aria-selected",selected);
    t.tabIndex=selected?0:-1;
    document.getElementById(t.getAttribute("aria-controls")).hidden=!selected;
  }
  el("experiment-figure").href=tab.id==="lab-tab"?"../evidence/experiment.png":"../evidence/robust-comparison.png";
  if(tab.id==="lab-tab") update();
}
for(const [i,t] of tabs.entries()){
  t.addEventListener("click",()=>activate(t));
  t.addEventListener("keydown",event=>{
    if(!["ArrowLeft","ArrowRight","Home","End"].includes(event.key))return;
    event.preventDefault();
    const target=event.key==="Home"?tabs[0]:event.key==="End"?tabs[tabs.length-1]:tabs[1-i];
    activate(target);target.focus();
  });
}
function options(id,values,display,selected){
  for(const value of values){
    const choice=document.createElement("option");
    choice.value=value;choice.textContent=display(value);choice.selected=value===selected;
    el(id).appendChild(choice);
  }
}
options("bound",robustReplay.bounds,v=>v?"±"+v+"°":"0° · 无误装",2);
options("sigma",robustReplay.sigmas,v=>v.toFixed(2)+" µm",.06);
options("replay-seed",Array.from({length:robustReplay.last-robustReplay.first+1},(_,i)=>robustReplay.first+i),String,robustReplay.first);
function row(label,nominal,robust){
  const tr=document.createElement("tr");
  const th=document.createElement("th");th.scope="row";th.textContent=label;tr.appendChild(th);
  for(const value of [nominal,robust]){
    const cell=document.createElement("td");cell.textContent=value;tr.appendChild(cell);
  }
  el("pair-body").appendChild(tr);
}
function signed(x){return (x>=0?"+":"")+x.toFixed(3)+"°";}
function replay(){
  const bound=+el("bound").value,sigma=+el("sigma").value,seed=+el("replay-seed").value;
  const mode=el("inversion").value;
  const st=robustReplay.states.find(s=>s.seed===seed && s.bound===bound && s.sigma===sigma);
  const agg=robustReplay.summary.find(s=>s.bound_deg===bound && s.sigma_um===sigma && s.inversion===mode);
  const result=st.inversion[mode];
  const names=["nominal","robust"];
  el("installation").textContent="本次偏差  B "+signed(st.delta[0])+"   C "+signed(st.delta[1]);
  el("pair-body").replaceChildren();
  for(const key of names){
    const layout=robustReplay.layouts[key];
    el(key+"-layout").textContent="0° / "+layout.B+"° / "+layout.C+"°";
  }
  row("设计扰动集最弱增益",...names.map(key=>robustReplay.layouts[key].robust_min.toFixed(3)));
  row("本次实角最弱增益",...names.map(key=>st.geometry[key].gain.toFixed(3)+" · "+st.geometry[key].k.join("、")+" 阶"));
  row("已报告 / 目标阶次",...names.map(key=>result[key].reported+" / 11"));
  row("共同 "+result.common+" 阶 RMS",...names.map(key=>result[key].rmse.toFixed(4)+" µm"));
  const difference=result.nominal.rmse-result.robust.rmse;
  const subject=Math.abs(difference)<=1e-12?"两者本次误差持平":"稳健布局本次误差"+(difference>0?"降低 ":"增加 ")+Math.abs(difference).toFixed(4)+" µm";
  el("comparison").textContent=subject+"。";
  el("aggregate").replaceChildren();
  for(const [label,prefix] of [["实角最弱增益较高","gain"],["共同频带误差较低","rmse"]]){
    const line=document.createElement("div"),title=document.createElement("span"),score=document.createElement("strong");
    title.textContent=label;
    score.textContent=agg[prefix+"_win"]+" 胜 · "+agg[prefix+"_tie"]+" 平 · "+agg[prefix+"_loss"]+" 负";
    line.append(title,score);el("aggregate").appendChild(line);
  }
}
for(const id of ["bound","sigma","inversion","replay-seed"])el(id).addEventListener("change",replay);
replay();

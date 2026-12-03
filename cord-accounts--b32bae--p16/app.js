"use strict";
const {ids, positions, encode, solve, sample, digits, validate} = Khipu;
const $ = selector => document.querySelector(selector);
const esc = s => String(s).replace(/[&<>"']/g,ch=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[ch]));
const names={P1:"悬绳一",P2:"悬绳二",P1s1:"P1 的支绳",T1:"顶部绳"};
const kinds={pending:"待录结型",empty:"完整空位",eight:"八字结",single:"单结组",long:"长结",other:"其他结型",lost:"断失",covered:"遮挡"};
let record=sample(), result=solve(record), mode="observe", active={id:"P1",i:2};
let dirty=false, sampleKey="partial", reverseInput=[101,29,12,130], reverseValues=[101,29,12,130];
let newTotal="T1", newParts=["P1","P2"], pending=null;
function opts(pairs,value){return pairs.map(([k,v])=>'<option value="'+esc(k)+'"'+(String(k)===String(value)?" selected":"")+'>'+esc(v)+'</option>').join("");}
function describe(k){return kinds[k.kind]+(k.kind==="single"?" × "+k.count:k.kind==="long"?" · "+k.count+" 圈":k.kind==="other"?"（"+k.raw+"）":"");}
function equation(r){return r.parts.join(" + ")+" = "+r.total;}
function compact(values){
  if(!values?.length)return "—";
  const ranges=[]; let start=values[0],end=start;
  for(const v of values.slice(1)){
    if(v===end+1){end=v;continue;}
    ranges.push(start===end?String(start):start+"–"+end);start=end=v;
  }
  ranges.push(start===end?String(start):start+"–"+end);
  return ranges.join("、");
}
function listValues(values){
  if(!values?.length)return "未解释";
  const s=compact(values);
  return s.length<=46?s:'<details><summary>'+values.length+' 个候选</summary><span class="clip-text">'+s+'</span></details>';
}
function notice(message=""){const p=$("#notice");p.textContent=message;p.hidden=!message;}
function setMode(m){
  mode=m;notice();
  document.querySelectorAll("[data-mode]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.mode===m)));
  render();
}
function update(){result=solve(record);dirty=true;notice();render();}
function focusBack(selector){const el=$(selector);if(el)el.focus({preventScroll:true});}
function sampleId(){return {partial:"A",whole:"B",conflict:"C",layered:"D",raw:"E"}[sampleKey]||"↗";}
function plate(rec,title,selected,caption){
  return '<article class="plate"><div class="plate-head"><h2>'+title+'</h2><small>'+caption+'</small></div><div class="sheet">'+Diagram.draw(rec,selected,title)+'</div><div class="legend"><span><b>│</b>完整空位</span><span><b>⌁</b>断失</span><span><b>⫻</b>遮挡</span><span><b>?</b>待解释</span></div></article>';
}
function field(sel,label,options,value){return '<div class="field"><label for="'+sel+'">'+label+'</label><select id="'+sel+'">'+opts(options,value)+'</select></div>';}
function brief(){
  if(result.status==="uninterpreted")return ["有观察尚未解释","保留原始标记后，可以继续查阅其他绳条的读数。"];
  if(!result.count)return ["观察与汇总矛盾","查看发生冲突的关系以及各绳的原始读数。"];
  return [result.count.toLocaleString("zh-CN")+" 组相容读法",record.relations.length?
    record.relations.map(equation).join("；"):"当前未声明汇总关系，各绳独立读数。"];
}
function observe(){
  const {id,i}=active,k=record.cords[id][i],d=digits(k,i);
  const visible=!Khipu.unknown(k), vis=visible?"whole":k.kind;
  let editor=field("visibility","位区可见性",[["whole","完整可见"],["lost","断失"],["covered","遮挡"]],vis);
  if(visible){
    const choices=["empty",...(i===2?["eight","long"]:["single"]),"other"];
    if(!choices.includes(k.kind))choices.push(k.kind);
    editor+='<div class="row">'+field("knot","观察到的结型",choices.map(t=>[t,kinds[t]]),k.kind);
    if(["single","long"].includes(k.kind)){
      const min=k.kind==="long"?2:1;
      editor+=field("count",k.kind==="single"?"单结个数":"长结圈数",Array.from({length:10-min},(_,j)=>[j+min,j+min]),k.count);
    }
    editor+='</div>';
    if(k.kind==="other")editor+='<div class="field"><label for="raw">原始标记</label><input type="text" maxlength="120" id="raw" value="'+esc(k.raw)+'"></div>';
  }
  const desc=k.kind==="pending"?"请选择观察到的结型。确认这一位完整而无结后，可选“完整空位”。":!d.length?"此标记超出三位整数规则，保留原始观察。":d.length===10?"该位可取 0–9。汇总推得的数值会单列在核对页。":k.kind==="empty"?"已确认这段绳完整且无结，此位读作 0。":"此处"+describe(k)+"，对应数字 "+d[0]+"。";
  const label=result.domains[id].length?listValues(result.domains[id]):"未解释",summary=brief();
  return '<div class="split">'+plate(record,"绳组观测图",active,"教学重建 "+sampleId()+" · 位区已知")+
    '<section class="panel"><div class="panel-head"><h2>位区记录</h2><span class="micro">'+id+' / '+positions[i]+'</span></div>'+
    field("cord","当前绳条",ids.map(n=>[n,n+" · "+names[n]]),id)+
    '<div class="field"><span class="label">位置</span><div class="positions">'+positions.map((p,j)=>'<button data-place="'+j+'" aria-pressed="'+(i===j)+'">'+p+'</button>').join("")+'</div></div>'+
    editor+'<p class="hint">'+esc(desc)+'</p><div class="readout"><small>'+id+' · 仅凭观察的整绳候选</small><div class="digits">'+label+'</div></div></section></div>'+
    '<section class="result"><div class="result-head"><div><h2>账目核对 <strong class="em">'+summary[0]+'</strong></h2><p class="small rule">'+esc(summary[1])+'</p></div><button class="link" data-go="ledger">查看账目 →</button></div></section>';
}
function ledger(){
  const summary=brief();
  const rawTable='<table class="matrix"><thead><tr><th>绳号</th><th>仅凭观察</th><th>加入汇总后</th></tr></thead><tbody>'+ids.map(id=>'<tr><td>'+id+'</td><td>'+listValues(result.domains[id])+'</td><td>'+(result.filtered?listValues(result.filtered[id]):result.count===0?"∅":"待解释")+'</td></tr>').join("")+'</tbody></table>';
  let proof="";
  if(result.status==="uninterpreted"){
    proof='<h3>待解释的观察</h3>'+result.unresolved.map(({id,i})=>'<div class="line">'+id+' · '+positions[i]+' · '+esc(describe(record.cords[id][i]))+'</div>').join("");
  }else if(result.status==="conflict"){
    proof='<h3>冲突记录</h3><p class="hint">下列关系合在一起无解，单独移除其中任一条后，这组冲突便可解除。</p>'+result.conflict.map(r=>{
      const exact=[...r.parts,r.total].every(id=>result.domains[id].length===1);
      const expr=exact?r.parts.map(id=>result.domains[id][0]).join(" + ")+" = "+r.parts.reduce((s,id)=>s+result.domains[id][0],0)+"，"+r.total+" 观察为 "+result.domains[r.total][0]:"各绳原始候选见上表。";
      return '<div class="wit">'+equation(r)+'<br>'+expr+'</div>';
    }).join("");
  }else{
    proof='<h3>完整读法见证</h3><p class="hint">每行给出同时满足观察和全部声明的一组读数。</p>'+result.witnesses.map((w,j)=>'<div class="wit"><b>读法 '+(j+1)+'</b>　'+ids.map(id=>id+' = '+w[id]).join('　')+'</div>').join("");
  }
  let relations=record.relations.map((r,j)=>'<div class="rule-row line"><span class="rule">'+equation(r)+'</span><button data-remove="'+j+'" aria-label="移除 '+equation(r)+'">移除</button></div>').join("");
  if(!relations)relations='<p class="hint">尚无声明。每条绳按自身观察独立计数。</p>';
  return '<div class="split"><section class="panel"><div class="panel-head"><h2>核对结果</h2><span class="micro">LEDGER</span></div><div aria-live="polite" class="output-box '+(result.count===0?"conflict":"")+'"><div class="status-title">'+summary[0]+'</div><p>'+record.relations.length+' 条明确声明 · 四条绳联合验算</p></div>'+rawTable+'<div class="spaced">'+proof+'</div></section>'+
    '<section class="panel"><div class="panel-head"><h2>汇总关系</h2><span class="badge">已声明 '+record.relations.length+' 条</span></div>'+relations+'<div class="spaced"><h3>添加一条声明</h3><p class="hint">选出总绳，再勾选参与这一笔合计的分绳。</p>'+
    field("total","总绳",ids.map(id=>[id,id+" · "+names[id]]),newTotal)+'<div class="field"><span class="label">分绳</span><div class="checks">'+ids.filter(id=>id!==newTotal).map(id=>'<label><input type="checkbox" data-part="'+id+'" '+(newParts.includes(id)?"checked":"")+'>'+id+'</label>').join("")+'</div></div><button id="declare" class="primary">添加关系</button></div></section></div>';
}
function reverse(){
  const rebuilt={cords:Object.fromEntries(ids.map((id,i)=>[id,encode(reverseValues[i])]))};
  let match=true,uninterpreted=false;
  const rows=ids.map((id,j)=>{
    const labels=record.cords[id].map((k,i)=>{
      const ds=digits(k,i),v=digits(rebuilt.cords[id][i],i)[0];let verdict;
      if(!ds.length){uninterpreted=true;verdict="未解释";}
      else if(!ds.includes(v)){match=false;verdict="不符";}
      else verdict=ds.length>1?"可能":"相符";
      return verdict;
    });
    return '<tr><td>'+id+'</td><td>'+reverseValues[j]+'</td>'+labels.map(s=>'<td>'+s+'</td>').join("")+'</tr>';
  }).join("");
  const eqs=record.relations.map(r=>{
    const nums=r.parts.map(id=>reverseValues[ids.indexOf(id)]),target=reverseValues[ids.indexOf(r.total)],ok=nums.reduce((a,b)=>a+b,0)===target;
    if(!ok)match=false;
    return '<p class="rule">'+equation(r)+'　'+nums.join(" + ")+(ok?" = ":" ≠ ")+target+'</p>';
  }).join("");
  return '<section class="panel"><div class="panel-head"><h2>从读数还原结图</h2><span class="micro">ENCODER</span></div><form id="encoder"><div class="reverse-inputs">'+ids.map((id,i)=>'<label class="field" for="n-'+id+'">'+id+' · '+names[id]+'<input id="n-'+id+'" name="'+id+'" type="number" required min="0" max="999" step="1" value="'+esc(reverseInput[i])+'"></label>').join("")+'</div><button class="primary">生成对照</button></form></section>'+
    '<div class="compare-grid">'+plate(record,"当前观察",null,"OBS")+plate(rebuilt,"反向编码",null,"ENC")+'</div>'+
    '<section class="compare-card spaced"><div class="panel-head"><h2>逐位对照</h2><span class="badge">'+(!match?"存在冲突":uninterpreted?"部分观察未解释":"观察与声明相容")+'</span></div><table class="matrix"><thead><tr><th>绳号</th><th>输入值</th><th>百位</th><th>十位</th><th>个位</th></tr></thead><tbody>'+rows+'</tbody></table><div class="spaced">'+(eqs||'<p>本录入单未声明汇总关系。</p>')+'</div><p class="hint">“可能”表示原位区断失或遮挡，输入数值只是其中一种补读。</p></section>';
}
function render(){$("#work").innerHTML=mode==="observe"?observe():mode==="ledger"?ledger():reverse();}
function selectZone(id,i){active={id,i};render();}
document.querySelector(".modes").addEventListener("click",e=>{const b=e.target.closest("[data-mode]");if(b)setMode(b.dataset.mode);});
$("#work").addEventListener("click",e=>{
  const b=e.target.closest("button,[data-zone]");if(!b)return;
  if(b.dataset.zone){const [id,i]=b.dataset.zone.split(",");selectZone(id,Number(i));focusBack('[data-zone="'+b.dataset.zone+'"]');}
  else if(b.dataset.place!==undefined){selectZone(active.id,Number(b.dataset.place));focusBack('[data-place="'+b.dataset.place+'"]');}
  else if(b.dataset.go)setMode(b.dataset.go);
  else if(b.dataset.remove!==undefined){record.relations.splice(Number(b.dataset.remove),1);update();}
  else if(b.id==="declare"){
    const rel={total:newTotal,parts:[...newParts]};
    try{validate({...record,relations:[...record.relations,rel]});record.relations.push(rel);update();}
    catch(err){notice(err.message);}
  }
});
$("#work").addEventListener("keydown",e=>{
  if(e.target.dataset.zone && ["Enter"," "].includes(e.key)){e.preventDefault();e.target.dispatchEvent(new MouseEvent("click",{bubbles:true}));}
});
$("#work").addEventListener("input",e=>{
  if(e.target.id==="raw" && e.target.value.trim()){
    record.cords[active.id][active.i].raw=e.target.value.trim();dirty=true;
  }
  if(e.target.name && ids.includes(e.target.name))reverseInput[ids.indexOf(e.target.name)]=e.target.value;
});
$("#work").addEventListener("change",e=>{
  const t=e.target,{id,i}=active, cord=record.cords[id];
  if(t.id==="cord"){selectZone(t.value,i);focusBack("#cord");return;}
  if(t.id==="total"){newTotal=t.value;newParts=newParts.filter(p=>p!==newTotal);render();focusBack("#total");return;}
  if(t.dataset.part){newParts=Array.from(document.querySelectorAll("[data-part]:checked"),c=>c.dataset.part);return;}
  if(t.id==="visibility")cord[i]={kind:t.value==="whole"?"pending":t.value};
  else if(t.id==="knot"){
    cord[i]={kind:t.value};
    if(t.value==="single")cord[i].count=1;
    if(t.value==="long")cord[i].count=2;
    if(t.value==="other")cord[i].raw="待辨认";
  }else if(t.id==="count")cord[i].count=Number(t.value);
  else if(t.id==="raw"){
    if(!t.value.trim())notice("请输入原始标记，已保留上一条描述。");
    t.value=cord[i].raw;return;
  }
  else return;
  update();focusBack("#"+t.id);
});
$("#work").addEventListener("submit",e=>{
  if(e.target.id!=="encoder")return;
  e.preventDefault();reverseValues=ids.map(id=>Number(new FormData(e.target).get(id)));reverseInput=[...reverseValues];render();notice("已生成四条绳的对照。");
});
function install(next,key){
  record=next;sampleKey=key;dirty=false;result=solve(record);active={id:"P1",i:2};
  const prev=$("#sample option[value=import]");if(prev)prev.remove();
  if(key==="import")$("#sample").add(new Option(record.title,"import"));
  $("#sample").value=key;newTotal="T1";newParts=["P1","P2"];
  const initial=result.witnesses?.[0];reverseValues=ids.map(id=>initial?.[id]??result.domains[id][0]??0);reverseInput=[...reverseValues];
  setMode("observe");
}
function replace(next,key){
  if(!dirty){install(next,key);return;}
  pending={next,key};$("#sample").value=sampleKey;$("#replace").showModal();
}
$("#replace").addEventListener("close",()=>{if($("#replace").returnValue==="replace" && pending)install(pending.next,pending.key);pending=null;$("#replace").returnValue="";});
$("#sample").addEventListener("change",e=>replace(sample(e.target.value),e.target.value));
$("#save").addEventListener("click",()=>{
  const url=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)+"\n"],{type:"application/json"}));
  const a=document.createElement("a");a.href=url;a.download="绳结账房-"+record.title+".json";a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
  dirty=false;notice("已生成可重新打开的 JSON 录入单。");
});
$("#open").addEventListener("click",()=>$("#file").click());
$("#file").addEventListener("change",async e=>{
  const file=e.target.files[0];if(!file)return;
  try{
    if(file.size>64*1024)throw Error("录入单超过 64 KiB。");
    let data;try{data=JSON.parse(await file.text());}catch{throw Error("文件不是有效 JSON。");}
    validate(data);replace(data,"import");
  }catch(err){notice("未能打开，当前观察已保留。"+err.message);}
  e.target.value="";
});
render();

document.querySelector("#knot-key").innerHTML=Diagram.key();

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
function resetReverse(){
  reverseValues=ids.map(id=>{
    const group=result.groups.find(g=>g.members.includes(id));
    return group?.witnesses[0]?.[id] ?? result.domains[id][0] ?? null;
  });
  reverseInput=[...reverseValues];
}
function update(){result=solve(record);resetReverse();dirty=true;notice();render();}
function focusBack(selector){const el=$(selector);if(el)el.focus({preventScroll:true});}
function sampleId(){return {partial:"A",whole:"B",conflict:"C",layered:"D",raw:"E",localConflict:"F",localReadings:"G"}[sampleKey]||"↗";}
function plate(rec,title,selected,caption){
  const absent=Object.values(rec.cords).some(cord=>cord.some(mark=>mark.kind==="unsupplied"));
  return '<article class="plate"><div class="plate-head"><h2>'+title+'</h2><small>'+caption+'</small></div><div class="sheet">'+Diagram.draw(rec,selected,title)+'</div><div class="legend"><span><b>│</b>完整空位</span><span><b>⌁</b>断失</span><span><b>⫻</b>遮挡</span><span><b>?</b>待解释</span>'+(absent?'<span><b>—</b>未输入</span>':'')+'</div></article>';
}
function field(sel,label,options,value){return '<div class="field"><label for="'+sel+'">'+label+'</label><select id="'+sel+'">'+opts(options,value)+'</select></div>';}
function brief(){
  const pendingCount=result.unresolved.length;
  if(result.status==="conflict")return ["观察与汇总矛盾",
    "可核对的声明已排除全部完整读法。"+(pendingCount?"另有 "+pendingCount+" 处观察尚未解释。":"")];
  if(result.status==="uninterpreted")return ["有观察尚未解释",
    "完整读法数量未定。已核对 "+(record.relations.length-result.deferred.length)+" 条声明，"+result.deferred.length+" 条待解释。"];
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
function localAnalysis(){
  const rows=result.groups.map(group=>{
    const label=group.count===0?"确定矛盾":group.count===1?"唯一读法":group.count+" 组读法";
    const scope=group.relations.length?group.relations.map(equation).join("；"):"独立观察，尚无可核对的声明连接此绳。";
    let examples="";
    if(group.count===0){
      examples=group.conflict.map(r=>{
        const exact=[...r.parts,r.total].every(id=>result.domains[id].length===1);
        const detail=exact?r.parts.map(id=>result.domains[id][0]).join(" + ")+" = "+r.parts.reduce((v,id)=>v+result.domains[id][0],0)+"，"+r.total+" 观察为 "+result.domains[r.total][0]:"此组关系共用绳条，各自的读法无法同时成立。";
        return '<div class="wit"><b>'+equation(r)+'</b><br>'+detail+'</div>';
      }).join("");
      examples='<p class="hint">以下声明构成一组不可再缩减的冲突。</p>'+examples;
    }else{
      examples=group.witnesses.map((w,i)=>'<div class="group-witness">读法 '+(i+1)+'　'+group.members.map(id=>id+' = '+w[id]).join("　")+'</div>').join("");
    }
    return '<article class="group-entry '+(group.count===0?'group-conflict':'')+'"><div class="group-title"><b>'+group.members.join(" · ")+'</b><strong>'+label+'</strong></div><p class="hint">'+scope+'</p>'+examples+'</article>';
  }).join("");
  const deferred=result.deferred.map(r=>{
    const missing=[...r.parts,r.total].filter(id=>!result.domains[id].length);
    return '<p class="rule">'+equation(r)+'　<span>等待 '+missing.join("、")+' 的数值解释</span></p>';
  }).join("");
  const unknown=result.unresolved.map(({id,i})=>'<p>'+id+' · '+positions[i]+'　'+esc(describe(record.cords[id][i]))+'</p>').join("");
  return '<details class="local-details" '+(result.unresolved.length || result.count===0?"open":"")+'><summary>分组核对结果（'+result.groups.length+' 组可读绳）</summary><p class="hint">共用绳条的可验声明合在一组。每组只给出本组内成立的读法。</p>'+rows+
    (unknown?'<section class="pending-observation"><h3>保留原始观察</h3>'+unknown+(deferred?'<h3>暂缓的声明</h3>'+deferred:'<p>这些绳条未参与任何声明。</p>')+'</section>':'')+'</details>';
}
function ledger(){
  const summary=brief();
  const rawTable='<table class="matrix"><thead><tr><th>绳号</th><th>仅凭观察</th><th>本组核对后</th></tr></thead><tbody>'+ids.map(id=>{
    const group=result.groups.find(g=>g.members.includes(id));
    const reading=!group?"未解释":group.count===0?"∅ · 本组矛盾":listValues(group.filtered[id]);
    return '<tr><td>'+id+'</td><td>'+listValues(result.domains[id])+'</td><td>'+reading+'</td></tr>';
  }).join("")+'</tbody></table>';
  let proof="";
  if(result.count>0){
    proof='<h3>完整读法见证</h3><p class="hint">每行给出同时满足观察和全部声明的一组读数。</p>'+result.witnesses.map((w,j)=>'<div class="wit"><b>读法 '+(j+1)+'</b>　'+ids.map(id=>id+' = '+w[id]).join('　')+'</div>').join("");
  }
  proof+=localAnalysis();
  let relations=record.relations.map((r,j)=>'<div class="rule-row line"><span class="rule">'+equation(r)+'</span><button data-remove="'+j+'" aria-label="移除 '+equation(r)+'">移除</button></div>').join("");
  if(!relations)relations='<p class="hint">尚无声明。每条绳按自身观察独立计数。</p>';
  return '<div class="split"><section class="panel"><div class="panel-head"><h2>核对结果</h2><span class="micro">LEDGER</span></div><div aria-live="polite" class="output-box '+(result.count===0?"conflict":"")+'"><div class="status-title">'+summary[0]+'</div><p>'+esc(summary[1])+'</p></div>'+rawTable+'<div class="spaced">'+proof+'</div></section>'+
    '<section class="panel"><div class="panel-head"><h2>汇总关系</h2><span class="badge">已声明 '+record.relations.length+' 条</span></div>'+relations+'<div class="spaced"><h3>添加一条声明</h3><p class="hint">选出总绳，再勾选参与这一笔合计的分绳。</p>'+
    field("total","总绳",ids.map(id=>[id,id+" · "+names[id]]),newTotal)+'<div class="field"><span class="label">分绳</span><div class="checks">'+ids.filter(id=>id!==newTotal).map(id=>'<label><input type="checkbox" data-part="'+id+'" '+(newParts.includes(id)?"checked":"")+'>'+id+'</label>').join("")+'</div></div><button id="declare" class="primary">添加关系</button></div></section></div>';
}
function reverse(){
  const values=Object.fromEntries(ids.map((id,i)=>[id,reverseValues[i]]));
  const rebuilt={cords:Object.fromEntries(ids.map(id=>[id,values[id]==null?
    positions.map(()=>({kind:"unsupplied"})):encode(values[id])]))};
  const comparison=Khipu.compareReading(record,values);
  const readingStatus={conflict:"输入存在冲突",partial:"可核部分相容，仍有未解释或未输入项",compatible:"观察与声明相容"}[comparison.status];
  const rows=ids.map(id=>'<tr><td>'+id+'</td><td>'+(values[id]??"未输入")+'</td>'+comparison.marks[id].map(s=>'<td>'+s+'</td>').join("")+'</tr>').join("");
  const eqs=comparison.statements.map(({relation,parts,total,matches})=>{
    const check=matches===null?"缺少输入，算式待核":parts.join(" + ")+(matches?" = ":" ≠ ")+total;
    const reason=result.deferred.includes(relation)?" · 原观察的这条声明待解释":"";
    return '<p class="rule">'+equation(relation)+'　'+check+reason+'</p>';
  }).join("");
  return '<section class="panel"><div class="panel-head"><h2>从读数还原结图</h2><span class="micro">ENCODER</span></div><p class="hint">可读绳预填一组局部读数。未知结型留空，也可手动输入一个假设值作对照。</p><form id="encoder"><div class="reverse-inputs">'+ids.map((id,i)=>'<label class="field" for="n-'+id+'">'+id+' · '+names[id]+'<input id="n-'+id+'" name="'+id+'" type="number" '+(result.domains[id].length?"required":"")+' placeholder="待输入" min="0" max="999" step="1" value="'+esc(reverseInput[i]??'')+'"></label>').join("")+'</div><button class="primary">生成对照</button></form></section>'+
    '<div class="compare-grid">'+plate(record,"当前观察",null,"OBS")+plate(rebuilt,"反向编码",null,"ENC")+'</div>'+
    '<section class="compare-card spaced"><div class="panel-head"><h2>逐位对照</h2><span class="badge '+(comparison.status==='conflict'?'negative':'')+'">'+readingStatus+'</span></div><table class="matrix"><thead><tr><th>绳号</th><th>输入值</th><th>百位</th><th>十位</th><th>个位</th></tr></thead><tbody>'+rows+'</tbody></table><p class="source-verdict">原录入单 · '+brief()[0]+'</p><div class="spaced">'+(eqs||'<p>本录入单未声明汇总关系。</p>')+'</div><p class="hint">“可能”表示原位区断失或遮挡，输入数值只是其中一种补读。</p></section>';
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
  e.preventDefault();const form=new FormData(e.target);
  reverseValues=ids.map(id=>form.get(id)===""?null:Number(form.get(id)));reverseInput=[...reverseValues];render();notice("已生成四条绳的对照。");
});
function install(next,key){
  record=next;sampleKey=key;dirty=false;result=solve(record);active={id:"P1",i:2};
  const prev=$("#sample option[value=import]");if(prev)prev.remove();
  if(key==="import")$("#sample").add(new Option(record.title,"import"));
  $("#sample").value=key;newTotal="T1";newParts=["P1","P2"];
  resetReverse();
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

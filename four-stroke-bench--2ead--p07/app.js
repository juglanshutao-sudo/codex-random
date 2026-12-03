"use strict";
const $=id=>document.getElementById(id);
const esc=x=>String(x??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const sec=n=>n==null?"—":(n/100).toFixed(2);
const timer=n=>Math.floor(n/6000)+":"+String(Math.floor(n/100)%60).padStart(2,"0")+"."+String(n%100).padStart(2,"0");
const ident=p=>p.name+" · "+p.id;
const descBench=b=>b.length?b.map(ident).join("、"):"不登记候补";
const storageKey="four-stroke-bench.session.v1";
const demo={title:"冬训组内接力",course:"SCM",length:"50",limit:1,raw:MeetData.demo,eligible:null,chosen:null};
let event,parsed,pool,result,active=0,draftIDs,checkedKey,noticeTimer;
function notify(s){$("message").textContent=s;clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>$("message").textContent="",3300);}
function setEvent(e) {
  if(!e || typeof e.title!=="string" || !e.title.trim() || typeof e.raw!=="string")throw Error("缺少场次或原始数据。");
  if(e.eligible!==null && (!Array.isArray(e.eligible) || e.eligible.some(x=>typeof x!=="string")))throw Error("资格名单格式不完整。");
  const next=MeetData.parse(e.raw,e.course,e.length);
  const available=next.people.filter(p=>e.eligible===null || e.eligible.includes(p.id));
  const solution=Bench.plan(available,e.limit,e.chosen);
  event=e;parsed=next;pool=available;result=solution;active=0;
}
function save(){
  try {localStorage.setItem(storageKey,JSON.stringify(event));}
  catch {notify("本机存储不可用，请导出本场换棒单。");}
}
function unit(){return event.course==="SCY"?"码":"米";}
function courseLine(){return MeetData.courseLabels[event.course]+" · 4 × "+event.length+" "+unit()+"混合泳接力";}
function move(card,p,i){
  if(!p)return "缺棒";
  if(!result.main.legs.includes(p))return "候补上场";
  const orig=result.main.legs.indexOf(p);
  return orig===i?"原棒":Bench.strokes[orig]+" → "+Bench.strokes[i];
}
function printRows(legs,card) {
  const header="<tr>"+["棒次 / 泳姿","队员编号","姓名","参考秒数","调动","成绩来源"].map(t=>"<th>"+t+"</th>").join("")+"</tr>";
  return "<table>"+header+legs.map((p,i)=>"<tr>"+[String(i+1)+" "+Bench.strokes[i],p?.id??"—",p?.name??"缺棒",sec(p?.times[i]),card?move(card,p,i):"首发",p?.sources[i]??"—"].map(t=>"<td>"+esc(t)+"</td>").join("")+"</tr>").join("")+"</table>";
}
function renderPrint() {
  const m=result.main,w=result.winner;
  let doc="<h1>"+esc(event.title)+" · 池边换棒单</h1><p>"+esc(courseLine())+" · 已勾选 "+pool.length+" 人 · 候补上限 "+event.limit+" 人</p>";
  doc+="<section><h2>"+(m.complete?"主队首发 · "+timer(m.sum):"无法组成首发 · 可排的部分棒次")+"</h2>"+printRows(m.legs,null)+"</section>";
  if(w) {
    doc+="<p>登记候补："+esc(descBench(w.bench))+"。覆盖 "+w.coverage+"/4。最差增时 "+sec(w.worst)+" 秒，合计 "+(w.coverage?sec(w.total):"—")+" 秒。最快首发 "+m.count+" 套；上限内同分候补集合 "+w.allTies+" 组。</p>";
    for(const c of w.cards)doc+="<section class='cut'><h2>"+esc(ident(c.absent))+" 缺席 · "+(c.complete?timer(c.sum)+"（+"+sec(c.delta)+" 秒）":"无法完赛 · 部分配棒")+"</h2>"+printRows(c.legs,c)+"</section>";
  }
  doc+="<p>口径：同池制、同距离的单项参考成绩。只覆盖一名首发缺席；接棒与临场判断由教练核实。</p>";
  $("printout").innerHTML=doc;
}
function renderCard(){
  const c=result.winner.cards[active], incomplete=c.legs.map((p,i)=>p?null:Bench.strokes[i]).filter(Boolean);
  const header=`<div class="sheethead"><div><small>具名缺席卡 · ${active+1} / 4</small><strong>${esc(ident(c.absent))} 缺席</strong></div><div class="right"><span class="metric">${c.complete?"+"+sec(c.delta)+" 秒":"缺 "+incomplete.length+" 棒"}</span><small>${c.complete?"新参考 "+timer(c.sum):incomplete.join("、")}</small></div></div>`;
  const rows=c.legs.map((p,i)=>{
    const action=move(c,p,i);
    return `<div class="roster"><span>${Bench.strokes[i]}</span><div><b>${p?esc(p.name):"缺棒"}</b>${p?`<span class="id">${esc(p.id)}</span>`:""}${action!=="原棒"&&p?`<span class="flag">${esc(action)}</span>`:""}<small class="source">${esc(p?.sources[i]??"该棒待补")}</small></div><span class="time right">${sec(p?.times[i])}</span></div>`;
  }).join("");
  $("card").innerHTML=header+'<div class="list">'+rows+'</div><div class="sheetfoot">'+
    (c.complete?"同参考成绩的可用排法 "+c.count+" 套 · 逐棒时间单位为秒":"在登记名单内无法排满四棒。表中是一种最多棒次排法。")+'</div>';
  document.querySelectorAll("[data-card]").forEach((b,i)=>b.setAttribute("aria-pressed",String(i===active)));
}
function optionsTable() {
  return '<div class="overflow"><table class="options"><thead><tr>'+["登记人数","最佳候补集合","覆盖","最大增时","合计增时","同分组数"].map(x=>"<th>"+x+"</th>").join("")+'</tr></thead><tbody>'+
   result.options.map((o,i)=>o?"<tr>"+[i+" 人",descBench(o.bench),o.coverage+"/4",sec(o.worst),o.coverage?sec(o.total):"—",o.ties].map(x=>"<td>"+esc(x)+"</td>").join("")+"</tr>":'<tr><td>'+i+' 人</td><td colspan="5">可用候补人数不足</td></tr>').join("")+"</tbody></table></div>";
}
function render() {
  const m=result.main,w=result.winner;
  let html=`<div class="titlebar"><div><div class="meta">${esc(courseLine())}</div><h1>${esc(event.title)}</h1></div></div>`;
  if(!w){
    html+=`<div class="empty"><h2>当前名单无法排满四棒</h2><p>已勾选 ${pool.length} 人。一种最多棒次排法缺少${m.legs.map((p,i)=>p?null:Bench.strokes[i]).filter(Boolean).join("、")}。请在报名设置核对参赛资格和成绩。</p><button id="empty-edit">调整报名</button></div>`;
  }else{
    html+=`<section class="starbox"><div class="sectionhead"><h2>主队首发</h2><div><small>参考合计 </small><span class="star-time">${timer(m.sum)}</span></div></div><div class="lanegrid">`+
      m.legs.map((p,i)=>`<div class="lane"><span class="legno">0${i+1}</span><span class="stroke">${Bench.strokes[i]}</span><span class="name">${esc(p.name)}</span><small>${esc(p.id)} · ${sec(p.times[i])}</small></div>`).join("")+
      `</div><div class="starfoot"><small>${m.count} 套最快首发 · ${event.chosen?"教练已确认":"当前按编号取首组"}</small><button id="choose">${m.count>1?"比较 "+m.count+" 套首发":"确认首发"}</button></div></section>`;
    html+=`<div class="benchline"><strong>登记候补　${esc(descBench(w.bench))}</strong><span>上限 ${event.limit} 人 · 缺席可覆盖 ${w.coverage}/4</span></div>`;
    html+=`<div class="work"><section><h2>谁缺席？</h2><div class="picklist">`+w.cards.map((c,i)=>`<button class="absent" data-card="${i}" aria-controls="card" aria-pressed="${i===active}"><b>${esc(c.absent.name)}</b> <small>${esc(c.absent.id)}</small><span>${c.complete?"+"+sec(c.delta)+" 秒":"缺棒"}</span></button>`).join("")+
    `</div></section><section class="sheet" id="card" aria-live="polite"></section></div>
    <div class="sectionhead"><h2>候补名额比较</h2><button id="export">导出 CSV</button></div>${optionsTable()}
    <p class="hint">覆盖数优先，再比较已覆盖情形的最大、合计增时（秒）。上限内同分 ${w.allTies} 组；依登记人数、编号取首组。</p>`;
  }
  html+='<details class="below"><summary>输入依据 · '+parsed.matched+' 行符合场制 / '+parsed.excluded+' 行已排除</summary><p class="hint">四项依仰、蛙、蝶、自排列，单位为秒。未勾选队员不参与计算。</p><div class="overflow"><table class="options"><thead><tr><th>资格</th><th>编号 / 姓名</th>'+Bench.strokes.map(s=>"<th>"+s+"</th>").join("")+'</tr></thead><tbody>'+
  parsed.people.map(p=>"<tr><td>"+(pool.includes(p)?"已确认":"未勾选")+"</td><td>"+esc(ident(p))+"</td>"+p.times.map((t,i)=>"<td>"+sec(t)+"<small class='source'>"+esc(p.sources[i])+"</small></td>").join("")+"</tr>").join("")+"</tbody></table></div></details>";
  $("board").innerHTML=html;
  if(w){
    renderCard();
    document.querySelectorAll("[data-card]").forEach((b,i)=>b.onclick=()=>{active=i;renderCard();});
    $("choose").onclick=choose;$("export").onclick=csvExport;
  } else $("empty-edit").onclick=openSetup;
  renderPrint();
}
function csvExport(){
  const cols=["场次","池制","棒长","类型","缺席编号","缺席姓名","状态","参考合计(百分秒)","增时(百分秒)","棒次","泳姿","队员编号","姓名","参考(百分秒)","调动","成绩来源","登记候补编号","上限","同分排法数","可覆盖缺席数","最大增时(百分秒)","合计增时(百分秒)"];
  const rows=[cols],w=result.winner;
  function append(card) {
    const line=card??result.main;
    line.legs.forEach((p,i)=>rows.push([event.title,event.course,event.length,card?"缺席卡":"首发",card?.absent.id,card?.absent.name,line.complete?"可完赛":"缺棒",line.complete?line.sum:"",card?.delta,i+1,Bench.strokes[i],p?.id,p?.name,p?.times[i],card?move(card,p,i):"首发",p?.sources[i],w.bench.map(p=>p.id).join("+"),event.limit,line.count,w.coverage,w.worst,w.coverage?w.total:""]));
  }
  append(null);w.cards.forEach(append);
  const url=URL.createObjectURL(new Blob([MeetData.csv(rows)],{type:"text/csv;charset=utf-8"}));
  const a=document.createElement("a");a.href=url;a.download="池边换棒单.csv";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function draftKey(){return JSON.stringify([$("raw").value,$("course").value,$("length").value]);}
function collectChecks(){return new Set([...document.querySelectorAll("#eligible input:checked")].map(b=>b.value));}
function preview(keep) {
  const key=draftKey();
  if(keep && key===checkedKey){draftIDs=collectChecks();return true;}
  try {
    const next=MeetData.parse($("raw").value,$("course").value,$("length").value);
    if(keep && checkedKey!==null) draftIDs=collectChecks();
    $("eligible").innerHTML=next.people.map(p=>`<label><input type="checkbox" value="${esc(p.id)}" ${draftIDs?.has(p.id)?"checked":""}>${esc(ident(p))}</label>`).join("") || "该池制和距离没有匹配记录。";
    $("draft-error").textContent="";checkedKey=key;return true;
  }catch(e){$("draft-error").textContent=e.message;return false;}
}
function openSetup(){
  $("meet-title").value=event.title;$("course").value=event.course;$("length").value=event.length;
  $("limit").value=event.limit;$("raw").value=event.raw;$("upload").value="";
  checkedKey=null;draftIDs=new Set(pool.map(x=>x.id));preview(false);$("setup").showModal();
}
let lineupOffset=0, selectedLineup=[];
function showLineups(offset) {
  lineupOffset=offset;
  const main=result.main, pages=Math.ceil(main.count/Bench.pageSize);
  const rows=Bench.comparePage(pool,main,event.limit,offset);
  $("starter-hint").textContent="最快参考 "+timer(main.sum)+"，候补上限 "+event.limit+" 人。共 "+main.count+" 套，按四棒编号排序，显示第 "+(offset+1)+"–"+(offset+rows.length)+" 套。";
  $("starter-inputs").innerHTML=rows.map((row,i)=>{
    const selected=row.ids.every((id,j)=>id===selectedLineup[j]);
    const losses=row.legs.map((p,j)=>'<span class="loss-item">'+esc(p.id)+" "+(row.losses[j]==null?"缺棒":"+"+sec(row.losses[j]))+"</span>").join(" ");
    return `<label class="candidate"><input type="radio" name="candidate" value="${i}" ${selected?"checked":""}><span class="candidate-body"><b>第 ${offset+i+1} 套 · ${row.legs.map(p=>esc(p.name)+" "+esc(p.id)).join(" / ")}</b><span class="risk">覆盖 ${row.coverage}/4　最差 ${sec(row.worst)} 秒　合计 ${row.coverage?sec(row.total):"—"} 秒</span><span class="candidate-bench">候补　${esc(descBench(row.bench))}</span><span class="losses">逐人缺席（秒）　${losses}</span></span></label>`;
  }).join("");
  function mark(){ $("chosen-name").textContent="将采用（仰、蛙、蝶、自）："+selectedLineup.map(id=>ident(pool.find(p=>p.id===id))).join(" / "); }
  $("starter-inputs").querySelectorAll("input").forEach(input=>input.onchange=()=>{selectedLineup=rows[Number(input.value)].ids;mark();});
  $("prev-lineups").disabled=offset===0;$("next-lineups").disabled=offset+rows.length===main.count;
  $("lineup-page").value=Math.floor(offset/Bench.pageSize)+1;$("lineup-page").max=pages;
  $("paging").hidden=pages===1;mark();
}
function choose() {
  $("starter-error").textContent="";
  selectedLineup=result.main.legs.map(p=>p.id);
  const rank=event.chosen?Bench.fastestRank(pool,result.main,selectedLineup):0;
  showLineups(rank-rank%Bench.pageSize);$("starters").showModal();
}
$("prev-lineups").onclick=()=>showLineups(lineupOffset-Bench.pageSize);
$("next-lineups").onclick=()=>showLineups(lineupOffset+Bench.pageSize);
$("jump-lineups").onclick=()=>{
  const input=$("lineup-page");
  if (!input.value || !input.reportValidity())return;
  showLineups((Number(input.value)-1)*Bench.pageSize);
};
$("edit").onclick=openSetup;$("print").onclick=()=>window.print();$("close").onclick=()=>$("setup").close();
$("close-starters").onclick=()=>$("starters").close();$("preview").onclick=()=>preview(true);
$("course").onchange=$("length").onchange=()=>preview(true);
$("upload").onchange=async()=>{
  const f=$("upload").files[0];if(!f)return;
  try{
    if(f.size>1200000)throw Error("文件过大，请仅保留本组报名记录。");
    $("raw").value=await f.text();
    checkedKey=null;draftIDs=new Set();preview(false);$("eligible").scrollIntoView({block:"nearest"});
  }catch(e){$("draft-error").textContent=e.message;}
};
$("setup-form").onsubmit=e=>{
  e.preventDefault();
  if(checkedKey!==draftKey()){
    if(preview(true))$("draft-error").textContent="成绩已更新。请核对下方参赛勾选，再生成换棒单。";
    return;
  }
  try {
    const ids=[...collectChecks()], raw=$("raw").value, course=$("course").value,length=$("length").value,
          same=raw===event.raw && course===event.course && length===event.length && ids.join()===pool.map(p=>p.id).join();
    setEvent({title:$("meet-title").value.trim(),course,length,raw,limit:Number($("limit").value),eligible:ids,chosen:same?event.chosen:null});
    render();$("setup").close();save();
  }catch(error){$("draft-error").textContent=error.message;}
};
$("starter-form").onsubmit=e=>{
  e.preventDefault();
  try {setEvent({...event,chosen:selectedLineup});render();$("starters").close();save();}
  catch(error){$("starter-error").textContent=error.message;}
};
try{const saved=localStorage.getItem(storageKey);setEvent(saved?JSON.parse(saved):demo);}
catch{setEvent(demo);notify("已打开演练样例，原存档未能读取。");}
render();

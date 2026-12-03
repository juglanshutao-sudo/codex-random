"use strict";
const {cases,labels,judge,inspect,walk}=PacketWitness;
const $=id=>document.getElementById(id);
const positions=arr=>arr.map(p=>"("+p.join(", ")+")").join(" · ");
const notes={
  harbour:{tip:"正面朝上，两翼各向中间折一次。纸包始终留在中栏，北边朝上。",first:"H · 展平孔拓",second:"A · 收件人抄录",card1:"H　封包定位 (65, 19) mm。展开可见三个针眼，(35,19)、(65,19)、(135,19) mm。",card2:"A　外封上抄得「东汊邮所」。对光核字，东汊在右翼背面，西浦在左翼背面。",figure:["摊平检材","摊平检材与地址抄录"]},
  compass:{tip:"正方形只折一次。东北角可沿左上—右下斜线折到西南；西北角可沿右上—左下斜线折到东南。",first:"F · 封包计层",second:"P · 展平孔拓",card1:"F　封包仍在原纸定位框内，(31, 61) mm 处一次穿过两层。图示定位点。",card2:"P　展平后在 (31, 61)、(61, 31) mm 各找到一孔。",figure:["定位框与折轴","摊平检材与孔拓"]}
};
let current="harbour";let progress={};
function state(){return progress[current]||(progress[current]={level:1,passed:false});}
function save(){try{localStorage.setItem("packet-witness-1",JSON.stringify(progress));}catch{}}
try{const saved=JSON.parse(localStorage.getItem("packet-witness-1")||"{}");for(const k of Object.keys(cases)){if([1,2].includes(saved?.[k]?.level)&&typeof saved[k].passed==="boolean")progress[k]=saved[k];}}catch{}
function render(){
  const c=cases[current],n=notes[current],s=state(),i=s.level;
  document.querySelectorAll("[data-case]").forEach(b=>{const active=b.dataset.case===current;b.classList.toggle("active",active);b.setAttribute("aria-pressed",active);});
  $("name").textContent=c.name;$("folio").textContent="DOSSIER / "+c.number;
  $("plateTitle").textContent=n.figure[i-1];$("round").textContent="物证 "+i+" / 2　·　"+(i===1?"初次鉴定":"追加鉴定");
  $("drawing").innerHTML=Plates.specimen(c,current==="harbour"?c.clues[0].value:i===1?[c.pin]:c.clues[1].value);
  $("caption").textContent=i===1?n.card1:n.card1+"　"+n.card2;
  $("prompt").textContent=i===1?"纸痕支持哪几种折法？":"新物证会排除哪一种？";
  $("intro").textContent=n.tip;
  $("histories").innerHTML="<legend>勾选所有仍可成立的折史</legend>"+c.histories.map(h=>'<label class="option"><input name="h" type="checkbox" value="'+h+'">'+labels[h]+'</label>').join("");
  $("surface").innerHTML=i===2?'<label for="face">孔位处的顶层纸面</label><select id="face"><option value="">选择纸片与正反</option>'+Object.keys(c.faces).flatMap(id=>["＋","−"].map(sign=>'<option value="'+id+(sign==="＋"?"+":sign)+'">'+id+' '+sign+'</option>')).join("")+'</select>':"";
  $("cite").innerHTML='<option value="">选择证据编号</option>'+[[n.first.split(" ")[0],n.first],["Z","Z · 未归档的猜测"],...(i===2?[[n.second.split(" ")[0],n.second]]:[])].map(([id,t])=>'<option value="'+id+'">'+t+'</option>').join("");
  $("feedback").textContent="";$("forward").innerHTML="";$("replay").hidden=true;$("ballot").hidden=s.passed;
  if(s.passed)passed();
}
function passed(){
  const c=cases[current],s=state(),rows=judge(c,s.level),ok=rows.filter(r=>!r.firstConflict);
  $("ballot").hidden=true;
  $("feedback").textContent=s.level===1?"已签署：两种折法都符合本轮物证。用下一份物证尝试区分它们。":"结案：仅「"+labels[ok[0].history]+"」相容，孔位顶层 "+ok[0].top+"。";
  if(s.level===1){
    $("forward").innerHTML='<button type="button" class="next">启封第二份物证　↗</button>';
    $("forward").firstChild.onclick=()=>{s.level=2;s.passed=false;save();render();};
  }else{
    const bad=rows.find(r=>r.firstConflict),f=bad.firstConflict;
    $("forward").textContent="排除「"+labels[bad.history]+"」："+conflictText(f)+"。";
    $("replay").hidden=false;
    $("controls").innerHTML=c.histories.map(h=>'<button class="minor" data-replay="'+h+'">'+labels[h]+'</button>').join("");
    $("controls").querySelectorAll("button").forEach(b=>b.onclick=()=>replay(b.dataset.replay));replay(ok[0].history);
  }
}
function conflictText(f){const format=v=>Array.isArray(v)?positions(v):String(v);return "物证 "+f.id+" 记录 "+format(f.expected)+"，该折法得到 "+format(f.actual);}
function replay(h){
  const c=cases[current],steps=walk(c,h).reverse(),r=inspect(c,h);
  const row=judge(c,2).find(item=>item.history===h);
  $("replayVerdict").textContent="正在复折「"+labels[h]+"」 · "+(row.firstConflict?"排除。"+conflictText(row.firstConflict):"与两份物证相容。");
  $("controls").querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.replay===h));
  $("steps").innerHTML=steps.map((st,i)=>{
    // Map the same initial-paper holes forward into this intermediate frame.
    const marked=new Map();
    const original=walk(c,h)[0];
    for(const p of r.holes){const src=original.find(f=>PacketWitness.inside(f.poly,p));const face=st.find(f=>f.id===src.id);const q=face.folds.reduce((v,a)=>PacketWitness.reflect(v,a),p);marked.set(q.join(","),q);}
    return '<div class="step"><b>'+(i===0?"封包":i===steps.length-1?"完全展开":"揭开第一层")+'</b>'+Plates.paper(c,st,[...marked.values()],false)+'<p>'+(i===0?"孔位层次（底→顶）："+r.bottomToTop.join(" / "):"撤销 "+h[h.length-i]+" 折 · "+marked.size+" 处可见孔")+'</p></div>';
  }).join("");
}
$("ballot").oninput=()=>{$("feedback").textContent="";};
$("ballot").onsubmit=e=>{
  e.preventDefault();const c=cases[current],s=state(),rows=judge(c,s.level),clicked=[...document.querySelectorAll('input[name="h"]:checked')].map(v=>v.value);
  const ok=rows.filter(r=>!r.firstConflict);
  let msg="";
  if(!clicked.length)msg="请先勾选至少一种折史。";
  else if($("cite").value!==c.clues[s.level-1].id)msg="请引用本轮刚打开的实测物证。";
  else if(rows.some(r=>r.firstConflict&&clicked.includes(r.history)))msg=conflictText(rows.find(r=>r.firstConflict&&clicked.includes(r.history)).firstConflict)+"。重新检验被选折史。";
  else if(ok.some(r=>!clicked.includes(r.history)))msg="另有折史也与已开物证相容。请交换折序或折轴再检验。";
  else if(s.level===2&&$("face").value!==ok[0].top)msg="折史已相容。检查被翻起纸片的正背及孔位所落的分区。";
  if(msg){$("feedback").textContent=msg;return;}
  s.passed=true;save();passed();
};
document.querySelectorAll("[data-case]").forEach(b=>b.onclick=()=>{if(current===b.dataset.case)return;current=b.dataset.case;render();});
$("reset").onclick=()=>{progress[current]={level:1,passed:false};save();render();};
render();

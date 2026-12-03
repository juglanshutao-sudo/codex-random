(function tableUI(){
"use strict";
const $=s=>document.querySelector(s), stage=$("#stage"), notice=$("#notice");
let game,gen,at,picks,personal,phase;
function restart(){game=Ferry.simulate(Number($("#port").value),$("#mode").value,Number($("#seed").value));gen=0;at=0;picks=[];personal=[];view("learn")}
function btn(act,label,primary=false){return '<button type="button" data-act="'+act+'" class="'+(primary?"primary":"")+'">'+label+'</button>'}
function art(id,showText=false){return FerryArt.icon(game.port,id,showText?FerryArt.describe(game.port,id):"")}
function code(id){return Ferry.code(id)}
function strip(){return '<p class="kicker">'+Ferry.ports[game.port].name+'　／　第 '+["一","二","三"][gen]+' 代　／　'+Ferry.modes[game.mode]+'</p>'}
function titles(title,side){return '<div class="headrow"><h2>'+title+'</h2><span class="seal">'+side+'</span></div>'}
function deck(){return game.rounds[gen].tags.map(t=>'<div class="tag"><span class="serial">'+code(t.id)+'</span>'+art(t.id,true)+'<strong>'+t.word+'</strong></div>').join("")}
function deliveryTable(r,answers){
 return '<table class="outcomes"><thead><tr><th>口信</th><th>真件</th><th>指认</th><th>结果</th></tr></thead><tbody>'+r.orders.map((o,k)=>'<tr><td>'+o.word+'</td><td>'+code(o.id)+' · '+(o.seen?'已见':'未见')+'</td><td>'+code(answers[k])+'</td><td>'+(o.id===answers[k]?'送达':'错递')+'</td></tr>').join("")+'</tbody></table>';
}
function learnedOrigins(g,id){
 const e=game.rounds[g].edges[id];if(e.length===0)return '自创新名';return e.map(v=>code(v.id)+' '+v.kind).join(' · ');
}
function totals(g){return g.rounds.reduce((a,r)=>[a[0]+r.score.seen,a[1]+r.score.unseen],[0,0])}
function observed(r){const s=Ferry.score(r.orders,picks);return '已见 '+s.seen+'/2　·　未见 '+s.unseen+'/2'}
function report(){
 const compare=Object.keys(Ferry.modes).map(k=>{const g=Ferry.simulate(game.port,k,game.seed),v=totals(g);return '<tr><th>'+Ferry.modes[k]+'</th><td>'+v[0]+'/6</td><td>'+v[1]+'/6</td></tr>'}).join('');
 const lineage=Ferry.all.map(id=>'<tr><th>'+code(id)+'</th>'+game.archive.map((dict,g)=>'<td>'+dict[id]+(g?'<small>← '+learnedOrigins(g-1,id)+'</small>':'')+'</td>').join('')+'</tr>').join('');
 return '<p class="kicker">'+Ferry.ports[game.port].name+'　／　航次 '+game.seed+'　／　模拟归档</p>'+titles('开封词谱',Ferry.modes[game.mode])+'<p>同一题序，三种造词方式。模拟抄录六签无误，遇到重名时按种子选一件。</p><table class="outcomes"><tr><th>模拟词策</th><th>已见送达</th><th>未见送达</th></tr>'+compare+'</table>'+
 (personal.length?'<h3>你在本机的指认</h3><p>'+personal.map((p,i)=>'第 '+(i+1)+' 代：已见 '+p.seen+'/2，未见 '+p.unseen+'/2').join('　／　')+'。同机复盘可能带有跨代记忆。</p>':'')+
 '<h3>三代交付单</h3>'+game.rounds.map((r,i)=>'<details><summary>第 '+(i+1)+' 代　·　已见 '+r.score.seen+'/2，未见 '+r.score.unseen+'/2</summary><p>收签 '+r.tags.map(t=>code(t.id)).join('、')+'；归档六签 '+r.next.map(code).join('、')+'。</p>'+deliveryTable(r,r.answers)+'</details>').join('')+
 '<h3>词根从哪儿来</h3><p>箭头记下本策略实际采用的上一代货号与动作。纸上游戏由造词人亲自勾选。只有拼写相近时，写作“？猜测”。</p><div class="scroll" role="region" aria-label="按货号与世代排列的词谱" tabindex="0"><table class="manifest"><tr><th>货号</th><th>创港</th><th>一代</th><th>二代</th><th>三代</th></tr>'+lineage+'</table></div><div class="actions">'+btn('save','导出模拟记录',true)+btn('print','打印词谱')+btn('again','再走一航')+'</div>';
}
function view(next){
 phase=next;const r=game.rounds[gen];
 if(next==="learn"){stage.innerHTML=strip()+titles('只带走六个名字','记签')+'<p>把名字和图案配起来。收起后，按四封口信各指认一件货物。</p><div class="deck">'+deck()+'</div><div class="actions">'+btn('hide','收起名签，接收口信',true)+btn('reveal','直接看本局模拟')+'</div>'}
 if(next==="guess"){stage.innerHTML=strip()+titles('哪件货物该上船？','口信 '+(at+1)+' / 4')+'<p class="spoken" lang="und">'+r.orders[at].word+'</p><div class="deck">'+Ferry.all.map(id=>'<button type="button" class="cargo" data-id="'+id+'" aria-label="选择 '+code(id)+'，'+FerryArt.describe(game.port,id)+'"><span class="serial">'+code(id)+'</span>'+art(id)+'</button>').join('')+'</div><p class="note">每封独立交付，可重复选择货物。四次选定后统一揭晓。</p>'}
 if(next==="tally"){stage.innerHTML=strip()+titles('本代回执','本机指认')+'<p class="stats">'+observed(r)+'</p>'+deliveryTable(r,picks)+'<p>模拟接班人依照“'+Ferry.modes[game.mode]+'”命名，并留给下一代六签。三人桌游可在纸上自行挑签。</p><div class="actions">'+btn('next',gen===2?'开启三代词谱':'接手下一代',true)+'</div>'}
 if(next==="report")stage.innerHTML=report();
 notice.textContent={learn:"记签",guess:"口信 "+(at+1),tally:"本代回执",report:"模拟归档"}[next];if(document.activeElement!==document.body)stage.focus();
}
stage.addEventListener("click",e=>{
 const b=e.target.closest("button");if(!b)return;
 if(phase==="guess"&&b.hasAttribute("data-id")){
  picks.push(Number(b.dataset.id));at++;if(at===4){personal.push(Ferry.score(game.rounds[gen].orders,picks));view("tally")}else view("guess");return;
 }
 switch(b.dataset.act){
  case "hide":view("guess");break;
  case "reveal":view("report");break;
  case "next":if(gen===2){view("report")}else{gen++;at=0;picks=[];view("learn")}break;
  case "again":restart();break;
  case "save":{const body={kind:"策略模拟",humanPractice:personal,simulation:game};const url=URL.createObjectURL(new Blob([JSON.stringify(body,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="ferry-"+game.port+"-"+game.mode+"-"+game.seed+".json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);break}
  case "print":window.print();break;
 }
});
$("#port").addEventListener("change",()=>{$("#seed").value=String(Ferry.ports[Number($("#port").value)].seed);restart()});
$("#config").addEventListener("submit",e=>{e.preventDefault();if($("#config").reportValidity())restart()});
restart();
})();

(function tableUI(){
"use strict";
const $=s=>document.querySelector(s), stage=$("#stage"), notice=$("#notice");
const key="heirloom-lexicon:v2:"+location.pathname;
let state, game, gen;
function persist(){try{sessionStorage.setItem(key,JSON.stringify(state))}catch{}}
function restart(){state=Voyage.start(Number($("#port").value),$("#mode").value,Number($("#seed").value));hydrate()}
function hydrate(){game=Ferry.simulate(state.port,state.mode,state.seed);$("#port").value=String(state.port);$("#mode").value=state.mode;$("#seed").value=String(state.seed);draw()}
function recover(){try{const s=JSON.parse(sessionStorage.getItem(key));if(Voyage.valid(s)){state=s;hydrate();return}}catch{}restart()}
function btn(act,label,primary=false){return '<button type="button" data-act="'+act+'" class="'+(primary?"primary":"")+'">'+label+'</button>'}
function art(id,showText=false){return FerryArt.icon(game.port,id,showText?FerryArt.describe(game.port,id):"")}
function code(id){return Ferry.code(id)}
function strip(){return '<p class="kicker">'+Ferry.ports[game.port].name+'　／　第 '+["一","二","三"][gen]+' 代　／　'+Ferry.modes[game.mode]+'</p>'}
function titles(title,side){return '<div class="headrow"><h2>'+title+'</h2><span class="seal">'+side+'</span></div>'}
function deck(){return game.rounds[gen].tags.map(t=>'<div class="tag">'+art(t.id,true)+'<strong>'+t.word+'</strong></div>').join("")}
function deliveryTable(r,answers){
 return '<table class="outcomes"><thead><tr><th>口信</th><th>真件</th><th>指认</th><th>结果</th></tr></thead><tbody>'+r.orders.map((o,k)=>'<tr><td>'+o.word+'</td><td>'+code(o.id)+' · '+(o.seen?'已见':'未见')+'</td><td>'+code(answers[k])+'</td><td>'+(o.id===answers[k]?'送达':'错递')+'</td></tr>').join("")+'</tbody></table>';
}
function learnedOrigins(g,id){
 const e=game.rounds[g].edges[id];if(e.length===0)return '自创新名';return e.map(v=>code(v.id)+' '+v.kind).join(' · ');
}
function totals(g){return g.rounds.reduce((a,r)=>[a[0]+r.score.seen,a[1]+r.score.unseen],[0,0])}
function report(){
 const personal=state.picks.flatMap((p,i)=>p.length===4?[Ferry.score(game.rounds[i].orders,p)]:[]);
 const compare=Object.keys(Ferry.modes).map(k=>{const g=Ferry.simulate(game.port,k,game.seed),v=totals(g);return '<tr><th>'+Ferry.modes[k]+'</th><td>'+v[0]+'/6</td><td>'+v[1]+'/6</td></tr>'}).join('');
 const lineage=Ferry.all.map(id=>'<tr><th>'+art(id,true)+'<span>'+code(id)+'</span></th>'+game.archive.map((dict,g)=>'<td>'+dict[id]+(g?'<small>← '+learnedOrigins(g-1,id)+'</small>':'')+'</td>').join('')+'</tr>').join('');
 return '<p class="kicker">'+Ferry.ports[game.port].name+'　／　航次 '+game.seed+'　／　模拟归档</p>'+titles('开封词谱',Ferry.modes[game.mode])+'<p>同一题序，三种造词方式。模拟抄录六签无误，遇到重名时按种子选一件。</p><table class="outcomes"><tr><th>模拟词策</th><th>已见送达</th><th>未见送达</th></tr>'+compare+'</table>'+
 (personal.length?'<h3>你在本机的指认</h3><p>'+personal.map((p,i)=>'第 '+(i+1)+' 代：已见 '+p.seen+'/2，未见 '+p.unseen+'/2').join('　／　')+'。同机复盘可能带有跨代记忆。</p>'+state.picks.map((p,i)=>p.length===4?'<details class="own"><summary>查看第 '+(i+1)+' 代的本人交付底联</summary>'+deliveryTable(game.rounds[i],p)+'</details>':'').join(''):'')+
 '<h3>三代交付单</h3>'+game.rounds.map((r,i)=>'<details><summary>第 '+(i+1)+' 代　·　已见 '+r.score.seen+'/2，未见 '+r.score.unseen+'/2</summary><p>收签 '+r.tags.map(t=>code(t.id)).join('、')+'；归档六签 '+r.next.map(code).join('、')+'。</p>'+deliveryTable(r,r.answers)+'</details>').join('')+
 Workshop.render(game,state.picks,state.workshop)+'<h3>词根从哪儿来</h3><p>箭头记下本策略实际采用的上一代货号与动作。纸上游戏由造词人亲自勾选。只有拼写相近时，写作“？猜测”。</p><div class="scroll" role="region" aria-label="按货号与世代排列的词谱" tabindex="0"><table class="manifest"><tr><th>货物</th><th>创港</th><th>一代</th><th>二代</th><th>三代</th></tr>'+lineage+'</table></div><div class="actions">'+btn('save','导出模拟记录',true)+btn('print','打印词谱')+btn('again','再走一航')+'</div>';
}
function draw(){
 gen=state.gen;const p=state.phase,answers=state.picks[gen],at=answers.length,r=game.rounds[gen];let body;
 if(p==="learn")body=strip()+titles('只带走六个名字','记签')+'<p>把词和器形、腹纹、封口配起来。四封口信结束后才交接。</p><div class="deck">'+deck()+'</div><div class="actions">'+btn('hide','收起六签，接收口信',true)+btn('reveal','直接看本局模拟')+'</div>';
 if(p==="guess")body=strip()+titles('哪件货物该上船？','口信 '+(at+1)+' / 4')+'<p class="spoken" lang="und">'+r.orders[at].word+'</p><div class="deck choices">'+Voyage.layout(state).map((id,s)=>'<button type="button" class="cargo" data-slot="'+s+'" aria-label="选择'+FerryArt.describe(game.port,id)+'">'+art(id)+'</button>').join('')+'</div><p>先挑外观，再确认入簿。</p>';
 if(p==="preview")body=strip()+titles('这件货物上船吗？','待确认')+'<p class="spoken" lang="und">'+r.orders[at].word+'</p><div class="selected">'+art(state.pending,true)+'</div><p>封存前可以撤回。封存后只揭开所选货物的档号。</p><div class="actions">'+btn('lock','锁定选择，揭号入簿',true)+btn('undo','撤回并重选')+'</div>';
 if(p==="ticket"){const selected=answers[at-1];body=strip()+titles('已封存本次选择','回执 '+at+' / 4')+'<div class="receipt">'+art(selected,true)+'<span>所选货物<br><b>'+code(selected)+'</b></span></div><p>目标和得分将在三代开封后公布。</p><div class="actions">'+btn('file',at===4?'收好本代私簿':'接下一封口信',true)+'</div>'}
 if(p==="tally")body=strip()+titles('本代私簿已封存','四封已齐')+'<p>模拟接班人将留下六张新签。下一代只看见寄来的图与词。</p><div class="actions">'+btn('next',gen===2?'开启三代词谱':'接手下一代',true)+'</div>';
 if(p==="report")body=report();
 stage.innerHTML=body;stage.dataset.phase=p;persist();notice.textContent=({learn:'记签',guess:'口信 '+(at+1),preview:'待确认',ticket:'所选货物已封存',tally:'私簿已封存',report:'模拟归档'})[p];if(document.activeElement!==document.body)stage.focus();
}
stage.addEventListener("click",e=>{
 const b=e.target.closest("button");if(!b)return;
 if(b.hasAttribute("data-slot")){if(Voyage.move(state,"pick",Number(b.dataset.slot)))draw();return}
 const act=b.dataset.act;
 if(Voyage.move(state,act)){draw();return}
 if(state.phase!=="report")return;
 if(act==="again"){restart();return}
 if(act==="print"){window.print();return}
 if(act==="save"){const body={kind:"策略模拟",humanPractice:state.picks.map((ids,i)=>({ids,score:ids.length===4?Ferry.score(game.rounds[i].orders,ids):null})),simulation:game,archiveExperiment:{selection:Workshop.settings(game,state.picks,state.workshop),history:Workshop.replay(game,Workshop.settings(game,state.picks,state.workshop))}};const url=URL.createObjectURL(new Blob([JSON.stringify(body,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download="ferry-"+game.port+"-"+game.mode+"-"+game.seed+".json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
});
stage.addEventListener("change",e=>{
 const field=e.target.dataset?.lab;
 if(state.phase!=="report"||!["event","cut","add"].includes(field))return;
 const current=Workshop.settings(game,state.picks,state.workshop), chosen=Number(e.target.value);
 state.workshop=field==="event"?{event:chosen}:{event:current.event,cut:current.cut,add:current.add,[field]:chosen};
 persist();
 document.getElementById("workshop").outerHTML=Workshop.render(game,state.picks,state.workshop);
 document.getElementById("lab-"+field).focus();
});
$("#port").addEventListener("change",()=>{$("#seed").value=String(Ferry.ports[Number($("#port").value)].seed);restart()});
$("#config").addEventListener("submit",e=>{e.preventDefault();if($("#config").reportValidity())restart()});
recover();
})();

"use strict";
const R=window.Undertow, pilot=window.NavigatorAI, $=id=>document.getElementById(id);
const suits=["ray","shell","anchor"], players=["你","领航员"], key="undertow.deal.1";
const img=s=>"assets/"+suits[s]+".svg";
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let s, replayLog, cursor, storageMessage="";
try{
  const old=localStorage.getItem(key);
  s=old?R.replay(JSON.parse(old)):R.create("SOUND-2402");
}catch{ s=R.create("SOUND-2402"); storageMessage="未能读取上局，已开启默认牌局。"; }
function persist(){try{localStorage.setItem(key,JSON.stringify(R.record(s)));}catch{storageMessage="浏览器无法保存，请在战报里复制牌谱。";}}
function auto(){
  if(s.phase==="play"&&s.turn===1) R.act(s,pilot.choose(R.observe(s,1)));
  persist();
}
function pos(n){return n>0?"+"+n:String(n);}
function title(tide){return tide===0?"上半潮":"下半潮";}
function parts(s,tide,p){let d=R.detail(s,tide,p);return d.won+" 墩 − "+d.hits+" 张 × 2 = "+pos(d.points)+" 分";}
function totals(s,p){return [0,1].reduce((sum,t)=>sum+R.detail(s,t,p).points,0);}
function card(c,opts={}){
  const tag=opts.button?"button":"div", st=R.suit(c);
  const attrs=opts.button?' type="button" data-card="'+c+'" aria-label="出'+R.name(c)+'" '+(opts.disabled?"disabled":""):"";
  return '<'+tag+' class="card s'+st+'"'+attrs+'><span class="corner"><b>'+R.rank(c)+'</b><em>'+R.suits[st]+'</em></span><img src="'+img(st)+'" alt=""><span class="mini" aria-hidden="true">'+R.rank(c)+'</span>'+(opts.tag?'<span class="state-tag">'+opts.tag+'</span>':'')+'</'+tag+'>';
}
function render(){
  const playing=s.phase==="play", last=s.history.at(-1);
  const reveal=s.phase==="reveal"||s.phase==="end";
  $("seed").textContent=s.seed;
  const contract=s.contracts[s.tide][0];
  $("target-art").src=img(contract);$("contract-name").textContent="避收「"+R.suits[contract]+"」";
  $("tide").textContent=title(s.tide)+"  /  TIDE "+(s.tide?"II":"I");
  const completed=s.history.filter(t=>t.tide===s.tide).length;
  $("trick").textContent="第 "+String(playing?completed+1:completed).padStart(2,"0")+" 墩";
  $("opponent").innerHTML='<span class="opname">领航员 · '+s.hands[1].length+' 张</span><div class="backs" aria-hidden="true">'+'<i></i>'.repeat(s.hands[1].length)+'</div>';
  const leader=playing?(s.lead.length?1-s.turn:s.turn):last.leader;
  $("center").innerHTML=[leader,1-leader].map((p,i)=>'<div class="spot">'+(s.lead[i]===undefined?'<div class="empty" aria-label="待出牌">+</div>':card(s.lead[i]))+'<span class="seat">'+players[p]+' · '+(i?"跟牌":"领出")+'</span></div>').join("");
  const lead=s.lead[0], legal=playing?R.legal(s.hands[0],lead):[];
  const need=playing&&lead!==undefined&&legal.some(c=>R.suit(c)===R.suit(lead));
  let status, hint;
  if(playing){
    status=lead===undefined?"你领出本墩":need?"轮到你跟「"+R.suits[R.suit(lead)]+"」":"你缺领出花色，可垫任意牌";
    hint=lead===undefined?"选择一张牌领出。":need?"点选同花色手牌跟出。":"点选一张手牌垫出。";
  }else{
    status=players[last.winner]+"收墩";
    if(reveal)status+=" · "+(s.phase==="end"?"终局":"合约揭晓");
    hint=reveal?"打开结算可查看两人的合约与逐项得分。":"两张牌归收墩者，下墩由其领出。";
  }
  $("tablefoot").innerHTML=esc(status)+(playing?"":'<button class="advance" id="advance">'+(s.phase==="trick"?"下一墩 →":"查看结算 →")+'</button>');
  $("instruction").textContent=hint;
  $("count").textContent=s.hands[0].length+" / 6";
  $("hand").innerHTML=s.hands[0].map(c=>card(c,{button:true,disabled:!legal.includes(c),tag:!playing?"":legal.includes(c)?"可出":"须跟色"})).join("")||'<p class="endhand">本潮手牌已出尽。</p>';
  $("scores").innerHTML=players.map((label,p)=>{
    const settled=[0,1].filter(t=>t<s.tide||t===s.tide&&reveal).reduce((n,t)=>n+R.detail(s,t,p).points,0);
    return '<div class="score-row"><span>'+label+'</span><b>'+pos(settled)+'</b></div>';
  }).join("");
  $("score-note").textContent=storageMessage||"每潮收齐六墩后结分。";
}
function progress(a){
  R.act(s,a);auto();render();
  const focus=$("advance")||$("hand").querySelector("button:not(:disabled)");
  if(focus)focus.focus({preventScroll:true});
}
$("hand").onclick=e=>{const b=e.target.closest("[data-card]");if(b&&!b.disabled)progress(Number(b.dataset.card));};
$("tablefoot").onclick=e=>{if(e.target.id==="advance"){if(s.phase==="trick")progress("next");else settlement();}};
function dialog(title,html){
  $("dialog-title").textContent=title;$("dialog-body").innerHTML=html;
  if(!$("dialog").open)$("dialog").showModal();
}
$("close").onclick=()=>$("dialog").close();
$("dialog").onclick=e=>{if(e.target===$("dialog"))$("dialog").close();};
$("rules").onclick=()=>dialog("玩法",'<p>你与领航员打完一副 24 张牌，共两潮。每潮双方各持六张。总分高者获胜，同分为平局。</p><ol><li>领出任意一张。跟牌者有同花色必须跟同花色，缺色可垫任意牌。没有王牌。</li><li>领出花色中点数较高者收进两张牌，并领下一墩。每收一墩得 1 分。</li><li>每潮各自抽取一种不同的秘密花色。收进自己的合约花色，每张扣 2 分，包括自己出的牌。桌旁显示你的合约，六墩后双方揭约。</li><li>领航员先领上半潮，你先领下半潮。后半沿用同一副牌剩余的十二张。</li></ol><p>键盘使用 Tab 选牌，回车或空格出牌。浏览器会自动保存当前牌局。</p>');
function newDeal(){
  dialog("开始新牌局",'<p>输入相同种子可重现发牌和合约。新局会替换当前进度，可先从战报保存牌谱。</p><form id="newform"><label for="newseed">牌种子</label><input id="newseed" maxlength="48" required autocomplete="off"><p id="error" class="notice" role="alert"></p><button class="primary">发牌</button></form>');
  $("newseed").value="SOUND-"+Math.floor(1000+Math.random()*9000);
  $("newform").onsubmit=e=>{e.preventDefault();try{s=R.create($("newseed").value.trim());storageMessage="";auto();render();$("dialog").close();}catch(err){$("error").textContent=err.message;}};
}
$("newdeal").onclick=newDeal;
function settlement(){
  const end=s.phase==="end";
  const total=[totals(s,0),totals(s,1)];
  const header=end?(total[0]===total[1]?"平局":total[0]>total[1]?"你获胜":"领航员获胜"):"上半潮揭约";
  const tides=end?[0,1]:[0];
  dialog(header,(end?'<p>全局总分　你 <b>'+pos(total[0])+'</b>　/　领航员 <b>'+pos(total[1])+'</b></p>':'')+tides.map(t=>'<h3>'+title(t)+'</h3><table><thead><tr><th>玩家</th><th>避收</th><th>结分</th></tr></thead><tbody>'+players.map((p,i)=>'<tr><td>'+p+'</td><td>'+R.suits[s.contracts[t][i]]+'</td><td>'+parts(s,t,i)+'</td></tr>').join("")+'</tbody></table>').join("")+(end?'<button class="primary" id="after">逐墩重放</button>':'<button class="primary" id="after">开始下半潮 →</button>'));
  $("after").onclick=()=>{if(end)openReport();else{$("dialog").close();progress("next");}};
}
function replayFrame(){
  const f=R.replay(replayLog,cursor), last=f.history.at(-1);
  let read=f.phase==="play"?(f.lead.length?players[1-f.turn]+"领出 "+R.name(f.lead[0])+"，等待跟牌":players[f.turn]+"待领出"):players[last.leader]+"领出 "+R.name(last.cards[0])+"，"+players[1-last.leader]+"跟 "+R.name(last.cards[1])+"，"+players[last.winner]+"收墩";
  if(f.phase==="reveal"||f.phase==="end")read+="。双方揭约　你避"+R.suits[f.contracts[f.tide][0]]+"，领航员避"+R.suits[f.contracts[f.tide][1]];
  if(f.phase==="end")read+="。终局 "+pos(totals(f,0))+" ∶ "+pos(totals(f,1));
  $("framecount").textContent=cursor+" / "+replayLog.actions.length;
  $("replayframe").textContent=title(f.tide)+" · "+read;
  $("prev").disabled=cursor===0;$("forward").disabled=cursor===replayLog.actions.length;
  const r=f.history;
  $("traces").innerHTML=r.length?'<table><thead><tr><th>墩</th><th>领出</th><th>跟牌</th><th>收墩</th></tr></thead><tbody>'+r.map((t,i)=>'<tr><td>'+String(i+1).padStart(2,"0")+'</td><td>'+players[t.leader]+' '+R.name(t.cards[0])+'</td><td>'+R.name(t.cards[1])+'</td><td>'+players[t.winner]+'</td></tr>').join("")+'</tbody></table>':'<p>第一墩尚未收齐。</p>';
}
function openReport(log=R.record(s),at=log.actions.length){
  replayLog=log;cursor=at;
  dialog("战报与重放",'<h3 id="replayseed"></h3><div id="replaybar"><button class="action" id="start">回到开局</button><button class="action" id="prev">上一步</button><span id="framecount"></span><button class="action" id="forward">下一步</button></div><div id="replayframe" aria-live="polite"></div><button class="action" id="replaymemo">查看此步记牌簿</button><div class="replay-moves" id="traces"></div><label for="log">牌谱 · 可复制或粘贴</label><textarea id="log" spellcheck="false"></textarea><button class="action" id="load">校验并重放</button><p id="error" class="notice" role="alert"></p>');
  $("replaymemo").onclick=()=>showNotebook(R.replay(replayLog,cursor),true);
  $("log").value=JSON.stringify(replayLog);$("replayseed").textContent=replayLog.seed;
  $("prev").onclick=()=>{cursor--;replayFrame();};$("forward").onclick=()=>{cursor++;replayFrame();};
  $("start").onclick=()=>{cursor=0;replayFrame();};
  $("load").onclick=()=>{try{const imported=JSON.parse($("log").value);R.replay(imported);replayLog=imported;cursor=0;$("replayseed").textContent=imported.seed;$("error").textContent="牌谱有效，已回到开局。";replayFrame();}catch(err){$("error").textContent="无法重放："+err.message;}};
  replayFrame();
}
const memoryNames={mine:["我","我的手牌"],played:["出","已出牌"],table:["桌","当前领牌"],stock:["储","下潮储备"],opponent:["对","确定对手持有"],possible:["?","可能在对手手中"]};
function showNotebook(frame,fromReplay){
  const memo=pilot.notebook(R.observe(frame,0));
  const line=memo.count===0?"领航员本潮手牌已出尽。":memo.possible
    ?"领航员手里有 "+memo.count+" 张，可能是标记「?」的 "+memo.possible+" 张中的任意组合。"
    :"公开牌史和你的手牌已能确定领航员的 "+memo.count+" 张手牌。";
  const rows=R.suits.map((label,i)=>{
    const cells=memo.cards.slice(i*8,i*8+8).map((kind,idx)=>{
      const [symbol,description]=memoryNames[kind];
      return '<span class="memo-cell mem-'+kind+'" data-kind="'+kind+'" aria-label="'+label+(idx+1)+'，'+description+'"><b>'+(idx+1)+'</b><small>'+symbol+'</small></span>';
    }).join("");
    return '<div class="memo-row"><b>'+label+'</b>'+cells+'</div>';
  }).join("");
  const used=new Set(memo.cards);
  const legend=Object.entries(memoryNames).filter(([kind])=>used.has(kind)).map(([kind,[symbol,label]])=>'<span><b class="mem-'+kind+'">'+symbol+'</b> '+label+'</span>').join("");
  const voids=memo.voids.map(([st,n])=>"第 "+n+" 墩未跟「"+R.suits[st]+"」").join("、");
  dialog("记牌簿",'<h3>'+title(frame.tide)+' · 对方持牌推断</h3><p id="memo-summary">'+line+'</p><div class="memo-grid">'+rows+'</div><div class="memo-legend">'+legend+'</div><p id="memo-evidence">'+(voids?"本潮缺门证据："+voids+'。':"本潮尚未观察到领航员缺门。")+'</p><button id="memo-back" class="primary">'+(fromReplay?"返回这一步":"返回牌桌")+'</button>');
  $("memo-back").onclick=()=>{if(fromReplay)openReport(replayLog,cursor);else $("dialog").close();};
}
$("memory").onclick=()=>showNotebook(s,false);
$("report").onclick=()=>openReport();
auto();render();

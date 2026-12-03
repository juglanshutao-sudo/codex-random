"use strict";
(() => {
  const {rules,ports,cases,read,trace,hypotheses,compareProbes} = Ferry;
  const play = document.querySelector("#play");
  const dialog = document.querySelector("#manual");
  const live = document.querySelector("#announcer");
  const storage = "ferry-of-sounds-1";
  const fresh = () => ({asked:[],chain:[],row:0,verdict:"",phase:"field",picks:["",""],notice:"",warning:false,location:"bench"});
  let book = {current:0,unlocked:0,leaves:cases.map(fresh)};
  try {
    const saved = JSON.parse(localStorage.getItem(storage));
    if (saved && Number.isInteger(saved.current) && saved.current>=0 && saved.current<3 &&
        Number.isInteger(saved.unlocked) && saved.unlocked>=saved.current && saved.unlocked<3 &&
        Array.isArray(saved.leaves) && saved.leaves.length===3 && saved.leaves.every((p,i) =>
          p && Array.isArray(p.asked) && p.asked.every(n=>[0,1,2].includes(n)) && Array.isArray(p.chain) &&
          p.chain.length<=2 && p.chain.every(id=>cases[i].cards.includes(id)) &&
          ["field","sealed","end"].includes(p.phase) && Array.isArray(p.picks) && p.picks.length===2)) book=saved;
  } catch {}
  // Older saves only kept the active leaf. A later unlocked port proves the
  // previous one was completed, even if the player subsequently reopened it.
  const archived = (leaf) => ({chain:[...leaf.chain], picks:[...leaf.picks]});
  function restoreArchives() {
    if (!Array.isArray(book.archives) || book.archives.length !== cases.length) {
      book.archives = book.leaves.map((leaf, i) => leaf.phase === "end" ? archived(leaf) :
        i < book.unlocked ? {chain:[], picks:[]} : null);
    }
  }
  restoreArchives();
  const chinese = ["一","二","三"];
  const escape = value => String(value).replace(/[<>&"']/g,m=>({"<":"&lt;",">":"&gt;","&":"&amp;","'":"&#39;",'"':"&quot;"}[m]));
  const phon = word => '<b class="phon">'+escape(word)+'</b>';
  const get = () => ({c:cases[book.current],p:book.leaves[book.current]});
  const records = (c,p) => c.base.concat(p.asked.map(n=>c.ask[n]));
  const feedback = p => p.notice ? '<p class="notice '+(p.warning?'warn':'')+'" id="message">'+escape(p.notice)+'</p>' : "";
  function tell(p,msg,warning=false,location="bench") {p.notice=msg;p.warning=warning;p.location=location;live.textContent=msg;}
  function render(focus) {
    const {c,p} = get();
    const tabs = ports.map((name,i) => '<button data-port="'+i+'" '+(i>book.unlocked?'disabled':'')+' '+(i===book.current?'aria-current="step"':'')+'>'+String(i+1).padStart(2,"0")+' <strong>'+name+'</strong>'+(book.archives[i]?' ✓':'')+'</button>').join('');
    play.innerHTML = '<nav class="route" aria-label="三站航程">'+tabs+'</nav><section class="title"><div><div class="strap">航次 '+chinese[book.current]+' <span>/</span> '+ports[c.target]+'方言</div><h2>'+c.name+'</h2><p>'+c.lead+'</p></div><span class="folio">FOLIO '+String(book.current+1).padStart(2,"0")+' / 03</span></section>'+
      (p.phase==="field"?field(c,p):p.phase==="sealed"?sealed(c,p):ending(c,p));
    const previous = book.archives[book.current];
    if (p.phase !== "end" && previous) {
      const details = document.createElement("details");
      details.className = "resultnote";
      const title = document.createElement("summary");
      title.textContent = "上次归档 · 本次重查单独记录";
      const record = document.createElement("p");
      record.textContent = previous.chain.length ?
        previous.chain.map(id => rules[id][0]).join(" → ") + "；封存词 " + previous.picks.join("、") :
        "旧版存档记有通关，未留下当时的推断。";
      details.append(title, record);
      play.querySelector(".title").after(details);
    }
    try {localStorage.setItem(storage,JSON.stringify(book));} catch {}
    if(focus) play.querySelector(focus)?.focus({preventScroll:true});
  }
  function probeDesk(c,p) {
    const heading = '<section class="probe" id="probe-desk"><h4>换序探词</h4>';
    if (p.chain.length !== 2) return heading + '<p>先选两张音变卡，再试哪一个祖词能让两种次序读出不同结果。</p><a href="#rule-cards">前往排列音变卡 ↓</a></section>';
    const all = compareProbes(c, p.chain);
    const index = [0,1,2].includes(p.probe) ? p.probe : 0;
    const step = [0,1,2].includes(p.probeStep) ? p.probeStep : 2;
    const probe = all[index];
    const order = [p.chain, [...p.chain].reverse()];
    const tabs = all.map((item, i) => '<button data-probe="'+i+'" aria-pressed="'+(i===index)+'">'+item.gloss+' '+phon(item.root.replaceAll(" ",""))+'</button>').join("");
    const row = (n, label) => '<tr><th scope="row">'+label+'</th>'+probe.paths.map((path,i) =>
      n > step ? '<td><small>尚未推到</small></td>' :
      '<td><small>'+(n ? rules[order[i][n-1]][0] : '同一祖词')+'</small>'+phon(path[n])+'</td>').join("")+'</tr>';
    const replay = step===2 ? "从祖录重放" : step===0 ? "推演第一步" : "推演第二步";
    const summary = !step ? '祖录相同。下一步分别应用各列排在第一位的卡。' :
      step===1 ? (probe.paths[0][1]===probe.paths[1][1] ? '第一步的读音相同。' : '第一步的读音已经不同。')+'再比较两列的末读。' :
      probe.splits ? '两种末读不同。询到目标岸的实录，就能检验这两个预测。' :
      '两种末读相同。这个词的岸音无法判定这两张卡的先后。';
    const hits = all.filter(item=>item.splits).length;
    let domain = "";
    if (step===2 && (p.phase==="end" || new Set(p.probesTried||[]).size===3)) {
      domain = '<p class="domain">本册三个可询祖词中，<strong>'+hits+' 个</strong>能区分这两种排列。';
      if (!hits && p.chain.includes("close") && p.chain.includes("burst")) domain += '词首卡只改 t → ts，词尾卡只改 m → n。两卡互不产生或消除对方需要的音位，任一先后都有相同末读。';
      domain += '</p>';
    }
    return heading+'<p>选一个可询祖词，同时推演你的排列与反序。这里只做预测，船工的实录另行询问。</p>'+
      '<div class="probe-tabs" role="group" aria-label="选择探词">'+tabs+'</div><table class="comparison"><caption>'+probe.gloss+'的两条派生</caption><thead><tr><th scope="col">步次</th><th scope="col">所选先后</th><th scope="col">对调先后</th></tr></thead><tbody>'+
      row(0,"祖录")+row(1,"第一步")+row(2,"第二步")+'</tbody></table><p class="probe-result">'+summary+'</p>'+domain+
      '<button class="probe-replay" id="probe-replay">'+replay+'</button></section>';
  }
  function field(c,p) {
    const rows=records(c,p);
    const row=rows[p.row]||rows[0];
    const head=ports.map((s,i)=>'<th class="'+(i===c.target?'target':'')+'">'+s+(i===c.target?' ◉':'')+'</th>').join('');
    const body=rows.map((r,i)=>'<tr class="'+(i===p.row?'active':'')+'"><th scope="row"><button data-row="'+i+'" aria-pressed="'+(i===p.row)+'">'+r[0]+'</button></th><td>'+r[1].split(' ').join('')+'</td>'+
      r.slice(2).map((s,n)=>'<td class="'+(n===c.target?'target':'')+'">'+s+'</td>').join('')+'</tr>').join('');
    const queries=c.ask.map((r,i)=>'<button class="query" '+(p.asked.includes(i)?'disabled':'')+' data-ask="'+i+'"><span>'+r[0]+'</span> '+phon(r[1].replaceAll(" ",""))+' <small>'+(p.asked.includes(i)?'已记':'＋')+'</small></button>').join('');
    const cards=c.cards.map(id=>{
      const [name,from,to,left,right,desc]=rules[id]; const n=p.chain.indexOf(id);
      return '<button class="card '+(n>=0?'chosen':'')+'" data-card="'+id+'" aria-pressed="'+(n>=0)+'"><span class="num">'+(n<0?'＋':n+1)+'</span><span><b>'+name+'</b><small>'+desc+'</small></span><code>'+from+' → '+to+' / '+left+'_'+right+'</code></button>';
    }).join('');
    const stages=trace(row[1],p.chain).map((s,i)=>'<span class="stage"><small>'+(i?rules[p.chain[i-1]][0]:'祖录')+'</small>'+phon(s.join(''))+'</span>').join('<i>→</i>');
    return '<div class="spread"><article class="sheet"><div class="sectionhead"><div class="kicker">FIELD LEDGER</div><h3>三岸见证词</h3></div><p class="muted">每册独立取样，邻岸只供本册对读。点词义查看推演。</p><table><thead><tr><th>词义</th><th>祖录</th>'+head+'</tr></thead><tbody>'+body+'</tbody></table>'+probeDesk(c,p)+'<div class="ask"><div class="kicker">ASK THE FERRYMAN</div><h3>向船工询词</h3><p class="muted">哪个祖词能检验先后？选词后抄入三地读音。</p><div class="queries">'+queries+'</div>'+(p.location==='ask'?feedback(p):'')+'</div></article>'+
    '<article class="bench" id="rule-cards"><div class="kicker">RULE WORKBENCH</div><h3>排列音变卡</h3><p>从三张里选两张，先点的先发生。再点可撤下。</p><div class="cards">'+cards+'</div><div class="test"><div class="trail-label">试推 · '+row[0]+' <span>实录 '+phon(row[c.target+2])+'</span></div><div class="trail">'+stages+(p.chain.length===2?'':'<i>→</i><span class="vacant">待选规则</span>')+'</div></div>'+(p.chain.length===2?'<a class="probe-link" href="#probe-desk">到探词台比较反序 ↑</a>':'')+
    '<fieldset><legend>现有证据能确定次序吗？</legend><div class="verdicts">'+["次序唯一","目前无法判断"].map((label,i)=>'<button data-verdict="'+i+'" aria-pressed="'+(p.verdict===String(i))+'">'+label+'</button>').join('')+'</div></fieldset>'+(p.location==='ask'?'':feedback(p))+'<button class="primary" id="examine">核对推断，打开封存词 <span>→</span></button></article></div>';
  }
  function sealed(c,p) {
    const words=c.seal.map((r,j)=>'<fieldset class="envelope"><legend>'+r[0]+' <small>祖录 '+r[1].split(" ").join("")+'</small></legend><p>预测'+ports[c.target]+'的读音</p><div class="choices">'+r[3].map((s,i)=>'<button data-pick="'+j+'-'+i+'" aria-pressed="'+(p.picks[j]===s)+'">'+phon(s)+'</button>').join('')+'</div></fieldset>').join('');
    return '<article class="fold"><div class="kicker">SEALED RECORDS</div><h3>封存词盲测</h3><p>船工另存了两枚词签。按你的次序「'+p.chain.map(id=>rules[id][0]).join(' → ')+'」推断两词。</p>'+words+feedback(p)+'<div class="actions"><button class="primary" id="stamp">开封比对 <span>→</span></button><button class="plain" id="back">返回调查台</button></div></article>';
  }
  function ending(c,p) {
    const last=book.current===2;
    const model=hypotheses(c,records(c,p));
    return '<article class="fold ending"><div class="kicker">'+(last?'VOYAGE COMPLETE':'RECORD VERIFIED')+'</div><h3>'+(last?'三渡归档':'本册归档')+'</h3><p>'+c.ending+'</p><p class="resultnote">证据相容的次序有 '+model.length+' 种 · 两枚封存词均读对</p>'+
      c.seal.map(r=>'<div class="answer"><strong>'+r[0]+'</strong> '+trace(r[1],p.chain).map(s=>phon(s.join(''))).join(' <span>→</span> ')+'</div>').join('')+
      probeDesk(c,p)+'<div class="actions">'+(last?'<button class="primary" id="again">重新启航 <span>↺</span></button>':'<button class="primary" id="next">前往'+ports[book.current+1]+' <span>→</span></button>')+'<button class="plain" id="retry">重查本册</button></div></article>';
  }
  function jump(destination) {
    book.current=destination; render();
    play.focus({preventScroll:true});play.scrollIntoView({block:"start"});
  }
  play.addEventListener("click",event=>{
    const btn=event.target.closest("button"); if(!btn||btn.disabled)return;
    const {p,c}=get(); const ds=btn.dataset; const rows=records(c,p);
    if(ds.port!==undefined){jump(Number(ds.port));return;}
    if(ds.probe!==undefined) {
      p.probe=Number(ds.probe);p.probeStep=2;
      p.probesTried=[...new Set([...(p.probesTried||[]),p.probe])];
      render('[data-probe="'+p.probe+'"]');
      live.textContent=play.querySelector(".probe-result").textContent;
      return;
    }
    if(btn.id==="probe-replay") {
      const oldStep=[0,1,2].includes(p.probeStep)?p.probeStep:2;
      p.probeStep=(oldStep+1)%3;
      render("#probe-replay");
      live.textContent=play.querySelector(".probe-result").textContent;
      return;
    }
    if(ds.row!==undefined){p.row=Number(ds.row);render('[data-row="'+ds.row+'"]');return;}
    if(ds.ask!==undefined){
      const q=Number(ds.ask); const before=hypotheses(c,rows).length;
      p.asked.push(q);p.row=rows.length;
      const after=hypotheses(c,records(c,p)).length;
      tell(p,c.ask[q][0]+'已抄入词簿。'+(after<before?'这条读音排除了 '+(before-after)+' 种排列。':'现存排列都能解释这个词。'),false,'ask');
      render('[data-row="'+p.row+'"]');return;
    }
    if(ds.card!==undefined){
      const id=ds.card;const pos=p.chain.indexOf(id);
      if(pos>=0)p.chain.splice(pos,1);else if(p.chain.length===2){tell(p,"两步已满。先点一张已选卡撤下，再换入新卡。",true);render('[data-card="'+id+'"]');return;}else p.chain.push(id);
      p.probeStep=2;p.probesTried=[];
      tell(p,"当前顺序："+(p.chain.map(k=>rules[k][0]).join(" → ")||"尚未选卡"));render('[data-card="'+id+'"]');return;
    }
    if(ds.verdict!==undefined){p.verdict=ds.verdict;tell(p,ds.verdict==="0"?"已记下：次序唯一。":"已记下：目前无法判断。");render('[data-verdict="'+ds.verdict+'"]');return;}
    if(btn.id==="examine"){
      const remain=hypotheses(c,rows);
      const miss=rows.findIndex(r=>read(r[1],p.chain)!==r[c.target+2]);
      let err="";
      if(p.chain.length!==2)err="请按先后选满两张不同的卡。";
      else if(miss!==-1){p.row=miss;err="「"+rows[miss][0]+"」给出了反例：你的末读是 "+read(rows[miss][1],p.chain)+"，目标岸实录是 "+rows[miss][c.target+2]+"。";}
      else if(!p.asked.length)err="还缺一条新见证。向船工询一个祖词来检验顺序。";
      else if(remain.length>1 && c.ask.some(r=>new Set(remain.map(s=>read(r[1],s))).size>1))err="船工还有能区分排列的词。找一个让两张卡先后相接的祖词。";
      else if(p.verdict==="")err="请选择现有证据能否确定次序。";
      else if((p.verdict==="0")!==(remain.length===1))err=remain.length===1?"已有反例排除了其余排列。再看新抄入的岸音。":"另一种排列也能解释所有见证。试试把两张卡对调。";
      if(err){tell(p,err,true);render("#examine");return;}
      p.phase="sealed";tell(p,"推断成立。现在请独立预测封存词。");jump(book.current);return;
    }
    if(ds.pick!==undefined){const [j,i]=ds.pick.split("-").map(Number);p.picks[j]=c.seal[j][3][i];p.notice="";render('[data-pick="'+ds.pick+'"]');return;}
    if(btn.id==="back"){p.phase="field";p.notice="";jump(book.current);return;}
    if(btn.id==="stamp"){
      const wrong=c.seal.filter((r,i)=>r[2]!==p.picks[i]);
      if(wrong.length){tell(p,p.picks.includes("")?"两枚词签各需一个预测。":"「"+wrong.map(r=>r[0]).join("、")+"」的预测与封签不合。再按两步各推一次。",true);render("#stamp");return;}
      p.phase="end";p.probe=0;p.probeStep=2;book.archives[book.current]=archived(p);book.unlocked=Math.max(book.unlocked,Math.min(2,book.current+1));jump(book.current);return;
    }
    if(btn.id==="next"){jump(book.current+1);return;}
    if(btn.id==="retry"){book.leaves[book.current]=fresh();jump(book.current);return;}
    if(btn.id==="again"){book={current:0,unlocked:0,leaves:cases.map(fresh),archives:cases.map(()=>null)};jump(0);}
  });
  document.querySelector("#guide").onclick=()=>dialog.showModal();
  document.querySelector("#close-guide").onclick=()=>dialog.close();
  render();
})();

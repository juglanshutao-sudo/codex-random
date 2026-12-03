"use strict";
const E=Office, $=s=>document.querySelector(s), KEY="night-line.office.v2", OLD_KEY="night-line.office.v1";
let s, draft, legacy=null, preview=false, expand=false, msg="", persistence=true;
const yn=v=>v?"放行":"退回", pairText=n=>[yn(n>>1),yn(n&1)].join(" / ");
const fmt=n=>String(n).padStart(2,"0");
const idName=id=>E.rules[id][0];
const aliases=id=>s.groups.find(g=>g[0]===id).map(idName).join(" ≡ ");
const bits=m=>Array.from({length:6},(_,i)=>(m>>i)&1).join("");
function newDraft(){const [a,b]=E.openingPair(s);return {a,flip:Math.log2(a^b),p:[null,null],f:[null,null,null]};}
function parseDraft(d){
  const list=(x,n)=>Array.isArray(x)&&x.length===n&&x.every(y=>y===null||y===0||y===1);
  if(!d || !Number.isInteger(d.a)||d.a<0||d.a>63||!Number.isInteger(d.flip)||d.flip<0||d.flip>5||!list(d.p,2)||!list(d.f,3))throw Error("草稿损坏");
  if(!E.available(s,d.a,d.a^(1<<d.flip)))throw Error("草稿包含封存票");
  return {a:d.a,flip:d.flip,p:d.p,f:d.f};
}
try{
  let raw,old;
  try{raw=localStorage.getItem(KEY);old=localStorage.getItem(OLD_KEY);}catch{persistence=false;}
  if(old)try{legacy=E.legacyRecord(JSON.parse(old).game);}catch{/* An unreadable old archive cannot replace an active shift. */}
  if(raw){const data=JSON.parse(raw);s=E.restore(data.game);draft=parseDraft(data.draft);}
  else if(legacy){
    s=E.create(legacy.chapter,legacy.seed);draft=newDraft();persist();
    msg="旧版没有记录曾预览的票，已保留旧班记录并用相同种子另开新班。";
  }else{s=E.create(0,1996);draft=newDraft();if(old)msg="旧存档未通过校验，已恢复首班票台。";}
}catch{s=E.create(0,1996);draft=newDraft();msg="存档未通过校验，已恢复首班票台。";persist();}
if(!persistence)msg="浏览器未开放存储。本次值班可继续，关页后将结束。";
function persist(){try{localStorage.setItem(KEY,JSON.stringify({game:E.save(s),draft}));}catch{persistence=false;msg="本次进度仅保存在当前页面。";}}
function swap(ch,seed){s=E.create(ch,seed);draft=newDraft();preview=false;expand=false;msg="";persist();render();window.scrollTo(0,0);}
function ticket(mask,title,{mode="",stamp,flip=null}={}){
  const status=stamp===undefined?"":`<span class="stamp ${stamp?"ok":"bad"}">${yn(stamp)}</span>`;
  const tag=mode==="a"?"点孔改票":mode==="b"?"翻转 "+E.marks[flip]+" 孔":"";
  return `<div class="ticket ${mode?"edit":""}" aria-label="${title}，A 至 F 为 ${bits(mask)}"><div class="ticket-head"><span class="ticket-id">${title} · ${fmt(mask)}</span>${status}${tag?`<span class="ticket-tag">${tag}</span>`:""}</div><div class="holes">${Array.from(E.marks,(m,i)=>{
    const yes=Boolean(mask&(1<<i)),cl=`hole ${yes?"yes":""} ${flip===i?(mode?"changed":"changed-static"):""}`;
    const inner=`<span class="dot" aria-hidden="true"></span>${m}`;
    return mode?`<button class="${cl}" id="hole-${mode}-${i}" data-hole="${mode}" data-i="${i}" aria-label="${mode==="a"?"切换甲票":"选择两票相异孔"} ${m}，${yes?"有孔":"无孔"}" aria-pressed="${mode==="a"?yes:flip===i}">${inner}</button>`:`<span class="${cl}">${inner}</span>`;
  }).join("")}</div></div>`;
}
function picker(kind,i,value){
  return `<div class="predict" role="group" aria-label="${kind==="p"?"预测":"验票"} ${i+1}"><span>${kind==="p"?"预测"+["甲","乙"][i]:"我的判定"}</span>${[0,1].map(v=>`<button id="vote-${kind}-${i}-${v}" class="choice" data-vote="${kind}" data-i="${i}" data-v="${v}" aria-pressed="${v===value}">${yn(v)}</button>`).join("")}</div>`;
}
function stubs(){
  return `<section class="paper stubs"><div class="section-head"><h2>交班票根</h2><span class="folio">档案 / ${fmt(s.chapter+1)}–${fmt(s.seed%100)}</span></div><div class="ticket-row">${s.open.map((m,i)=>ticket(m,"存根 "+["甲","乙"][i],{stamp:i})).join("")}</div><div class="legend"><span class="yes"><i class="dot"></i>已打孔</span><span><i class="dot"></i>未打孔</span><span>孔位按上排 ABC、下排 DEF 读取</span></div></section>`;
}
function rules(){
  const alive=E.survivors(s);
  return `<aside class="slate rulefile"><div class="section-head"><h2>候选规程</h2><span class="chapter">第 ${fmt(s.chapter+1)} 班 · ${E.chapters[s.chapter][0]}</span></div><p class="sub">与交班票根相容的放行条件</p><ul class="rules">${s.groups.filter((_,i)=>expand||i<3||s.answers!==null).map((g,i)=>{
    const id=g[0],out=!alive.includes(id);
    return `<li class="${out?"out":""}"><span class="rule-no">${fmt(i+1)}</span><div><b>${idName(id)}</b> ${out?"<small>已排除</small>":""}<p>${E.rules[id][1]}</p>${g.slice(1).map(k=>`<p class="alias">≡ ${idName(k)} · ${E.rules[k][1]}</p>`).join("")}</div></li>`;
  }).join("")}</ul>${s.groups.length>3&&s.answers===null?`<button class="soft-dark" id="allrules">${expand?"收起规程":"展开全部 "+s.groups.length+" 组"}</button>`:""}
  ${s.choice && s.answers===null?`<p class="other">本班已签规程 · ${aliases(s.choice)}</p>`:""}</aside>`;
}
function signedAction(){
  return `<div class="sign-action"><button id="sign" class="soft">提前签发规程 →</button><span>签发将结束查询，随后独立判三张新票。</span></div>`;
}
function strategyNote(ids,a,b,remaining){
  const stat=E.strategy(ids,a,b,s.field);
  if(ids.length===1)return "只剩一组规程，可以直接签发。";
  if(stat.groups===1)return `这对票无法区分当前 ${ids.length} 组规程。翻窗仍会消耗一次额度。`;
  return `有 ${stat.groups} 种裁决组合。最难的分支还剩 ${stat.worst} 组${stat.depth?`，至少再查 ${stat.depth} 次`:"，一次就能区分"}。${stat.depth>remaining-1?"此方案可能超出余下额度。":""}`;
}
function experiment(){
  const remaining=s.budget-s.log.length;
  if(!remaining)return `<section class="paper experiment"><div class="section-head"><h2>查询额度已用尽</h2><span class="folio">验票窗已关</span></div><p class="guide">还剩 ${E.survivors(s).length} 组相容规程。可在下方复查裁决，再签发你认定的规程。</p><button id="sign-main" class="primary-btn">选择并签发 →</button></section>`;
  const a=draft.a,b=a^(1<<draft.flip);
  const branches=E.partition(E.survivors(s),a,b);
  return `<section class="paper experiment"><div class="section-head"><h2>单孔试验台</h2><span class="folio">查询 ${fmt(s.log.length+1)} / ${fmt(s.budget)}</span></div><p class="guide">点左票设置孔位，点右票选择唯一翻转的孔。先预测两次裁决，再翻窗查验。</p>
  <div class="ticket-row">${[a,b].map((m,i)=>`<div>${ticket(m,i?"试票乙":"试票甲",{mode:i?"b":"a",flip:i?draft.flip:null})}${picker("p",i,draft.p[i])}</div>`).join("")}</div>
  <div class="strategy"><strong>试验研判</strong><span>${strategyNote(E.survivors(s),a,b,remaining)}</span></div><div class="actions"><button id="submit" class="primary-btn">翻验票窗 →</button><button id="forecast" class="link-button" aria-expanded="${preview}">${preview?"收起":"查看"}预测分组</button></div>
  ${preview?`<div class="forecast"><h3>这对票能区分哪些规程？</h3><ul class="mini-list">${branches.map((group,j)=>group.length?`<li>${pairText(j)}　${group.map(aliases).join("、")}</li>`:"").join("")}</ul>${E.survivors(s).length>1?`<button id="suggest" class="soft">试排一对最稳的票</button>`:""}</div>`:""}<div id="err" class="alert" role="alert"></div>${signedAction()}</section>`;
}
function ledger(){
  return `<section class="paper ledger"><div class="section-head"><h2>裁决记录</h2><span class="folio">${fmt(s.log.length)} 笔</span></div>${!s.log.length?`<p class="sub">翻开验票窗后，票面、预测和被排除的规程将归档在此。</p>`:s.log.map((q,i)=>{
    const flip=Math.log2(q.a^q.b),before=s.groups.map(g=>g[0]).filter(id=>s.log.slice(0,i).every(r=>E.code(id,r.a,r.b)===r.actual));
    const best=E.optimal(before,s.field).pair, stat=E.strategy(before,q.a,q.b,s.field);
    const other=best && stat.depth> E.optimal(before,s.field).depth-1 ?
      `<p>可比较的另一试验：${fmt(best[0])} / ${fmt(best[1])}，翻转 ${E.marks[Math.log2(best[0]^best[1])]}。该对最坏还需 ${E.strategy(before,...best,s.field).depth} 次。</p>`:"";
    return `<details class="record" ${i===s.log.length-1?"open":""}><summary>第 ${i+1} 次 · 翻转 ${E.marks[flip]} 孔 · 排除 ${q.eliminated.length} 组</summary><p>你的预测　${pairText(q.prediction)}　｜　裁决　${pairText(q.actual)}</p><div class="ticket-row">${[q.a,q.b].map((m,k)=>ticket(m,k?"试票乙":"试票甲",{flip,stamp:k?(q.actual&1):(q.actual>>1)})).join("")}</div><p>保留　${before.filter(id=>!q.eliminated.includes(id)).map(aliases).join("、")}</p><p class="ledger-strategy">当时有 ${before.length} 组可选 · ${strategyNote(before,q.a,q.b,s.budget-i)}</p>${other}${q.eliminated.map(id=>`<p>排除　${aliases(id)} 应为「${pairText(E.code(id,q.a,q.b))}」</p>`).join("")}</details>`;
  }).join("")}</section>`;
}
function terminal(){
  const people=E.passengers(s);
  if(s.answers===null)return `<section class="paper final-panel"><div class="section-head"><h2>末班三客</h2><span class="folio">终局 / 判票</span></div><p class="guide">你签下了「${aliases(s.choice)}」。请为三位乘客逐张验票，三张均未在本局出现过。</p>
  <div class="final-tickets">${people.map((m,i)=>`<div class="passenger">${ticket(m,"客票 "+(i+1))}${picker("f",i,draft.f[i])}</div>`).join("")}</div><button class="primary-btn" id="finish">封存并交班 →</button><div id="err" class="alert" role="alert"></div></section>`;
  const v=E.verdict(s),count=v.correct.filter((x,i)=>x===s.answers[i]).length;
  return `<section class="paper result-banner"><div class="stage">交班回执 · ${v.win?"结案":"复核"}</div><h2>${v.win?"顺利交班":"需要复核"}</h2><p class="guide">今夜规程「${aliases(s.key)}」　·　客票判对 ${count} / 3</p><p>签发规程　${aliases(s.choice)}　${s.choice===s.key?"✓ 相符":"× 有反例"}</p><div class="final-tickets">${people.map((m,i)=>{
    const actual=v.correct[i],wrongRule=E.table[s.key][m]!==E.table[s.choice][m];
    return `<div class="passenger">${ticket(m,"客票 "+(i+1),{stamp:actual})}<div class="explain"><strong>${s.answers[i]===actual?"✓ 判对":"× 判错"} · 你判${yn(s.answers[i])}</strong><p>${E.rules[s.key][3](E.facts(m))}，故${yn(actual)}。</p>${wrongRule?`<p><b>签发反例</b> · ${idName(s.choice)}会判${yn(Number(E.table[s.choice][m]))}。</p>`:""}</div></div>`;
  }).join("")}</div><div class="actions"><button class="primary-btn" id="next">${s.chapter===5?"再开一班":"进入下一班"} →</button><button class="soft" id="replay">同种子重玩</button><button class="soft" id="newseed">换种子重玩</button></div></section>`;
}
function render(focus=""){
  const stage=s.answers!==null?"交班":s.choice?"末班":"查询";
  $("#board").innerHTML=`<div><small>班次</small><strong>${fmt(s.chapter+1)}</strong></div><div><small>余票额度</small><strong>${fmt(s.budget-s.log.length)}</strong></div><div><small>相容规程</small><strong>${fmt(E.survivors(s).length)}</strong></div>`;
  $("#layout").innerHTML=`<div class="desk"><div class="primary">${stubs()}${s.choice?terminal():experiment()}${ledger()}</div><div class="side">${rules()}</div></div><footer class="footer"><span>夜线票务　/　${stage}阶段</span><span>种子 ${s.seed}　·　${persistence?"本机自动存档":"仅本次有效"}</span>${legacy?'<button class="soft-dark" id="archive">查看旧班记录</button>':""}</footer>`;
  $("#notice").textContent=msg;if(focus)document.getElementById(focus)?.focus({preventScroll:true});
}
function error(text){const el=$("#err")||$("#notice");el.textContent=text;el.scrollIntoView({block:"nearest"});}
function modal(title,body){$("#dialog-title").textContent=title;$("#dialog-body").innerHTML=body;$("#dialog").showModal();}
function closeModal(){$("#dialog").close();}
function shiftDialog(){modal("切换班次",`<p>每个种子固定值班规程与票根。开班会替换本机当前进度。</p><form id="shiftform"><label class="label-line" for="chapter">班次</label><select id="chapter">${E.chapters.map((c,i)=>`<option value="${i}" ${i===s.chapter?"selected":""}>${fmt(i+1)} · ${c[0]}</option>`).join("")}</select><label class="label-line" for="seed">种子（0–999999）</label><input id="seed" inputmode="numeric" value="${s.seed}" autocomplete="off"><div class="alert" id="modal-error" role="alert"></div><div class="actions"><button class="primary-btn" type="submit">开启此班</button></div></form>`);}
function signDialog(){const ids=E.survivors(s);modal("签发今夜规程",`<p>已归档 ${s.log.length} 次试验。签发后关闭查询窗口，请亲自判完三张新客票。</p><form id="signform"><label for="rule" class="label-line">相容规程</label><select id="rule">${ids.map(id=>`<option value="${id}">${aliases(id)} · ${E.rules[id][1]}</option>`).join("")}</select><div class="actions"><button type="submit" class="primary-btn">盖章并接客 →</button></div></form>`);}
function help(){modal("值班手册",`<ol class="mini-list"><li><b>读票。</b>每票两排三席。实心圆表示已打孔，空心圆表示未打孔。放行票满足当班规程。</li><li><b>做单孔实验。</b>点甲票设置任意图案，点乙票指定一个翻转位。比较候选的预测，可以提前展开分组。</li><li><b>先猜再验。</b>分别选择两票将放行还是退回。每翻窗一次消耗一格额度。预测错仍可继续，正确裁决会淘汰冲突规程。</li><li><b>签发与接客。</b>选中真正的规程类，再把三张全新客票都判对，即可顺利交班。判断相同的别名已用 ≡ 合并。</li></ol><p>每班预留七张末班票。若改孔会翻出封存票，票台会保留原票并提示另选；翻窗和预测分组永远只读取试验票。每班额度等于可用单孔策略的最坏步数。查不到差异的实验也会消耗额度。可用 Tab 移动、空格或回车操作，Esc 关闭弹窗。</p>`);}
document.addEventListener("click",ev=>{
  const b=ev.target.closest("button");if(!b)return;
  if(msg && b.id!=="close"){msg="";$("#notice").textContent="";}
  if(b.dataset.hole){
    const i=Number(b.dataset.i), a=b.dataset.hole==="a"?draft.a^(1<<i):draft.a, flip=b.dataset.hole==="b"?i:draft.flip;
    if(!E.available(s,a,a^(1<<flip))){error("本次改孔会用到末班封存票。请试另一孔，当前票面与额度均已保留。");return;}
    draft.a=a;draft.flip=flip;draft.p=[null,null];persist();render(b.id);return;
  }
  if(b.dataset.vote){draft[b.dataset.vote][Number(b.dataset.i)]=Number(b.dataset.v);persist();render(b.id);return;}
  try{switch(b.id){
    case "close":closeModal();break;
    case "archive":{
      const old=legacy,ver=old.answers?E.verdict(old):null;
      modal("旧班记录",`<p>旧版班次 ${old.chapter+1} · 种子 ${old.seed}。新班使用封存票池。以下是升级前最后一次存档的可核对记录。</p><p>交班存根 ${old.open.map(fmt).join(" / ")}，查询 ${old.log.length} 次。</p>${old.log.map(q=>`<p>试票 ${fmt(q.a)} / ${fmt(q.b)} · 预测 ${pairText(q.prediction)} · 裁决 ${pairText(q.actual)}</p>`).join("")}<p>签发：${old.choice?idName(old.choice):"尚未签发"}</p>${ver?`<p>旧回执：${ver.win?"顺利交班":"需要复核"}</p>${ver.people.map((m,i)=>`<p>客票 ${fmt(m)} · 旧判 ${yn(old.answers[i])} · 裁决 ${yn(ver.correct[i])}</p>`).join("")}`:""}`);break;
    }
    case "help":help();break;
    case "shifts":shiftDialog();break;
    case "allrules":expand=!expand;render("allrules");break;
    case "sign":case "sign-main":signDialog();break;
    case "suggest":{
      const pair=E.optimal(E.survivors(s),s.field).pair;
      if(pair){draft.a=pair[0];draft.flip=Math.log2(pair[0]^pair[1]);draft.p=[null,null];persist();render("suggest");}
      break;
    }
    case "forecast":preview=!preview;render("forecast");break;
    case "submit":
      if(draft.p.includes(null))throw Error("请先为甲、乙两张试票都选择放行或退回。");
      E.query(s,draft.a,draft.a^(1<<draft.flip),draft.p[0]*2+draft.p[1]);
      draft.p=[null,null];preview=false;persist();render();$(".ledger").scrollIntoView({block:"nearest"});break;
    case "finish":
      E.finish(s,draft.f);persist();render();$(".result-banner").scrollIntoView({block:"start"});break;
    case "next":swap((s.chapter+1)%6,s.seed);break;
    case "replay":swap(s.chapter,s.seed);break;
    case "newseed":swap(s.chapter,(s.seed+1+Math.floor(Math.random()*999999))%1000000);break;
  }}catch(e){error(e.message);}
});
document.addEventListener("submit",ev=>{
  ev.preventDefault();
  if(ev.target.id==="shiftform"){
    const seed=$("#seed").value.trim();
    if(!/^(0|[1-9][0-9]{0,5})$/.test(seed)){$("#modal-error").textContent="请输入 0–999999 的整数，不含空格或前导零。";return;}
    const ch=Number($("#chapter").value);closeModal();swap(ch,Number(seed));
  }
  if(ev.target.id==="signform"){E.sign(s,$("#rule").value);closeModal();persist();render();$(".final-panel").scrollIntoView({block:"nearest"});}
});
render();

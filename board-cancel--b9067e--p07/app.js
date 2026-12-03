"use strict";
const {fresh, replay, settle, teams, points, checkSide} = Score;
const key = "board-cancel.tournament.v1";
const $ = selector => document.querySelector(selector);
const labels = {hole:"洞内",board:"板上",zero:"无分"};
const blank = () => ({A:[], B:[]});
const initial = () => ({game:fresh(), names:["橙队","蓝队"], draft:blank(), edit:null});
const html = value => String(value).replace(/[&<>"']/g, ch => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[ch]));
const copy = value => JSON.parse(JSON.stringify(value));
const number = index => String(index).padStart(2,"0");
let state = initial(), saved = null, broken = false, durable = true, noticeTimer;
function checkState(s, verifyAudit = false) {
  if (!s || !Array.isArray(s.names) || s.names.length !== 2 ||
    !s.names.every(n => typeof n === "string" && n.trim() && n.length <= 32)) throw Error("队名无效");
  if (!s.game || !Array.isArray(s.game.rounds) || s.game.rounds.length > 10000) throw Error("比赛记录无效或过大");
  const verdict = replay(s.game);
  if (verifyAudit) Audit.validateAudit(s.game);
  for (const team of teams) checkSide(s.draft?.[team],false);
  if (s.edit !== null) {
    if (!s.edit || !Number.isSafeInteger(s.edit.index) || s.edit.index < 0 || s.edit.index >= s.game.rounds.length || !verdict.rows[s.edit.index].active)
      throw Error("改判编号无效");
    for (const team of teams) checkSide(s.edit.bags?.[team],false);
  }
  return s;
}
try {
  saved = localStorage.getItem(key);
  if (saved !== null) {
    try { state = checkState(JSON.parse(saved),true); }
    catch { broken = true; }
  }
} catch { durable = false; }
const teamName = team => state.names[team === "A" ? 0 : 1];
const teamText = team => team + " · " + teamName(team);
const teamHtml = team => html(teamText(team));
function notify(text) {
  $("#feedback").textContent = text;
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => { $("#feedback").textContent = ""; },4500);
}
function change(next, replaceBroken = false) {
  checkState(next);
  if (broken && !replaceBroken) { notify("本机记录损坏，请在比赛管理中导出原件并恢复。"); return false; }
  if (durable) {
    try {
      if (localStorage.getItem(key) !== saved) {
        notify("另一页面已修改比赛。请刷新读取其记录。");
        return false;
      }
      const text = JSON.stringify(next);
      localStorage.setItem(key,text);
      saved = text;
    } catch { durable = false; }
  }
  broken = false;
  state = next;
  render();
  if (!durable) notify("浏览器未能保存。请从比赛管理导出备份。");
  return true;
}
function dialog(title, body) {
  $("#modal-title").textContent = title;
  $("#modal-body").innerHTML = body;
  if (!$("#modal").open) $("#modal").showModal();
  $("#modal .close").focus();
}
function close() { $("#modal").close(); }
const primary = (action,text,extra="") => '<button class="primary" data-action="'+action+'" '+extra+'>'+text+'</button>';
const secondary = (action,text,extra="") => '<button class="secondary" data-action="'+action+'" '+extra+'>'+text+'</button>';
function net(result) {
  const [a,b] = result.award;
  return a ? teamHtml("A")+" +"+a : b ? teamHtml("B")+" +"+b : "平回合 · 各得 0";
}
function raw(bags) { return bags.reduce((sum,b) => sum+points[b],0); }
const bagsNow = () => state.edit ? state.edit.bags : state.draft;
function teamCard(team,bags) {
  const index = teams.indexOf(team);
  const slots = Array.from({length:4},(_,i) => {
    const label = bags[i] ? labels[bags[i]] : "待记";
    return '<button class="slot '+(bags[i]?"filled":"")+'" data-action="slot" data-team="'+team+'" data-i="'+i+'" aria-label="'+team+' 队第 '+(i+1)+' 袋 '+label+'" '+(!bags[i]?"disabled":"")+'><b>'+number(i+1)+'</b>'+label+'</button>';
  }).join("");
  const choices = Object.entries(labels).map(([value,label]) => '<button class="pick" data-action="pick" data-team="'+team+'" data-value="'+value+'" aria-label="'+team+' 队记'+label+'" '+(bags.length===4?"disabled":"")+'>'+label+' <small>+'+points[value]+'</small></button>').join("");
  return '<div class="bag-card team-'+team.toLowerCase()+'"><div class="bag-head"><b><span class="team-key team-'+team+'">'+team+'</span>'+html(state.names[index])+'</b><span class="raw">原始分 <b>'+raw(bags)+'</b></span></div><div class="slots">'+slots+'</div><div class="choices">'+choices+'</div></div>';
}
function render() {
  const game = replay(state.game), rounds = state.game.rounds, edit = state.edit;
  const focus = document.activeElement?.dataset;
  $("#save-state").textContent = broken ? "本机记录损坏" : durable ? "本机自动保存" : "仅临时保存";
  for (const [i,t] of teams.entries()) {
    $("#name-"+t.toLowerCase()).textContent = teamText(t);
    $("#total-"+t.toLowerCase()).textContent = game.total[i];
  }
  $("#match-status").textContent = game.winner ? "已完赛 · "+teamText(game.winner)+" 获胜" : "进行中 · 第 "+(rounds.length+1)+" 回合";
  $("#phase").textContent = edit ? "FRAME REVIEW" : game.winner ? "FINAL" : "FRAME "+number(rounds.length+1);
  $("#editor-heading").textContent = edit ? "改判第 "+(edit.index+1)+" 回合" : game.winner ? "比赛结束" : "回合落袋";
  const opener = edit ? game.rows[edit.index].opener : game.next;
  $("#opening").textContent = opener ? opener+" 队开投" : "终局";
  if (game.winner && !edit) {
    $("#entry").innerHTML = '<div class="finished"><h3>'+teamHtml(game.winner)+' 获胜</h3><p>第 '+game.end+' 回合封存，终场 '+game.total.join(' ∶ ')+'。</p><p>点选封存记录可核对八袋并改判。</p></div>';
  } else {
    const bags = bagsNow(), count = bags.A.length + bags.B.length;
    const ready = count===8, preview = ready ? settle(bags,opener || state.game.first) : null;
    const summary = ready ? '双方各抵消 <b>'+preview.cancelled+'</b> 分　'+net(preview) : '还需记录 <b>'+(8-count)+'</b> 袋';
    $("#entry").innerHTML = '<p class="entry-note">八袋投完后按最终落位登记。点已记袋签可更改。</p>'+
      teams.map(t => teamCard(t,bags[t])).join("")+'<div class="summary" aria-live="polite">'+summary+'</div><div class="section-foot">'+
      (edit?'<button class="minimal" data-action="cancel-edit">取消改判</button>':'<span>已记 '+count+' / 8 袋</span>')+
      primary('review',edit?'核对改判 →':'核对本回合 →',ready && (!edit || !Audit.sameBags(bags,rounds[edit.index]))?'':'disabled')+'</div>';
  }
  $("#round-count").textContent = String(rounds.length);
  $("#history").innerHTML = rounds.length ? game.rows.map((r,i) => '<button class="record" data-action="record" data-i="'+i+'"><span class="round-head"><b>第 '+number(i+1)+' 回合</b><small>'+(!r.active?'终局后暂停':i+1===game.end?'终局':r.opener+' 队开投')+'　›</small></span><span class="row"><span class="net">'+(r.active?net(r):'未计入比赛')+'</span><small>'+(r.active?'累计 '+r.total.join(' ∶ '):'')+'</small></span>'+(rounds[i].edits?'<small>已改判 '+rounds[i].edits+' 次</small>':'')+'</button>').reverse().join("") : '<p class="empty"><b>等待第一回合</b>核对并封存后，这里会保留双方的八袋凭据。</p>';
  if (focus?.action && !$("#modal").open) {
    const selector = Object.entries(focus).filter(([k])=>["action","team","value","i"].includes(k)).map(([k,v])=>'[data-'+k+'="'+CSS.escape(v)+'"]').join("");
    const same = document.querySelector(selector);
    if (same && !same.disabled) same.focus({preventScroll:true});
    else if (focus.action==="pick") {
      const next = document.querySelector('.pick:not(:disabled),[data-action=review]:not(:disabled)');
      next?.focus({preventScroll:true});
    }
  }
}
function ticket(record) {
  return teams.map(team => '<div class="ticket"><div class="row"><b>'+teamHtml(team)+'</b><b>'+raw(record[team])+' 分</b></div><small>'+record[team].map(v=>labels[v]).join('　/　')+'</small></div>').join("");
}
function proposed() {
  const next = copy(state);
  const bags = copy(bagsNow());
  if (state.edit) {
    const i = state.edit.index;
    next.game = Audit.applyDecision(next.game,Audit.decision(next.game,i,bags));
    next.edit = null;
  } else { next.game.rounds.push(bags); next.draft = blank(); }
  return next;
}
function verdict(game) { return game.total.join(" ∶ ")+" · "+(game.winner?teamHtml(game.winner)+" 在第 "+game.end+" 回合获胜":teamHtml(game.next)+" 下回合开投"); }
function bagChanges(receipt) {
  return teams.flatMap(t => receipt.before[t].flatMap((value, i) => value===receipt.after[t][i]
    ? [] : [t+" 队第 "+(i+1)+" 袋　"+labels[value]+" → "+labels[receipt.after[t][i]]]));
}
function scorePair(value) { return value.join(" ∶ "); }
function frameChanges(effect) {
  const {before, after}=effect, items=[];
  const formatters = {
    status:v=>({parked:"暂停",active:"计分",final:"终局"}[v]),
    opener:v=>v+" 队", raw:scorePair, award:scorePair, total:scorePair, next:v=>v===null?"完赛":v+" 队"
  };
  const fields={status:"状态",opener:"开投",raw:"原始分",award:"实得",total:"累计",next:"随后开投"};
  for (const k of Object.keys(fields)) {
    if (JSON.stringify(before[k])===JSON.stringify(after[k])) continue;
    const fmt=v=>v===undefined?"—":formatters[k](v);
    items.push(fields[k]+" "+fmt(before[k])+" → "+fmt(after[k]));
  }
  return items;
}
function bagComparison(receipt) {
  const rows=teams.flatMap(t=>receipt.before[t].map((value,i)=>
    '<tr><th scope="row">'+t+' · '+(i+1)+'</th><td>'+labels[value]+'</td><td>'+
    (value===receipt.after[t][i]?labels[value]:'<b>'+labels[receipt.after[t][i]]+'</b>')+'</td></tr>')).join("");
  return '<details class="all-bags"><summary>对照全部八袋</summary><table><thead><tr><th>队 · 袋号</th><th>原判</th><th>改判后</th></tr></thead><tbody>'+rows+'</tbody></table></details>';
}
function receiptBody(receipt) {
  const effects = receipt.effects.map(e=>'<div class="impact"><b>第 '+e.round+' 回合</b><span>'+frameChanges(e).map(field=>'<span class="impact-field">'+field+'</span>').join('')+'</span></div>').join("");
  return '<section class="revision"><h3>逐袋改判</h3><div class="bag-change">'+bagChanges(receipt).join("<br>")+
    '</div><h3>整场重算</h3><p>原判 '+verdict(receipt.from)+'<br>改判后 '+verdict(receipt.to)+
    '</p><h3>受影响的回合</h3>'+(effects || '<p>两队原始分与开投权均相同。</p>')+bagComparison(receipt)+'</section>';
}
function auditList(index) {
  const entries=(state.game.audit || []).map((receipt,i)=>({receipt,i})).filter(e=>e.receipt.round===index+1);
  const missing=(state.game.rounds[index].edits||0)-entries.length;
  if(!entries.length && !missing)return "";
  const legacy=missing?'<p class="legacy">旧版记录有 '+missing+' 次改判，原袋位与影响未随备份保存。</p>':"";
  return '<section class="revision-list"><h3>改判凭据</h3>'+legacy+entries.map(({receipt,i})=>
    '<details><summary>第 '+(i+1)+' 笔 · '+bagChanges(receipt).join("、")+'</summary>'+receiptBody(receipt)+'</details>').join("")+'</section>';
}
function recordDetail(i) {
  const game = replay(state.game), r = game.rows[i];
  const text = r.active ? '<p>本回合 '+teamHtml(r.opener)+' 开投。双方各抵消 '+r.cancelled+' 分，'+net(r)+'。</p><p>累计 '+r.total.join(' ∶ ')+' · '+(i+1===game.end?'终局':teamHtml(r.next)+' 下回合开投')+'</p>'
    : '<p>第 '+game.end+' 回合已完赛。本回合凭据暂停计分，若改判使比赛延长，将自动重算。</p>';
  const edit = !r.active ? "" : state.edit && state.edit.index!==i ? '<p>请先完成或取消当前改判。</p>' : secondary('edit','改判此回合','data-i="'+i+'"');
  dialog("第 "+(i+1)+" 回合凭据",ticket(state.game.rounds[i])+text+'<div class="actions">'+edit+'</div>'+auditList(i));
}
function download(text, filename="cornhole-scorebook.json", type="application/json") {
  const url = URL.createObjectURL(new Blob([text],{type}));
  const a=document.createElement("a"); a.href=url; a.download=filename; a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function historyByRound() {
  const history=new Map();
  for (const [i,receipt] of (state.game.audit || []).entries()) {
    if(!history.has(receipt.round))history.set(receipt.round,[]);
    history.get(receipt.round).push({receipt,i});
  }
  return history;
}
function timeline() {
  const records=state.game.audit || [], byRound=historyByRound();
  const unknown=state.game.rounds.reduce((sum,r,i)=>sum+(r.edits || 0)-(byRound.get(i+1)?.length || 0),0);
  const entries=records.map((r,i)=>'<details><summary>第 '+(i+1)+' 笔 · 第 '+r.round+' 回合　'+bagChanges(r).length+
    ' 袋改判</summary><p>当时已封存 '+r.sealed+' 回合，首回合 '+r.first+' 队开投。</p>'+receiptBody(r)+'</details>').join("");
  dialog("改判流水",'<p>按裁决的先后顺序排列。每笔保留作出裁决时的赛况。</p>'+
    '<div class="actions">'+primary("report","导出文字判分簿")+'</div>'+
    (unknown?'<p class="legacy">旧版另有 '+unknown+' 次改判缺少过程，详情见对应回合凭据。</p>':'')+
    '<section class="revision-list">'+(entries || '<p>当前还没有带逐袋凭据的改判。</p>')+'</section>');
}
function auditReport() {
  const game=replay(state.game), byRound=historyByRound(), receipts=state.game.audit || [];
  const scoreLine=r=>scorePair(r.total)+" · "+(r.winner?"第 "+r.end+" 回合 "+r.winner+" 队获胜":r.next+" 队下回合开投");
  const bagsLine=r=>teams.map(t=>t+" ["+r[t].map(x=>labels[x]).join("、")+"]").join("　");
  const lines=["投袋赛回合判分簿","当前队名　"+teams.map(t=>teamText(t)).join(" / "),
    "当前首回合开投队　"+state.game.first,"当前赛况　"+scoreLine(game),"","封存顺序"];
  state.game.rounds.forEach((round,i)=>{
    const events=byRound.get(i+1) || [], missing=(round.edits || 0)-events.length;
    lines.push("第 "+(i+1)+" 回合 · "+(game.rows[i].active?"已计分":"终局后暂停"));
    if (missing) lines.push("旧版已改判 "+missing+" 次，缺少旧袋位及裁决顺序。");
    const earliest=events.length?events[0].receipt.before:round;
    lines.push((missing?"最早可还原袋位　":"原始封存袋位　")+bagsLine(earliest));
    if (events.length) lines.push("现判袋位　"+bagsLine(round));
    const result=game.rows[i];
    if(result.active)lines.push("本轮 "+result.opener+" 队开投，原始分 "+scorePair(result.raw)+
      "，抵消 "+result.cancelled+"，实得 "+scorePair(result.award)+"，累计 "+scorePair(result.total));
  });
  lines.push("","改判流水（按裁决顺序）");
  if(!receipts.length)lines.push("无可重放的改判凭据。");
  receipts.forEach((r,i)=>{
    lines.push("","第 "+(i+1)+" 笔 · 改判第 "+r.round+" 回合（当时已封存 "+r.sealed+" 回合，首投 "+r.first+"）",
      "原袋位　"+bagsLine(r.before), "新袋位　"+bagsLine(r.after), ...bagChanges(r),
      "原判　"+scoreLine(r.from),"改判后　"+scoreLine(r.to));
    for(const e of r.effects)lines.push("第 "+e.round+" 回合　"+frameChanges(e).join("，"));
    if(!r.effects.length)lines.push("逐袋见证已变更，回合得分与开投权相同。");
  });
  if(state.edit || state.draft.A.length+state.draft.B.length)lines.push("","尚有未封存草稿，未计入上述比分。");
  return lines.join("\n")+"\n";
}
function manage() {
  dialog("比赛管理",'<div class="actions">'+secondary("settings","队名与首投队")+secondary("timeline","改判流水与导出")+secondary("export","导出比赛备份")+secondary("import","导入比赛备份")+secondary("new","开始新比赛")+'</div><p>备份包含封存回合、暂停回合及正在登记的袋位。</p>');
}
function settings(isNew) {
  const names = isNew?initial().names:state.names, first = isNew?"A":state.game.first;
  dialog(isNew?"开始新比赛":"队名与首投队",'<form id="settings" class="form">'+
    teams.map((t,i)=>'<label>'+t+' 队名称<input name="'+t+'" value="'+html(names[i])+'" maxlength="32" required></label>').join("")+
    '<label>第一回合开投队<select name="first">'+teams.map(t=>'<option value="'+t+'" '+(first===t?"selected":"")+'>'+t+' 队</option>').join("")+'</select></label>'+
    (isNew?'<p>开始后将替换本机比赛记录。如需保留，请先导出备份。</p>':'<p>变更首投队会重算开投顺序。</p>')+
    '<button class="primary">'+(isNew?"确认开始新比赛":"保存设置")+'</button></form>');
  $("#settings").onsubmit = e => {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    const next = isNew ? initial() : copy(state);
    next.names = teams.map(t=>data.get(t).trim()); next.game.first=data.get("first");
    if(!next.names.every(Boolean)){notify("请输入双方队名");return;}
    if(change(next,isNew)) {close();notify("比赛设置已保存");}
  };
}
let imported = null;
$("#import-file").onchange = async e => {
  const file = e.target.files[0]; e.target.value="";
  if(!file)return;
  try {
    if(file.size>4*1024*1024)throw Error("备份超过 4 MB");
    imported=checkState(JSON.parse(await file.text()),true);
    const result=replay(imported.game);
    dialog("恢复比赛备份",'<p>将替换本机记录。备份双方为 '+html(imported.names.join(" / "))+'，共 '+imported.game.rounds.length+' 回合，比分 '+result.total.join(' ∶ ')+'。</p><div class="actions">'+primary('restore','确认恢复')+secondary('manage','返回管理')+'</div>');
  } catch(error){imported=null;dialog("无法导入备份",'<p>'+html(error.message)+'</p>'+secondary('manage','返回管理'));}
};
document.addEventListener("click",event=>{
  const btn=event.target.closest("button[data-action]");
  if(!btn || btn.disabled)return;
  const {action,team,value}=btn.dataset, i=Number(btn.dataset.i);
  const next=copy(state), bags=next.edit?next.edit.bags:next.draft;
  if(action==="close"){close();return;}
  if(action==="pick"){if(bags[team].length<4)bags[team].push(value);change(next);return;}
  if(action==="slot"){
    dialog(teamText(team)+" · 第 "+(i+1)+" 袋",'<p>当前落位为 '+labels[bags[team][i]]+'。选择最终判定。</p><div class="actions">'+Object.entries(labels).map(([v,t])=>secondary("replace",t+"　+"+points[v],'data-team="'+team+'" data-i="'+i+'" data-value="'+v+'"')).join("")+secondary("clear-slot","移除此袋",'data-team="'+team+'" data-i="'+i+'"')+'</div>');
    return;
  }
  if(action==="replace"||action==="clear-slot"){
    if(action==="replace") bags[team][i]=value; else bags[team].splice(i,1);
    if(change(next))close();return;
  }
  if(action==="review"){
    const candidate=proposed(), game=replay(candidate.game), index=state.edit?.index??candidate.game.rounds.length-1;
    const r=game.rows[index];
    const impact=state.edit?receiptBody(candidate.game.audit.at(-1)):'<p>'+verdict(game)+'</p>';
    const held=game.rows.filter(item=>!item.active).length;
    const witness=ticket(bagsNow())+'<p>双方各抵消 '+r.cancelled+' 分。'+net(r)+'。</p>';
    const body=state.edit ? impact : witness+impact;
    dialog(state.edit?"核对第 "+(index+1)+" 回合改判":"清板前核对",body+(held?'<p>有 '+held+' 个终局后回合暂停计分。</p>':'')+'<div class="actions">'+primary('commit',state.edit?'确认改判并重算':'确认封存回合')+secondary('close','返回袋位')+'</div>');return;
  }
  if(action==="commit"){
    const wasEdit=!!state.edit;
    if(change(proposed())){close();$("#editor-heading").focus({preventScroll:true});notify(wasEdit?"已改判，比分和开投权已重算":"已封存，可以清板");}
    return;
  }
  if(action==="record"){recordDetail(i);return;}
  if(action==="edit"){
    if(!next.edit)next.edit={index:i,bags:{A:[...next.game.rounds[i].A],B:[...next.game.rounds[i].B]}};
    if(change(next)){close();$("#editor-heading").focus();}return;
  }
  if(action==="cancel-edit"){next.edit=null;if(change(next))notify("已取消改判");return;}
  if(action==="rules"){dialog("计分规则",'<p>每队四袋。八袋落定，请双方判定最终袋位，再登记、封存和清板。</p><div class="ticket">洞内　3 分，包括被其他袋撞入洞内</div><div class="ticket">板上　1 分，最终有效留在板面</div><div class="ticket">无分　0 分，落地或经裁判认定无效</div><h3>回合抵消</h3><p>双方原始分相抵，只给较高方加差值。得分队下回合开投，平回合沿用原开投队。</p><h3>比赛结束</h3><p>完整回合结束后，先达到或超过 21 分的队伍获胜。</p>');return;}
  if(action==="timeline"){timeline();return;}
  if(action==="report"){download(auditReport(),"cornhole-decisions.txt","text/plain;charset=utf-8");return;}
  if(action==="manage"){manage();return;}
  if(action==="settings"||action==="new"){settings(action==="new");return;}
  if(action==="export"){download(broken?saved:JSON.stringify(state,null,2));return;}
  if(action==="import"){$("#import-file").click();return;}
  if(action==="restore"&&imported){if(change(imported,true)){imported=null;close();notify("比赛已恢复");}}
});
render();
if(broken)manage();

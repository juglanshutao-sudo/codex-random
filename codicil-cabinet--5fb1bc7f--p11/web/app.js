"use strict";
const $ = id => document.getElementById(id);
const tabs = ["物证桌", "补遗底稿", "结案书", "回放"];
const storePrefix = "nanpu.codicil.v1.";
let catalogue, c, save, st, active = 0, busy = false, replay = 0, hintShown = false;
let toastTimer, draft = {};
function toast(msg) {
  $("notice").textContent = msg;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { $("notice").textContent = ""; }, 5500);
}
function localGet(key) {
  try { return localStorage.getItem(storePrefix + key); }
  catch { return null; }
}
function localSet(key, value) {
  try { localStorage.setItem(storePrefix + key, value); }
  catch { toast("浏览器无法自动保存。可在卷宗管理中导出 JSON。"); }
}
function blank(id) { return {case: id, version: 1, events: []}; }
async function requestState(file) {
  const res = await fetch("/api/read", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(file)});
  const response = await res.json();
  if (!res.ok) throw new Error(response.error || "卷宗读取失败。");
  return response;
}
async function selectCase(id, incoming) {
  const next = catalogue.find(item => item.id === id);
  if (!next) throw new Error("无法识别案号。");
  let file = incoming;
  if (!file) {
    const old = localGet(id);
    if (old) {
      try { file = JSON.parse(old); }
      catch { throw new Error("本机卷宗无法读取。请用卷宗管理导入备份。"); }
    } else file = blank(id);
  }
  const state = await requestState(file);
  c = next; save = file; st = state; active = state.verdict ? 2 : 0;
  replay = file.events.length; hintShown = false;
  try { draft = JSON.parse(localGet(c.id + ".draft")) || {}; } catch { draft = {}; }
  if (incoming) { draft = {}; localSet(c.id + ".draft", "{}"); }
  localSet("current", id); localSet(id, JSON.stringify(save));
  $("casepick").value = id;
  render();
}
async function addEvent(event) {
  const file = {...save, events: [...save.events, event]};
  const state = await requestState(file);
  save = file; st = state;
  localSet(c.id, JSON.stringify(file)); replay = file.events.length;
  hintShown = event.kind === "hint";
  render();
}
async function safe(fn) {
  if (busy) return;
  busy = true; $("casepick").disabled = true;
  try { await fn(); } catch(e) { toast(e.message); }
  finally { busy = false; $("casepick").disabled = false; }
}
function modal(title, html) {
  $("dlgTitle").textContent = title; $("dlg").innerHTML = html;
  if (!$("dialog").open) $("dialog").showModal();
}
function ruleText(rule) {
  const [op, a, b] = rule.op;
  const clause = op === "give" ? "将" + c.items[a] + "交给" + c.people[b] : "交换" + c.items[a] + "与" + c.items[b] + "的持有人";
  return rule.if ? "若" + c.items[rule.if[0]] + "由" + c.people[rule.if[1]] + "持有，" + clause + "。" : clause + "。";
}
function histories() {
  return c.rounds.reduce(rs => rs.flatMap(r => [r + "A", r + "B"]), [""]);
}
function showHeader() {
  $("plate").innerHTML = '<div class="plate-text"><div class="plate-kicker"><b>案卷 ' + c.no + '</b>' + c.year + ' 年 · ' + c.place + '</div><h1 id="title">' + c.title + '</h1><p>' + c.intro + '</p><div class="plate-meta">' + c.level + '　/　' + c.rounds.length + ' 轮补遗　/　' + histories().length + ' 种底稿</div></div><figure><img src="/art/' + c.id + '.png" alt="' + c.object + '的卷宗物件插画"><figcaption>藏件 ' + c.no + '　' + c.object + '</figcaption></figure>';
  $("tabs").innerHTML = tabs.map((t, i) => '<button data-tab="' + i + '"' + (active === i ? ' aria-current="page"' : '') + '><small>0' + (i+1) + '</small>' + t + '</button>').join("");
}
function ledger(frame = st) {
  const stamps = Array.from({length:c.budget}, (_,i) => '<span aria-hidden="true" class="' + (i < frame.left ? '' : 'used') + '">' + (i < frame.left ? '印' : '·') + '</span>').join("");
  $("ledger").innerHTML = '<section class="ledgerbox primary"><div class="rowtitle"><h2>办案清册</h2><span class="stamp">' + (frame.verdict ? "已封卷" : "待核") + '</span></div><p>' + c.issue + '</p><div class="budget">' + stamps + '<b>余 ' + frame.left + ' / ' + c.budget + ' 印</b></div></section><section class="ledgerbox"><div class="rowtitle"><h3>起始归属</h3><span class="smallcap">原始遗嘱</span></div><ul class="list">' + c.items.map((item,i) => '<li><strong>' + item + '</strong><span>' + c.people[c.initial[i]] + '<small>' + c.roles[c.initial[i]] + '</small></span></li>').join("") + '</ul></section>';
}
function titleBlock(title, sub, action="") {
  return '<div class="workinghead"><div><h2>' + title + '</h2><p>' + sub + '</p></div>' + action + '</div>';
}
function clues() {
  let html = titleBlock("调取物证", "先对照补遗底稿，挑一件能区分两种推断的物证。", st.verdict ? "" : '<button data-action="hint" class="hint">书记员提示</button>');
  html += '<div class="mobilebudget">调查印章　余 ' + st.left + ' / ' + c.budget + ' 印</div>';
  if (hintShown) html += '<div class="note" role="status">' + st.transcript.at(-1) + '</div>';
  html += '<div class="cluegrid">' + c.clues.map((cl,i) => {
    const found = Object.hasOwn(st.reveals, String(i));
    return '<article class="clue ' + (found ? "open" : "") + '" id="receipt-' + i + '" tabindex="-1"><div class="smallcap">E–' + String(i+1).padStart(2,"0") + '　/　' + cl.medium + '</div><h3>' + cl.name + '</h3><p>' + cl.question + '</p><div class="cluefoot">' + (found ? '<span class="reading">记录 · ' + st.reveals[i] + '</span>' : '<span class="cost">耗 ' + cl.cost + ' 印</span><button data-open="' + i + '" ' + (st.verdict || st.left < cl.cost ? "disabled" : "") + ' aria-label="调取' + cl.name + '">' + (st.verdict ? "已封卷" : st.left < cl.cost ? "印章不足" : "调取物证") + '</button>') + '</div></article>';
  }).join("") + '</div>';
  return html;
}
function sheets() {
  return titleBlock("补遗底稿", "每轮只采用一条。按轮次执行，上一步的持有人进入下一步。") +
    c.rounds.map((rs,i) => '<section class="rules"><h3>第 ' + (i+1) + ' 轮</h3>' + rs.map((r,j) => '<p><b>' + "AB"[j] + '</b>' + ruleText(r) + '</p>').join("") + '</section>').join("") +
    '<section class="sheets"><h3>排除笔记</h3><p class="muted">点编号划去，再点可恢复。BA 表示先 B、后 A。</p><div class="chips">' + histories().map(r => '<button class="chip" data-mark="' + r + '" aria-pressed="' + st.crossed.includes(r) + '" ' + (st.verdict ? "disabled" : "") + '>' + r + '</button>').join("") + '</div></section>';
}
function selectOptions(values, selected) {
  return '<option value="">请选择</option>' + values.map(([v,txt]) => '<option value="' + v + '" ' + (String(selected) === String(v) ? "selected" : "") + '>' + txt + '</option>').join("");
}
function dossier() {
  const v = st.verdict;
  if (!v) {
    return titleBlock("填写结案书", "写下实际采用的底稿编号，并登记最终持有人。交卷后可查看逐轮经过。") +
      '<form id="judgment" class="verdict"><label>实际底稿编号<select required name="route">' + selectOptions(histories().map(r=>[r,r]), draft.route) + '</select></label>' +
      c.items.map((item,i) => '<label>' + item + '<select required name="o' + i + '">' + selectOptions(c.people.map((p,j)=>[j,p]),draft["o"+i]) + '</select></label>').join("") + '<button class="action">核对并封卷</button></form>';
  }
  const owners = v.owners.map((o,i) => c.items[i] + '：' + c.people[o]).join('、');
  return titleBlock(v.won ? "判决成立" : "判决驳回", v.won ? v.epilogue : "已公布原卷。对照下列交接记录，可定位推断从哪一轮开始偏离。") +
    '<section class="recap closeout"><h3>封卷记录</h3><p>登记底稿 <b>' + v.route + '</b>　原卷 <b>' + v.correctRoute + '</b></p><p>你的登记 · ' + owners + '</p>' +
    v.trace.map((row,i) => '<details class="details" open><summary>第 ' + (i+1) + ' 轮 · 底稿 ' + v.correctRoute[i] + ' · ' + (row.active ? '执行' : '条件落空') + '</summary><p>' + ruleText(c.rounds[i]["AB".indexOf(v.correctRoute[i])]) + '</p><p>' + row.after.map((p,j) => c.items[j] + '归' + c.people[p]).join('，') + '。</p></details>').join("") +
    '<button data-tab="3">查看调查回放</button> <button data-action="restart">重开本案</button></section>';
}
function replayWidget() {
  return titleBlock("调查回放", "沿记录逐步还原同一局面的印章、物证与排除笔记。") +
    '<section class="recap"><div class="replaysteps"><button data-step="-1" ' + (replay===0 ? "disabled":"") + '>上一步</button><span>第 ' + replay + ' / ' + save.events.length + ' 步</span><button data-step="1" ' + (replay===save.events.length ? "disabled":"") + '>下一步</button></div><div id="playframe" aria-live="polite">正在还原……</div></section>';
}
function render() {
  showHeader(); ledger();
  $("work").innerHTML = [clues,sheets,dossier,replayWidget][active]();
  if (active === 3) {
    const frame = $("playframe");
    requestState({...save, events: save.events.slice(0,replay)}).then(s => {
      if (!frame.isConnected) return;
      ledger(s);
      frame.innerHTML = '<h3>' + (s.transcript.at(-1) || "开卷 · 原始清册") + '</h3><p>余 ' + s.left + ' 印　已查 ' + Object.keys(s.reveals).length + ' 件</p><p>已排除：' + (s.crossed.join("、") || "无") + '</p><ul class="list">' +
        Object.entries(s.reveals).map(([i,result]) => '<li><span>' + c.clues[i].name + '</span><b>' + result + '</b></li>').join("") + '</ul>';
    }).catch(e => {frame.textContent = e.message;});
  }
}
function manual() {
  modal("办案手册", '<ol><li>先看右侧或页面下方的起始归属。在「补遗底稿」读每轮 A、B，两条中恰有一条被采用。</li><li>赠予改变一件物品的持有人。互换同时交换两件物品的持有人。同一人可以持有多件。条件按本轮开始时判断，落空则保留原状，底稿仍算采用。</li><li>回到「物证桌」，读清时点，花印章取得结果。比较各底稿的预测，自行在底稿页划去不符的历史。书记员提示免费并记入回放。</li><li>在「结案书」填实际底稿和三件遗物的归属。全部吻合才能结案。即使印章用尽，仍可提交推断。</li></ol><p>本机按案件分别保存。卷宗管理可以导出、导入和重开。</p>');
}
function files() {
  modal("卷宗管理", '<p>本机按案件自动保存。导出文件包含已执行的调查与封卷记录，可在其他浏览器继续或回放。</p><button data-action="export">导出本案 JSON</button><button data-action="import">导入卷宗</button><button data-action="restart">重开本案</button>');
}
function askRestart() {
  modal("重开本案", '<p>将清空《' + c.title + '》在此浏览器中的本局记录与未提交答案。可先在卷宗管理中导出。</p><button data-action="doRestart" class="action">确认重开</button><button data-action="cancel">返回</button>');
}
document.addEventListener("click", event => {
  const b = event.target.closest("button");
  if (!b || b.disabled || busy) return;
  if (b.id === "close") return $("dialog").close();
  if (b.id === "help") return manual();
  if (b.id === "files") return files();
  if ("tab" in b.dataset) {
    active = Number(b.dataset.tab); hintShown=false; render();
    document.querySelector('#tabs [aria-current="page"]').focus({preventScroll:true});
    return;
  }
  if ("open" in b.dataset) return safe(async () => {
    const i = Number(b.dataset.open);
    await addEvent({kind:"open",clue:i}); $("receipt-"+i).focus({preventScroll:true}); toast(c.clues[i].name + " · " + st.reveals[i]);
  });
  if ("mark" in b.dataset) return safe(async () => {
    await addEvent({kind:"mark",route:b.dataset.mark});
    document.querySelector('[data-mark="' + b.dataset.mark + '"]').focus({preventScroll:true});
  });
  if ("step" in b.dataset) {
    replay = Math.max(0,Math.min(save.events.length,replay+Number(b.dataset.step)));
    render();
    const next = document.querySelector('[data-step="' + b.dataset.step + '"]:not(:disabled)') || document.querySelector("[data-step]:not(:disabled)");
    next?.focus({preventScroll:true}); return;
  }
  switch(b.dataset.action) {
    case "hint": return safe(async () => {await addEvent({kind:"hint"}); document.querySelector('[data-action="hint"]').focus({preventScroll:true});});
    case "cancel": return $("dialog").close();
    case "restart": return askRestart();
    case "doRestart": return safe(async () => {await selectCase(c.id,blank(c.id)); $("dialog").close(); toast("已重新开卷。");});
    case "seal": return safe(async () => {
      await addEvent({kind:"verdict",route:draft.route,owners:c.items.map((_,i)=>Number(draft["o"+i]))});
      $("dialog").close();
    });
    case "export": {
      const url = URL.createObjectURL(new Blob([JSON.stringify(save,null,2)], {type:"application/json"}));
      const a = document.createElement("a"); a.href=url;a.download="codicil-"+c.id+".json";a.click();
      setTimeout(()=>URL.revokeObjectURL(url),1000);return;
    }
    case "import": return $("importer").click();
  }
});
$("work").addEventListener("change", event => {
  if (event.target.closest("#judgment")) {
    draft[event.target.name]=event.target.value;
    localSet(c.id+".draft",JSON.stringify(draft));
  }
});
$("work").addEventListener("submit", event => {
  event.preventDefault();
  draft=Object.fromEntries(new FormData(event.target));
  modal("确认封卷", '<p>底稿 <strong>' + draft.route + '</strong></p><ul>' + c.items.map((item,i)=>'<li>' + item + ' → ' + c.people[Number(draft["o"+i])] + '</li>').join("") + '</ul><p>封卷后将公布原卷并记录本次输赢。</p><button data-action="seal" class="action">签署判决</button><button data-action="cancel">继续核对</button>');
});
$("casepick").addEventListener("change", () => safe(async () => {
  try { await selectCase($("casepick").value); } catch(e) {if(c) $("casepick").value=c.id; throw e;}
}));
$("importer").addEventListener("change", () => safe(async () => {
  const f=$("importer").files[0]; $("importer").value="";
  if (!f) return;
  if (f.size>180000) throw new Error("卷宗超过 180 KB。");
  let data; try { data=JSON.parse(await f.text()); } catch {throw new Error("文件不是有效 JSON。");}
  const importedState = await requestState(data);
  const target = catalogue.find(o=>o.id===data.case);
  modal("导入已校验", '<p>将用文件中的记录覆盖《' + target.title + '》的本机存档，共 ' + importedState.transcript.length + ' 步。</p><button id="acceptImport" class="action">确认导入</button><button data-action="cancel">取消</button>');
  $("acceptImport").onclick=()=>safe(async()=>{await selectCase(target.id,data);$("dialog").close();toast("卷宗已导入。");});
}));
(async () => {
  try {
    catalogue=await (await fetch("/api/cases")).json();
    $("casepick").innerHTML=catalogue.map(o=>'<option value="'+o.id+'">'+o.no+' · '+o.title+'</option>').join("");
    const current=localGet("current");
    await selectCase(catalogue.some(o=>o.id===current)?current:catalogue[0].id);
  } catch(e) { $("work").textContent="开卷失败 · "+e.message; }
})();

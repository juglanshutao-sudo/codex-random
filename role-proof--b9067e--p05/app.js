"use strict";
const M = RoleProof;
const $ = selector => document.querySelector(selector);
const KEY = "role-proof.workbook.v1";
const escapeHTML = value => String(value).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let book = structuredClone(sampleBook);
let raw = null;
let localOk = true;
let selected;
let storageNote = "保存在此浏览器";
const dialog = $("#dialog");
const say = value => { $("#notice").textContent = value; };
try {
  raw = localStorage.getItem(KEY);
  if (raw !== null) book = M.validate(JSON.parse(raw));
} catch (e) {
  localOk = false;
  storageNote = "当前仅在内存中";
  say("无法读取本地工作簿。可打开备份，或新建工作簿以恢复本地保存。");
}
selected = book.people[0]?.id;
function commit(next, replace = false) {
  M.validate(next);
  if (localOk || replace) {
    let current;
    try { current = localStorage.getItem(KEY); }
    catch { localOk = false; }
    if (localOk && current !== raw) throw new Error("另一页已更新工作簿，请刷新后重试。");
    try {
      const encoded = JSON.stringify(next);
      localStorage.setItem(KEY, encoded);
      raw = encoded;
      localOk = true;
      storageNote = "已保存到此浏览器";
      say("");
    } catch {
      localOk = false;
      storageNote = "当前仅在内存中";
    }
  }
  if (!localOk) say("本地保存不可用。请下载备份保存此页面的修改。");
  book = next;
}
function person() { return book.people.find(p => p.id === selected); }
function changePerson(edit) {
  const next = structuredClone(book);
  edit(next.people.find(p => p.id === selected));
  commit(next);
}
const badge = p => '<span class="badge ' + M.status(p) + '">' + M.labels[M.status(p)] + '</span>';
function reviewNote(p) {
  const s = M.status(p);
  const changes = M.diff(p);
  if (s === "stale") {
    return '<div class="review-box"><strong>上次回签后，角色有变动</strong>' +
      (changes.added.length ? "新增 · " + M.terms(changes.added).join("、") : "") +
      (changes.added.length && changes.removed.length ? "<br>" : "") +
      (changes.removed.length ? "移除 · " + M.terms(changes.removed).join("、") : "") + '</div>';
  }
  const message = {empty:"勾选角色后，即可下载此人的复核单。",pending:"收到作者核对结果后，可在下方记录回签。",
    confirmed:"当前角色与最近一次回签一致。"};
  return '<div class="review-box neutral"><strong>' + M.labels[s] + "</strong>" + message[s] + "</div>";
}
function render() {
  $("h1").textContent = book.title;
  $("#sample-tag").textContent = book.example === true ? "构造示例" : "";
  const n = book.people.length;
  const ok = book.people.filter(p => M.status(p) === "confirmed").length;
  $("#progress").innerHTML = '已确认 <b>' + ok + ' / ' + n + '</b> 人<div class="meter"><i style="width:' + (n ? ok/n*100 : 0) + '%"></i></div>';
  $("#roster").innerHTML = book.people.map(p => '<button class="entry" data-id="' + escapeHTML(p.id) + '" aria-pressed="' +
    (p.id === selected) + '"><span><strong>' + escapeHTML(p.name) + '</strong><small>' + escapeHTML(p.id) + "</small></span>" + badge(p) + "</button>").join("");
  $("#mobile-roster").innerHTML = book.people.map(p => '<option value="' + escapeHTML(p.id) + '">' + escapeHTML(M.label(p)) + " · " + M.labels[M.status(p)] + "</option>").join("");
  $("#mobile-roster").value = selected || "";
  $("#storage").textContent = storageNote;
  const p = person();
  if (!p) {
    $("#editor").innerHTML = '<div class="blank"><h2>添加第一位作者</h2><p>为每个人设置独立的短标识，即可开始分配贡献角色。</p><button class="primary" id="first">添加第一位作者</button></div>';
    $("#first").onclick = () => $("#add").click();
    return;
  }
  $("#editor").innerHTML = '<div class="record-head"><div><div class="record-id"><span class="caps">作者复核单</span><span class="id">' +
    escapeHTML(p.id) + '</span></div><h2>' + escapeHTML(p.name) + "</h2></div>" + badge(p) + "</div>" + reviewNote(p) +
    '<div class="section-top"><h3>贡献角色</h3><small>已选 ' + p.roles.length + ' / 14 项</small></div><div class="role-list">' +
    M.roles.map(([id,en,zh]) => '<label class="role"><input type="checkbox" value="' + id + '"' + (p.roles.includes(id) ? " checked" : "") +
      '><span><b>' + zh + '</b><small>' + en + '</small></span></label>').join("") + '</div><div class="panel-actions"><button id="sign" class="primary"' +
      (!p.roles.length || M.status(p) === "confirmed" ? " disabled" : "") + '>记录回签</button><button class="secondary" id="slip">下载复核单</button><button class="quiet" id="remove">移出名单</button></div>' +
    '<details class="history"><summary>回签历史（' + p.history.length + '）</summary>' + (p.history.length ?
      '<ol>' + p.history.map(e => '<li><b>' + escapeHTML(e.source) + '</b> · ' + escapeHTML(e.at.replace("T"," ").slice(0,16)) +
        ' UTC · ' + escapeHTML(M.roleVersion(p,e.roles)) + (e.replyVersion ? '（回复编号已核对）' : '') + '<br>' + M.terms(e.roles).join("、") + '</li>').join("") + "</ol>" : "<p>尚未记录回签。</p>") + "</details>";
}
function download(name, body, type) {
  const url = URL.createObjectURL(new Blob([body], {type}));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = name;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function openDialog(title, html) {
  $("#dialog-title").textContent = title;
  $("#dialog-body").innerHTML = html;
  $("#dialog-error").textContent = "";
  dialog.setAttribute("aria-labelledby","dialog-title");
  dialog.showModal();
}
function form(title, body, submitLabel, handler) {
  openDialog(title,'<form>' + body + '<button class="primary" type="submit">' + submitLabel + '</button></form>');
  const formEl = $("#dialog form");
  formEl.onsubmit = event => {
    event.preventDefault();
    try { handler(new FormData(formEl)); dialog.close(); render(); }
    catch (e) { $("#dialog-error").textContent = e.message; }
  };
  formEl.querySelector("input")?.focus();
}
function field(label, name, limit, hint = "") {
  return '<label class="field">' + label + '<input required name="' + name + '" maxlength="' + limit + '" placeholder="' + hint + '"></label>';
}
function choose(id) { selected = id; render(); }
$("#roster").onclick = event => {
  const clicked = event.target.closest("[data-id]");
  if (clicked) {
    choose(clicked.dataset.id);
    document.querySelector('.entry[aria-pressed="true"]').focus({preventScroll:true});
  }
};
$("#mobile-roster").onchange = event => choose(event.target.value);
$("#editor").onchange = event => {
  const box = event.target.closest('input[type="checkbox"]');
  if (!box) return;
  try {
    changePerson(p => { p.roles = box.checked ? [...p.roles,box.value] : p.roles.filter(id => id !== box.value); });
  } catch (e) { say(e.message); }
  render();
  $("#editor input[value=" + box.value + "]").focus({preventScroll:true});
};
$("#editor").addEventListener("click",event => {
  const action = event.target.closest("button")?.id;
  if (action === "slip") download(selected + "-review.txt", M.slip(book,person()), "text/plain;charset=utf-8");
  if (action === "sign") {
    const p = person();
    form("记录回签", '<p>' + escapeHTML(M.label(p)) + ' 已核对以下角色。请填写收到回复的渠道或记录编号。</p><pre>' +
      escapeHTML(M.roleVersion(p)) + "\n" + M.terms(p.roles).join("\n") + '</pre>' + field("回签依据","source",160,"例如：12 月 2 日邮件回复") +
      '<label class="field">回复中的角色版本（选填）<input name="replyVersion" maxlength="36" placeholder="按收到的回复填写"></label>', "保存回签",
      data => changePerson(current => M.sign(current, data.get("source").trim(), undefined, data.get("replyVersion").trim())));
  }
  if (action === "remove" && confirm("移出 " + M.label(person()) + " 及其本地回签历史？请先备份需要保留的记录。")) {
    try {
      const next = {...book,people:book.people.filter(p => p.id !== selected)};
      commit(next);
      choose(next.people[0]?.id);
    } catch (e) { say(e.message); }
  }
});
$("#add").onclick = () => form("添加作者",field("作者姓名","name",80) + field("短标识","id",24,"字母、数字、下划线或短横线") +
  "<p>同名作者可使用不同短标识。短标识随作者姓名一起出现在导出的声明中。</p>","加入名单",data => {
  const p = {id:data.get("id").trim(),name:data.get("name").trim(),roles:[],history:[]};
  commit({...book,people:[...book.people,p]});
  selected = p.id;
});
$("#new").onclick = () => form("新建工作簿",field("稿件标题","title",120) +
  "<p>创建后将替换当前工作簿。需要保留当前稿件时，请先关闭此窗口并下载备份。</p>","创建工作簿",data => {
    commit({schema:1,title:data.get("title").trim(),people:[]},true);
    selected = undefined;
});
$("#dismiss").onclick = () => dialog.close();
$("#open").onclick = () => $("#file").click();
$("#file").onchange = async event => {
  const file = event.target.files[0];
  if (!file) return;
  try {
    if (file.size > 8000000) throw new Error("文件超过 8 MB。");
    const next = M.validate(JSON.parse(await file.text()));
    if (confirm("打开《" + next.title + "》并替换当前工作簿？")) {
      commit(next,true);
      choose(next.people[0]?.id);
    }
  } catch (e) { say("打开失败，当前稿件已保留。" + e.message); }
  event.target.value = "";
};
$("#backup").onclick = () => download("role-proof-workbook.json", JSON.stringify(book,null,2), "application/json");
// Read the shared version when opening, refreshing or actually exporting.
function syncForStatement() {
  if (!localOk) throw new Error("本地版本无法核对。请备份当前页，在可保存的工作簿中重新打开。");
  const current = localStorage.getItem(KEY);
  if (current === raw) return false;
  const next = current === null ? {schema:1,title:"未打开稿件",people:[]} : M.validate(JSON.parse(current));
  book = next;
  raw = current;
  if (!person()) selected = book.people[0]?.id;
  render();
  return true;
}
function refreshStatement() {
  const state = {changed:false, ready:false, readable:false};
  try {
    state.changed = syncForStatement();
    state.readable = true;
  } catch (e) {
    $("#export-state").textContent = e.message;
    $("#preview").textContent = "请先恢复可核对的本地版本。";
    $("#draft").disabled = true;
    $("#final").disabled = true;
    $("#evidence").disabled = true;
    return state;
  }
  const count = book.people.filter(p => M.status(p) !== "confirmed").length;
  state.ready = book.people.length > 0 && count === 0;
  $("#export-state").textContent = !book.people.length ? "请先添加作者。" : count ?
    "仍有 " + count + " 人待确认。草稿会列出待核对的作者。" : "全部作者已确认当前贡献分配。";
  $("#final").disabled = !state.ready;
  $("#evidence").disabled = !state.ready;
  $("#draft").disabled = !book.people.length;
  $("#preview").textContent = M.statement(book, $("#dialog input:checked").value, state.ready);
  if (state.changed) $("#dialog-error").textContent = "工作簿已更新。请核对当前预览。";
  return state;
}
$("#export").onclick = () => {
  openDialog("贡献声明", '<fieldset><legend>排列方式</legend><label><input type="radio" name="order" value="person" checked> 按作者</label>' +
    '<label><input type="radio" name="order" value="role"> 按角色</label></fieldset><p id="export-state" aria-live="polite"></p><pre id="preview"></pre>' +
    '<div class="panel-actions"><button id="draft">下载草稿</button><button class="primary" id="final">下载投稿文本</button><button id="evidence">下载回签明细</button></div>');
  $("#dialog fieldset").onchange = refreshStatement;
  refreshStatement();
  for (const id of ["draft","final","evidence"]) $("#" + id).onclick = () => {
    const state = refreshStatement();
    if (!state.readable || state.changed || !book.people.length || (id !== "draft" && !state.ready)) return;
    const order = $("#dialog input:checked").value;
    if (id === "evidence") {
      const audit = M.statementEvidence(book, order);
      download("contributions-evidence.json", JSON.stringify(audit,null,2), "application/json");
      return;
    }
    const content = M.statement(book, order, id === "final");
    download("contributions-" + id + ".txt", content, "text/plain;charset=utf-8");
  };
};
window.addEventListener("storage", event => {
  if (event.key !== KEY && event.key !== null) return;
  if (dialog.open && $("#export-state")) refreshStatement();
  else say("另一页已更改本地工作簿。请刷新后继续编辑。");
});
render();

import {ticket, stages, flip, shortest, analyzeLine, status, certificate} from "./engine.mjs";
const $ = id => document.getElementById(id);
const key = "flip-service.diner.v2";
const legacyKey = "flip-service.diner.v1";
let order = ticket(1), moves = [], tip = "", replayPos = 0;
let observed = null, stale = false, pageOnly = false, viewGeneration = 0;

function readCheckpoint() {
  return localStorage.getItem(key) ?? localStorage.getItem(legacyKey);
}
function restore(raw) {
  const saved = raw === null ? {number:1, moves:[]} : JSON.parse(raw);
  const candidate = ticket(saved.number);
  if (!Array.isArray(saved.moves) || saved.moves.length > candidate.limit) throw Error("Invalid move list");
  let stack = candidate.initial;
  for (const depth of saved.moves) {
    if (stack.every((v,i) => v === i + 1)) throw Error("Move after service");
    stack = flip(stack, depth);
  }
  order = candidate;
  moves = saved.moves;
  observed = raw;
}
function notice(message, recoverable = false) {
  $("save-notice").hidden = false;
  $("save-message").textContent = message;
  $("resume-save").hidden = !recoverable;
}
function usePageOnly(message) {
  pageOnly = true;
  stale = false;
  notice(message + "。可继续玩并下载本单凭据，关闭本页后本次操作会丢失。");
  $("save-location").textContent = "本次进度仅在此页保留";
}
function loadCurrent() {
  let raw;
  try { raw = readCheckpoint(); }
  catch { usePageOnly("浏览器存储不可读"); return; }
  try { restore(raw); }
  catch { usePageOnly("存档无法识别，已保留原数据"); return; }
  if (!navigator.locks?.request) usePageOnly("浏览器无法协调多个标签页的存档");
}
function flagConflict() {
  if (stale) return;
  stale = true;
  viewGeneration++;
  notice("另一标签页已更改存档。本页已暂停，载入最新进度后再操作。", true);
  draw();
}
$("resume-save").onclick = () => {
  viewGeneration++;
  stale = false;
  $("save-notice").hidden = true;
  loadCurrent();
  tip = pageOnly ? "" : "已载入本机最新进度，请从当前盘组继续。";
  draw();
  $("station-title").focus({preventScroll:true});
};
window.addEventListener("storage", event => {
  if (pageOnly || stale || (event.key !== null && event.key !== key && event.key !== legacyKey)) return;
  try { if (readCheckpoint() !== observed) flagConflict(); }
  catch { usePageOnly("浏览器存储不可读"); }
});

// Compute the move on the board the player saw. Keep the comparison and publication
// inside the same exclusive lock, including when a storage event has not arrived.
function change(update) {
  if (stale) return;
  const generation = viewGeneration;
  function apply() {
    if (stale || generation !== viewGeneration) return;
    if (!pageOnly) {
      let latest;
      try { latest = readCheckpoint(); }
      catch { usePageOnly("浏览器存储不可读"); }
      if (!pageOnly && latest !== observed) { flagConflict(); return; }
    }
    const redraw = update();
    if (!redraw) return;
    if (!pageOnly) {
      try {
        const raw = JSON.stringify({number:order.number, moves, revision:crypto.randomUUID()});
        localStorage.setItem(key, raw);
        observed = raw;
      } catch { usePageOnly("浏览器无法保存本次进度"); }
    }
    redraw();
  }
  if (pageOnly) { apply(); return; }
  let acquired = false;
  navigator.locks.request(key, () => {
    acquired = true;
    apply();
  }).catch(error => {
    if (acquired) throw error;
    if (stale || generation !== viewGeneration) return;
    usePageOnly("浏览器无法协调多个标签页的存档");
    apply();
  });
}
function label(v) { return Math.abs(v) + (v > 0 ? " 正面" : " 背面"); }
function marked(depth) {
  [...$("stack").children].forEach((row,i) => row.classList.toggle("marked", i < depth && !row.disabled));
}
function draw(focusDepth = 0) {
  const {stack, result} = status(order, moves);
  const number = String(order.number).padStart(3,"0");
  $("clock").textContent = order.time;
  $("number").textContent = "N° " + number;
  $("serial").textContent = "NW / " + number;
  $("meter").textContent = "剩余 " + (order.limit - moves.length) + " 翻";
  $("stage").textContent = order.number <= stages.length ? "夜班进度   " + order.number + " / " + stages.length : "加单挑战   " + (order.number - stages.length);
  $("ordername").textContent = order.name;
  $("brief").textContent = "出餐要求：从最上层起，盘号依次递增，全部正面朝上。";
  $("goal").innerHTML = stack.map((_,i) => '<span aria-label="盘号 ' + (i+1) + ' 正面">' + (i+1) + '↑</span>').join("");
  $("limit").textContent = order.limit + " 翻";
  $("par").textContent = order.par + " 翻";
  $("history").textContent = moves.length ? moves.join(" → ") : "等待第一翻";
  $("state-title").textContent = result === "served" ? (order.number === stages.length ? "夜班收工！" : "本单已出餐") : result === "late" ? "超出翻盘限额" : "从上往下，选一层翻";
  const normal = "点「翻 3 层」会把顶部三盘倒序，并翻转每一盘的正背面。目标是 1、2、3… 全正面。";
  $("tip").textContent = tip || (result === "served" ? (moves.length === order.par ? "刚好最短！" : "已在限额内完成。") + " 可查看完整回放，或接下一张单。" : result === "late" ? "盘组还没排好。撤销上一翻、重做本单，或查看最短回放。" : normal);
  $("stack").replaceChildren();
  stack.forEach((v,i) => {
    const row = document.createElement("button");
    row.type = "button"; row.className = "dish-row"; row.disabled = stale || result !== "open";
    row.dataset.value = v;
    row.setAttribute("aria-label", "从上数第 " + (i+1) + " 层，" + label(v) + "朝上。翻顶部 " + (i+1) + " 层");
    row.innerHTML = '<span class="dish-space"><span class="plate ' + (v < 0 ? "down" : "") + '" style="--width:' + (52 + Math.abs(v) / order.size * 44) + '%"><b>' + Math.abs(v) + '</b><small>' + (v > 0 ? "正面 ↑" : "背面 ↓") + '</small></span></span><span class="depth">翻 ' + (i+1) + ' 层</span>';
    row.onpointerenter = () => marked(i + 1);
    row.onpointerleave = () => marked(0);
    row.onfocus = () => marked(i + 1);
    row.onblur = () => marked(0);
    row.onclick = () => play(i + 1);
    $("stack").append(row);
  });
  $("undo").disabled = stale || moves.length === 0;
  $("retry").disabled = stale || moves.length === 0;
  $("hint").disabled = result !== "open";
  $("review").hidden = moves.length === 0;
  $("advance").hidden = result !== "served" || order.number === 999999;
  $("advance").disabled = stale;
  $("advance").textContent = order.number >= stages.length ? "接一张加单 →" : "接下一单 →";
  if (focusDepth && result === "open") $("stack").children[focusDepth - 1].focus({preventScroll:true});
  if (focusDepth && result !== "open") (result === "late" ? $("retry") : $("advance")).focus({preventScroll:true});
}
function play(depth) {
  change(() => {
    if (depth > order.size || status(order,moves).result !== "open") return;
    moves.push(depth);
    tip = status(order,moves).result === "open" ? "已翻顶部 " + depth + " 层。下一翻仍从最上层开始。" : "";
    return () => draw(depth);
  });
}
function undo() {
  change(() => {
    if (!moves.length) return;
    const depth = moves.pop();
    tip = "已撤销翻 " + depth + " 层，返还一次翻盘。";
    return () => draw();
  });
}
$("undo").onclick = undo;
$("retry").onclick = () => change(() => {
  if (!moves.length) return;
  moves = []; tip = "已回到本单的初始盘组。";
  return () => draw();
});
$("advance").onclick = () => change(() => {
  if (status(order,moves).result !== "served" || order.number === 999999) return;
  viewGeneration++; // Queued input belongs to the ticket that was visible when it was entered.
  order = ticket(order.number + 1); moves = []; tip = "";
  return () => {
    draw();
    $("station-title").scrollIntoView({block:"nearest"});
    $("stack").children[0].focus({preventScroll:true});
  };
});
$("hint").onclick = () => {
  const path = shortest(status(order,moves).stack);
  const remaining = order.limit - moves.length;
  tip = "提示：翻顶部 " + path[0] + " 层。目前至少还需 " + path.length + " 翻。" +
    (path.length > remaining ? "剩余额度不足，可撤销或重做。" : "");
  draw(); marked(path[0]);
};
function openDialog() {
  if (!$("dialog").open) $("dialog").showModal();
}
$("rules").onclick = () => {
  $("dialog-content").innerHTML = '<span class="label">HOW TO SERVE</span><h2>开档指南</h2><ol><li>从最上层读盘号。目标是 1、2、3…，每一盘都要正面朝上。</li><li>点「翻 k 层」：拿起顶部 k 个盘子整摞倒扣。顺序颠倒，每盘的面也会变。</li><li>在订单限额内排好就能出餐。撤销会返还一步，提示免费。连过七单可接加单。</li></ol><p><b>例如</b>　顶部是 2↓、3↑ 时，翻两层得到 3↓、2↑。</p><p>键盘：数字 1–6 翻对应层数，U 撤销，Esc 合上窗口。</p><div class="dialog-actions"><button class="primary" id="begin">回到出餐口</button></div>';
  $("begin").onclick = () => $("dialog").close();
  openDialog();
};
function showReplay() {
  const steps = shortest(order.initial);
  const stack = steps.slice(0,replayPos).reduce(flip,order.initial);
  const diagram = stack.map(v => '<b class="' + (v < 0 ? "down" : "") + '">' + Math.abs(v) + (v < 0 ? "↓" : "↑") + '</b>').join("");
  $("dialog-content").innerHTML = '<span class="label">CHEF’S REPLAY</span><h2>最短回放</h2><p>第 ' + replayPos + ' / ' + steps.length + ' 翻 · 从左到右表示顶部到底部。</p><div class="diagram">' + diagram + '</div><p>' + (replayPos === 0 ? "本单初始盘组。" : "刚刚翻了顶部 " + steps[replayPos - 1] + " 层。") + (replayPos === steps.length ? " 已满足出餐要求。" : " 下一步翻顶部 " + steps[replayPos] + " 层。") + '</p><div class="dialog-actions"><button id="previous">上一步</button><button class="primary" id="next">下一步</button><button id="leave">回到本单</button></div>';
  $("previous").disabled = replayPos === 0; $("next").disabled = replayPos === steps.length;
  $("previous").onclick = () => {replayPos--; showReplay(); ($("previous").disabled ? $("next") : $("previous")).focus();};
  $("next").onclick = () => {replayPos++; showReplay(); ($("next").disabled ? $("leave") : $("next")).focus();};
  $("leave").onclick = () => $("dialog").close(); openDialog();
}
function renderDiagram(stack) {
  return stack.map(v => '<b class="' + (v < 0 ? "down" : "") + '" aria-label="' + label(v) + '">' + Math.abs(v) + (v < 0 ? "↓" : "↑") + '</b>').join("");
}
function showReview(pos, alternate = null) {
  const report = analyzeLine(order.initial, moves), step = report[pos];
  const beforeStack = moves.slice(0,pos).reduce(flip,order.initial);
  const playedStack = flip(beforeStack,step.depth);
  const spent = report.reduce((sum, entry) => sum + entry.extra, 0);
  const choice = alternate ?? step.optimalDepths[0];
  const trial = flip(beforeStack,choice);
  const route = shortest(trial);
  const buttons = step.optimalDepths.map(k => '<button class="alt" data-depth="' + k + '" aria-pressed="' + (k === choice) + '">翻 ' + k + ' 层</button>').join("");
  const diagnosis = step.extra === 0 ? "这一步在一条最短路上。" :
    step.immediateInverse ? "这一步把上一翻原样翻回，多花了 " + step.extra + " 翻。" :
    "这次选择多花了 " + step.extra + " 翻。";
  $("dialog-content").innerHTML = '<span class="label">SHIFT REVIEW</span><h2>我的翻盘复盘</h2><p>全程已走 ' + moves.length + ' 翻，累计多花 <b>' + spent + ' 翻</b>。下图从左至右为顶部至底部。</p>' +
    '<div class="review-step"><strong>第 ' + (pos+1) + ' / ' + moves.length + ' 翻</strong><span>实走：翻 ' + step.depth + ' 层</span></div>' +
    '<p class="small-label">行动前 · 距出餐 ' + step.before + ' 翻</p><div class="diagram">' + renderDiagram(beforeStack) + '</div>' +
    '<p class="small-label">实走后 · 距出餐 ' + step.after + ' 翻</p><div class="diagram">' + renderDiagram(playedStack) + '</div><p id="diagnosis">' + diagnosis + '</p>' +
    '<div class="branch"><strong>从同一位置试走最短分支</strong><div class="options">' + buttons + '</div><div class="diagram">' + renderDiagram(trial) + '</div><p>试走后还需 ' + route.length + ' 翻' + (route.length ? '，一条续走顺序为 ' + route.join(' → ') + '。' : '，已达到目标。') + '</p></div>' +
    '<div class="dialog-actions"><button id="back-step">上一翻</button><button id="forward-step">下一翻</button><button id="end-review">回到本单</button></div>';
  $("back-step").disabled = pos === 0;
  $("forward-step").disabled = pos === moves.length - 1;
  $("back-step").onclick = () => { showReview(pos-1); ($("back-step").disabled ? $("forward-step") : $("back-step")).focus(); };
  $("forward-step").onclick = () => { showReview(pos+1); ($("forward-step").disabled ? $("back-step") : $("forward-step")).focus(); };
  $("end-review").onclick = () => $("dialog").close();
  for (const button of document.querySelectorAll(".alt")) {
    button.onclick = () => { showReview(pos,Number(button.dataset.depth)); document.querySelector('.alt[aria-pressed="true"]').focus(); };
  }
  openDialog();
}
$("review").onclick = () => showReview(Math.max(0,moves.length - 1));
$("replay").onclick = () => {replayPos = 0; showReplay();};
$("export").onclick = () => {
  const blob = new Blob([JSON.stringify(certificate(order,moves),null,2) + "\n"], {type:"application/json"});
  const url = URL.createObjectURL(blob), link = document.createElement("a");
  link.href = url; link.download = "flip-service-" + order.number + ".json"; link.click();
  setTimeout(() => URL.revokeObjectURL(url),1000);
};
$("close").onclick = () => $("dialog").close();
document.addEventListener("keydown", event => {
  if ($("dialog").open || event.repeat || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey || event.isComposing) return;
  if (/^[1-6]$/.test(event.key) && Number(event.key) <= order.size) {event.preventDefault();play(Number(event.key));}
  if (event.key.toLowerCase() === "u") {event.preventDefault();undo();}
});
loadCurrent(); draw();

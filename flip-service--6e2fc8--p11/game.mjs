import {ticket, stages, flip, shortest, analyzeLine, status, certificate} from "./engine.mjs";
const $ = id => document.getElementById(id);
const key = "flip-service.diner.v1";
let order = ticket(1), moves = [], tip = "", replayPos = 0;
function restore() {
  try {
    const saved = JSON.parse(localStorage.getItem(key));
    if (!saved || !Array.isArray(saved.moves)) return;
    const candidate = ticket(saved.number);
    if (saved.moves.length > candidate.limit) return;
    let s = candidate.initial;
    for (const depth of saved.moves) {
      if (s.every((v,i) => v === i + 1)) return;
      s = flip(s, depth);
    }
    order = candidate;
    moves = saved.moves;
  } catch { /* A corrupt save or unavailable browser storage starts a fresh shift. */ }
}
function save() {
  try { localStorage.setItem(key, JSON.stringify({number:order.number,moves})); }
  catch { document.querySelector("footer span:last-child").textContent = "浏览器存储不可用，本次进度仅在此页保留"; }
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
    row.type = "button"; row.className = "dish-row"; row.disabled = result !== "open";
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
  $("undo").disabled = moves.length === 0;
  $("retry").disabled = moves.length === 0;
  $("hint").disabled = result !== "open";
  $("review").hidden = moves.length === 0;
  $("advance").hidden = result !== "served" || order.number === 999999;
  $("advance").textContent = order.number >= stages.length ? "接一张加单 →" : "接下一单 →";
  if (focusDepth && result === "open") $("stack").children[focusDepth - 1].focus({preventScroll:true});
  if (focusDepth && result !== "open") (result === "late" ? $("retry") : $("advance")).focus({preventScroll:true});
}
function play(depth) {
  if (status(order,moves).result !== "open") return;
  moves.push(depth);
  tip = status(order,moves).result === "open" ? "已翻顶部 " + depth + " 层。下一翻仍从最上层开始。" : "";
  save(); draw(depth);
}
function undo() {
  if (!moves.length) return;
  const depth = moves.pop();
  tip = "已撤销翻 " + depth + " 层，返还一次翻盘。";
  save(); draw();
}
$("undo").onclick = undo;
$("retry").onclick = () => {moves = []; tip = "已回到本单的初始盘组。"; save(); draw();};
$("advance").onclick = () => {
  if (status(order,moves).result !== "served") return;
  order = ticket(order.number + 1); moves = []; tip = ""; save(); draw();
  $("station-title").scrollIntoView({block:"nearest"});
  $("stack").children[0].focus({preventScroll:true});
};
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
restore(); draw();

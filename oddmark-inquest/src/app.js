(() => {
  "use strict";

  const el = id => document.getElementById(id);
  const names = ["松枝", "新月", "双峰", "银杏", "北斗", "水纹", "麦穗", "日轮", "云卷", "梅花", "飞燕", "方胜"];
  const digits = value => String(value).padStart(2, "0");
  const signName = value => value === 1 ? "偏重" : "偏轻";
  const outcomeName = value => ["左盘下沉", "两盘等重", "右盘下沉"][value + 1];
  const sideKeys = ["left", "shelf", "right"];
  const sideNames = ["左盘", "在架", "右盘"];
  let serial = 1;
  let truth = {seal: 7, sign: -1};
  let history = [];
  let layout = Array(12).fill(0);
  let tool = -1;
  let guess = null;
  let recordedLength = -1;
  let drawnPose = "";

  function sideList(row, side) {
    return row.flatMap((value, index) => value === side ? [digits(index + 1)] : []);
  }
  function sameComparison(a, b) {
    return a.every((value, i) => value === b[i]) || a.every((value, i) => value === -b[i]);
  }
  function comparisonProblem() {
    if (history.length >= 3) return "三次称量已用完，请根据记录提交鉴定。";
    const problem = OddModel.validate(layout);
    if (problem) return problem;
    if (history.some(row => sameComparison(row.layout, layout))) return "这两组已经比过。可重新分盘，或提交鉴定。";
    return "";
  }

  const bank = el("bank");
  names.forEach((name, index) => {
    const id = index + 1;
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.seal = id;
    button.className = "seal-button";
    button.innerHTML = '<span class="seal-art" aria-hidden="true">' + OddArt.seal(id) +
      '</span><span class="seal-id">' + digits(id) + '</span><span class="seal-name">' + name +
      '</span><span class="seal-place"></span>';
    bank.append(button);
    const option = document.createElement("option");
    option.value = id;
    option.textContent = digits(id) + " · " + name;
    el("guess-seal").append(option);
  });
  el("guess-seal").value = "1";

  function drawHistory() {
    const list = el("history");
    list.replaceChildren();
    if (!history.length) {
      const item = document.createElement("li");
      item.className = "history-empty";
      item.textContent = "第一次称量后，分盘和读数会记在这里。";
      list.append(item);
      return;
    }
    history.forEach((row, i) => {
      const item = document.createElement("li");
      const head = document.createElement("div");
      head.className = "history-head";
      head.textContent = "第 " + (i + 1) + " 称 · " + outcomeName(row.outcome) + " · 剩 " +
        OddModel.remaining(history.slice(0, i + 1)).length + " 种";
      const details = document.createElement("div");
      details.className = "history-detail";
      details.textContent = "左 " + sideList(row.layout, -1).join(" ") + "　/　右 " + sideList(row.layout, 1).join(" ");
      item.append(head, details);
      list.append(item);
    });
  }

  function render() {
    const candidates = OddModel.remaining(history);
    const closed = guess !== null;
    const locked = closed || history.length === 3;
    const sameRow = history.find(row => row.layout.every((value, i) => value === layout[i]));
    const reverseRow = sameRow ? null : history.find(row => row.layout.every((value, i) => value === -layout[i]));
    const measured = sameRow ? sameRow.outcome : reverseRow ? -reverseRow.outcome : null;
    const pose = layout.join(",") + "|" + measured;
    if (pose !== drawnPose) {
      el("scale-stage").innerHTML = OddArt.scale(layout, measured);
      drawnPose = pose;
    }
    el("scale-stage").setAttribute("aria-label", measured === null ? "天平待称量" : "天平显示" + outcomeName(measured));
    el("scale-status").textContent = measured === null ? "待称量" : outcomeName(measured);
    el("scale-status").dataset.outcome = measured === null ? "ready" : ["left", "level", "right"][measured+1];
    el("pan-left").textContent = "左盘 " + sideList(layout, -1).length + " 枚";
    el("pan-right").textContent = "右盘 " + sideList(layout, 1).length + " 枚";
    for (const button of bank.children) {
      const id = Number(button.dataset.seal);
      const slot = layout[id - 1] + 1;
      button.disabled = locked;
      button.dataset.place = sideKeys[slot];
      const possible = candidates.some(h => h.seal === id);
      button.dataset.suspect = String(possible);
      const culprit = closed && id === truth.seal;
      button.dataset.culprit = String(culprit);
      button.querySelector(".seal-place").textContent = culprit ? "异印 · " + signName(truth.sign) : sideNames[slot];
      button.setAttribute("aria-label", digits(id) + " " + names[id-1] + "，" + sideNames[slot] +
        (culprit ? "，异印，" + signName(truth.sign) : closed ? "，正常" : possible ? "，待鉴定" : "，已排除"));
    }
    for (const b of el("tool-list").querySelectorAll("button")) {
      b.setAttribute("aria-pressed", String(Number(b.dataset.tool) === tool));
      b.disabled = locked;
    }
    const problem = comparisonProblem();
    const note = el("layout-note");
    const empty = layout.every(value => value === 0);
    note.dataset.warning = String(!closed && !locked && !empty && measured === null && Boolean(problem));
    if (closed) note.textContent = "本案已归档。";
    else if (candidates.length === 1) note.textContent = "线索只剩一种解释，可以封卷判定。";
    else if (locked) note.textContent = problem;
    else if (measured !== null) note.textContent = "这组读数已记录。调整铜印后可再称。";
    else if (empty) note.textContent = "从推荐排布开始，或在下方铜印匣自行分盘。";
    else note.textContent = problem || "两盘枚数相同，可以称量。";
    el("weigh").disabled = locked || Boolean(problem);
    el("suggest").disabled = locked || candidates.length < 2;
    el("clear-layout").disabled = locked || layout.every(value => value === 0);
    el("case-label").textContent = "案卷 " + digits(serial);
    el("remaining-count").textContent = candidates.length;
    el("attempts").textContent = history.length + " / 3";
    el("mobile-progress").textContent = "余 " + candidates.length + " 种 · 已称 " + history.length + "/3";
    el("hyp-list").replaceChildren();
    for (const sign of [1, -1]) {
      const line = document.createElement("p");
      line.textContent = "可能" + signName(sign) + "　" +
        (candidates.filter(h => h.sign === sign).map(h => digits(h.seal)).join("、") || "无");
      el("hyp-list").append(line);
    }
    if (recordedLength !== history.length) {
      drawHistory();
      recordedLength = history.length;
    }
    el("guess-seal").disabled = closed;
    el("guess-sign").disabled = closed;
    el("submit-guess").disabled = closed;
    el("download-log").disabled = !closed && !history.length;
    el("retry-case").hidden = !closed;
    el("new-case").hidden = !closed;
    const verdict = el("case-result");
    const won = closed && guess.seal === truth.seal && guess.sign === truth.sign;
    verdict.dataset.result = closed ? (won ? "won" : "lost") : "open";
    verdict.textContent = closed ? (won ? "鉴定正确" : "鉴定有误") + "。异重印为 " + digits(truth.seal) + " 号" +
      names[truth.seal-1] + "，" + signName(truth.sign) + "。" : "";
  }

  el("tool-list").addEventListener("click", event => {
    const button = event.target.closest("[data-tool]");
    if (!button || button.disabled) return;
    tool = Number(button.dataset.tool);
    render();
  });
  bank.addEventListener("click", event => {
    const button = event.target.closest("[data-seal]");
    if (!button || button.disabled) return;
    layout[Number(button.dataset.seal)-1] = tool;
    render();
  });
  el("suggest").addEventListener("click", () => {
    layout = OddModel.recommend(history);
    render();
  });
  el("clear-layout").addEventListener("click", () => {
    layout = Array(12).fill(0);
    render();
  });
  el("weigh").addEventListener("click", () => {
    if (guess || comparisonProblem()) return;
    history.push({layout: [...layout], outcome: OddModel.outcome(layout, truth)});
    render();
  });
  el("verdict-form").addEventListener("submit", event => {
    event.preventDefault();
    if (guess) return;
    guess = {seal: Number(el("guess-seal").value), sign: Number(el("guess-sign").value)};
    render();
    el("case-result").setAttribute("tabindex", "-1");
    el("case-result").focus({preventScroll: true});
  });
  function resetCase() {
    layout = Array(12).fill(0);
    history = [];
    guess = null;
    tool = -1;
    el("guess-seal").value = "1";
    el("guess-sign").value = "1";
    render();
    el("suggest").focus();
  }
  el("retry-case").addEventListener("click", resetCase);
  el("new-case").addEventListener("click", () => {
    const all = OddModel.hypotheses();
    truth = all[Math.floor(Math.random() * all.length)];
    serial += 1;
    resetCase();
  });
  el("guide-open").addEventListener("click", () => el("guide-dialog").showModal());
  el("guide-close").addEventListener("click", () => el("guide-dialog").close());
  el("download-log").addEventListener("click", () => {
    const lines = ["异重印局 · Oddmark", "案卷 " + digits(serial), ""];
    history.forEach((row, i) => {
      lines.push("第 " + (i+1) + " 称", "左盘　" + sideList(row.layout, -1).join(" "),
        "右盘　" + sideList(row.layout, 1).join(" "), "结果　" + outcomeName(row.outcome),
        "剩余解释　" + OddModel.remaining(history.slice(0,i+1)).length + " 种", "");
    });
    if (guess) lines.push("提交鉴定　" + digits(guess.seal) + " " + names[guess.seal-1] + " " + signName(guess.sign),
      el("case-result").textContent);
    else lines.push("鉴定进行中。当前可能解释：", ...OddModel.remaining(history).map(h => digits(h.seal) + " " + signName(h.sign)));
    const file = new Blob(["\uFEFF" + lines.join("\r\n") + "\r\n"], {type:"text/plain;charset=utf-8"});
    const url = URL.createObjectURL(file);
    const link = document.createElement("a");
    link.href = url;
    link.download = "oddmark-case-" + digits(serial) + ".txt";
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  });
  render();
})();

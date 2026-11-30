(() => {
  "use strict";

  const E = globalThis.TideEngine;
  const phases = ["低潮", "涨潮", "高潮", "落潮"];
  const key = "tidepost.v1";
  const opening = "FOG-017";
  const byId = id => document.getElementById(id);
  const dialog = byId("modal");
  const content = byId("modal-content");
  let board, letters, states, actions;

  function el(tag, text, className) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function icon(id) {
    const node = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    const use = document.createElementNS(node.namespaceURI, "use");
    use.setAttribute("href", "#" + id);
    node.setAttribute("class", "icon");
    node.setAttribute("aria-hidden", "true");
    node.append(use);
    return node;
  }

  function button(label, callback, className = "secondary") {
    const node = el("button", label, className);
    node.type = "button";
    node.addEventListener("click", callback);
    return node;
  }

  function openDialog(type, title) {
    byId("modal-type").textContent = type;
    byId("modal-title").textContent = title;
    content.replaceChildren();
    if (!dialog.open) dialog.showModal();
  }

  const current = () => states[states.length - 1];
  const port = id => board.ports[id].name;
  const targetNames = () => board.targets.map(port).join("、");
  const validSeed = seed => typeof seed === "string" && seed === seed.trim() && seed.length > 0 && seed.length <= 40 && !/[\u0000-\u001f\u007f]/u.test(seed);

  function loadVoyage(seed, replay = []) {
    board = E.generate(seed);
    letters = TideLetters.forVoyage(board);
    states = [E.initial(board)];
    actions = [];
    for (const id of replay) {
      if (!E.options(board, current()).includes(id)) break;
      states.push(E.step(board, current(), id));
      actions.push(id);
    }
    byId("voyage-code").textContent = board.seed;
    byId("voyage").setAttribute("aria-label", "当前航次 " + board.seed + "，更换航次");
    byId("log").open = false;
    render();
  }

  function save() {
    try { localStorage.setItem(key, JSON.stringify({seed: board.seed, actions})); }
    catch { /* Browsers can disable storage for local files or private sessions. */ }
  }

  function lastEvent() {
    const state = current();
    if (!actions.length) return phases[state.phase] + "开船。投递地为" + targetNames() + "。";
    const previous = states[states.length - 2];
    if (state.delivered === 3) {
      return "两封信均已签收。用时 " + state.turns + " 班潮，" +
        (state.turns === board.par ? "恰好是最短航程。" : "最短航程为 " + board.par + " 班潮。");
    }
    if (previous.delivered !== state.delivered) return "信已签收，回信收进了邮袋。现在是" + phases[state.phase] + "。";
    if (E.options(board, state).length === 1) return phases[state.phase] + "各航线封航。等一班潮再启程。";
    return (state.at === previous.at ? "候潮结束，" : "已经靠岸，") + "现在是" + phases[state.phase] + "。";
  }

  function move(id) {
    const state = current();
    if (!E.options(board, state).includes(id)) return;
    states.push(E.step(board, state, id));
    actions.push(id);
    save();
    render();
    if (current().delivered === 3) showReceipt();
    else if (current().delivered !== state.delivered) showLetter(board.targets.indexOf(id));
  }

  function undo() {
    if (!actions.length) return;
    actions.pop();
    states.pop();
    save();
    render();
  }

  function chartPort(id) {
    const state = current();
    if (id !== state.at && E.options(board, state).includes(id)) {
      move(id);
      return;
    }
    openDialog("PORT REGISTER", port(id));
    const targetsIndex = board.targets.indexOf(id);
    const status = id === state.at ? "邮船停泊于此。" : "这里与当前港口之间此刻无法直航。";
    content.append(el("p", state.delivered === 3 ? "本航次已经结清。" : status));
    const list = el("ul");
    board.edges.filter(edge => edge.a === id || edge.b === id).forEach(edge => {
      const other = port(edge.a === id ? edge.b : edge.a);
      const windows = phases.filter((_, i) => edge.mask & (1 << i)).join("、");
      list.append(el("li", "往" + other + "　" + windows));
    });
    content.append(list);
    if (targetsIndex >= 0) content.append(button("读这封信", () => showLetter(targetsIndex)));
  }

  function schedule(index) {
    openDialog("TIDE TABLE", phases[index] + "通航表");
    content.append(el("p", "下列航线在" + phases[index] + "出发时双向通航。", "note"));
    const list = el("ul");
    for (const edge of board.edges.filter(item => item.mask & (1 << index))) {
      list.append(el("li", port(edge.a) + " — " + port(edge.b)));
    }
    content.append(list.childElementCount ? list : el("p", "这班潮全线停航。"));
    content.append(button("查看下一班 · " + phases[(index + 1) % 4], () => schedule((index + 1) % 4)));
  }

  function drawPhases() {
    const paths = ["M2 14 Q14 17 24 14 T52 14", "M2 15 C19 15 28 4 52 4",
      "M2 5 Q16 1 29 5 T52 5", "M2 4 C23 4 30 15 52 15"];
    byId("phases").replaceChildren(...phases.map((name, i) => {
      const active = i === current().phase;
      const node = button("", () => schedule(i), "phase" + (active ? " current" : ""));
      node.setAttribute("aria-label", name + (active ? "，当前潮位" : "") + "，查看通航表");
      if (active) node.setAttribute("aria-current", "step");
      const wave = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      wave.setAttribute("viewBox", "0 0 54 20");
      wave.setAttribute("aria-hidden", "true");
      const line = document.createElementNS(wave.namespaceURI, "path");
      line.setAttribute("d", paths[i]);
      line.setAttribute("stroke", "currentColor");
      line.setAttribute("stroke-width", "1.8");
      line.setAttribute("fill", "none");
      wave.append(line);
      node.append(wave, document.createTextNode(name));
      return node;
    }));
  }

  function drawMail() {
    const count = (current().delivered & 1) + ((current().delivered >> 1) & 1);
    byId("count").textContent = count + " / 2 已签收";
    byId("letters").replaceChildren(...letters.map((letter, i) => {
      const signed = (current().delivered & (1 << i)) !== 0;
      const row = button("", () => showLetter(i), "letter-row");
      const stamp = el("span", undefined, "stamp");
      stamp.setAttribute("aria-hidden", "true");
      TideStamps.render(stamp, board.targets[i]);
      const info = el("span", undefined, "envelope-info");
      info.append(el("span", (signed ? "已签收 · " : "寄往 · ") + port(board.targets[i]), "port-tag"),
        el("strong", letter.subject, "letter-subject"), el("span", "收件人　" + letter.to, "recipient"));
      row.append(stamp, info, icon("chevron"));
      return row;
    }));
  }

  function showLetter(i) {
    const letter = letters[i];
    const signed = current().delivered & (1 << i);
    openDialog("ISLAND MAIL", letter.subject);
    content.append(el("p", "寄往 " + port(board.targets[i]) + "　｜　" + letter.to + " 收", "address"),
      el("p", letter.body, "letter-body"), el("p", "寄件人　" + letter.from, "address"));
    if (signed) {
      const receipt = el("p", undefined, "receipt");
      receipt.append(el("strong", "收件人回信"), el("br"), document.createTextNode(letter.reply));
      content.append(receipt);
    }
    content.append(button(signed ? "收好回信" : "收回邮袋", () => dialog.close(), "action"));
  }

  function showReceipt() {
    openDialog("DELIVERY RECEIPT", "本航次投递完毕");
    content.append(el("p", lastEvent(), "letter-body"));
    const list = el("ul");
    letters.forEach((letter, i) => list.append(el("li", port(board.targets[i]) + " · " + letter.to + " 已签收")));
    const row = el("div", undefined, "dialog-row");
    row.append(button("读回信", () => showLetter(board.targets.indexOf(current().at)), "action"),
      button("下一航次", voyages));
    content.append(list, row);
  }

  function drawLog() {
    byId("log-count").textContent = actions.length + " 班潮";
    const list = byId("log-list");
    list.replaceChildren(...states.slice(1).map((s, i) => {
      const prev = states[i];
      return el("li", phases[prev.phase] + " · " + (s.at === prev.at ? "在" + port(s.at) + "等潮" : port(prev.at) + "至" + port(s.at)) +
        (s.delivered !== prev.delivered ? " · 已签收" : ""));
    }));
    if (!actions.length) list.append(el("li", "两封信已装船，等候启航。"));
  }

  function render() {
    const state = current();
    const refocusDeparture = byId("moves").contains(document.activeElement);
    byId("turn").textContent = "航时 " + String(state.turns).padStart(2, "0") + " 班潮";
    byId("location").textContent = port(state.at);
    byId("feedback").textContent = lastEvent();
    byId("moves").replaceChildren(...E.options(board, state).filter(id => id !== state.at).map(id => {
      const node = button("", () => move(id), "move");
      const text = el("span");
      text.append(el("span", "驶往", "verb"), el("strong", port(id)));
      node.append(text, icon("chevron"));
      return node;
    }));
    if (state.delivered === 3) byId("moves").append(button("查看投递回执", showReceipt, "move"));
    byId("wait").disabled = byId("hint").disabled = state.delivered === 3;
    byId("undo").disabled = !actions.length;
    TideChart.render(byId("chart"), board, state, chartPort);
    drawPhases();
    drawMail();
    if (byId("log").open) drawLog();
    else byId("log-count").textContent = actions.length + " 班潮";
    if (refocusDeparture) {
      const next = byId("moves").querySelector("button") || byId("wait");
      next.focus({preventScroll: true});
    }
  }

  function rules() {
    openDialog("POSTAL HANDBOOK", "第一班船怎么开");
    const rules = el("ol");
    ["两封信已装船。点邮袋能读信，信上的目的港也印在海图上。",
      "沿深色实线航行，到一个相邻港口算一班潮。可以点岛，也可以用“驶往”按钮。",
      "潮位按低潮、涨潮、高潮、落潮循环。点潮汐表可查各班的双向航线。虚线要等到通航才能走。",
      "原地等潮也算一班。到达目的地会自动投信，两封签收便能收工。试试看最少要几班潮。"
    ].forEach(item => rules.append(el("li", item)));
    content.append(rules, button("回到海图", () => dialog.close(), "action"));
  }

  function voyages() {
    openDialog("VOYAGE REGISTER", "选择航次");
    content.append(el("p", "同一编号对应同一套潮表和信件。切换或重开会从起点启航。", "note"));
    const start = seed => { dialog.close(); loadVoyage(seed); save(); };
    const form = el("form", undefined, "seed-form");
    const label = el("label", "自定航次编号");
    label.htmlFor = "custom-voyage";
    const input = el("input");
    input.id = "custom-voyage"; input.maxLength = 40; input.required = true;
    input.value = board.seed; input.autocomplete = "off";
    input.addEventListener("focus", () => input.select(), {once: true});
    const row = el("div", undefined, "dialog-row");
    const submit = el("button", "启航", "action");
    submit.type = "submit";
    row.append(input, submit); form.append(label, row);
    form.addEventListener("submit", event => {
      event.preventDefault();
      const seed = input.value.trim();
      if (validSeed(seed)) start(seed);
      else { input.setCustomValidity("请输入 1 至 40 个字符的编号。"); input.reportValidity(); }
    });
    input.addEventListener("input", () => input.setCustomValidity(""));
    const options = el("div", undefined, "dialog-row");
    options.append(button("每日航次", () => {
      const d = new Date();
      start("DAY-" + d.getFullYear() + String(d.getMonth()+1).padStart(2,"0") + String(d.getDate()).padStart(2,"0"));
    }), button("随机航次", () => {
      const value = new Uint32Array(1);
      crypto.getRandomValues(value);
      start("SEA-" + value[0].toString(36).toUpperCase());
    }), button("重开本航次", () => start(board.seed)));
    content.append(form, options);
  }

  byId("dismiss").addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", event => {
    if (event.target !== dialog) return;
    const r = dialog.getBoundingClientRect();
    if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) dialog.close();
  });
  byId("wait").addEventListener("click", () => move(current().at));
  byId("undo").addEventListener("click", undo);
  byId("hint").addEventListener("click", () => {
    const next = E.solve(board, current())[0];
    byId("feedback").textContent = "领航提示　" + (next === current().at ? "先原地等一班潮。" : "下一步驶往" + port(next) + "。");
  });
  byId("log").addEventListener("toggle", () => { if (byId("log").open) drawLog(); });
  byId("rules").addEventListener("click", rules);
  byId("voyage").addEventListener("click", voyages);

  function preparePrint() {
    const sheet = byId("print-sheet");
    TidePrint.prepare(sheet, board, letters);
    sheet.hidden = false;
  }
  byId("print").addEventListener("click", () => { preparePrint(); window.print(); });
  window.addEventListener("beforeprint", preparePrint);

  let saved;
  try { saved = JSON.parse(localStorage.getItem(key)); } catch { /* New voyage. */ }
  if (saved && validSeed(saved.seed) && Array.isArray(saved.actions)) loadVoyage(saved.seed, saved.actions);
  else loadVoyage(opening);
})();

"use strict";
(() => {
  const get = id => document.getElementById(id);
  const engine = Night;
  const storageKey = "night-dictionary-score-v1";
  let events = [], state = engine.fresh(), compare = false, lastScene = -1;

  function node(tag, text = "", cls = "") {
    const el = document.createElement(tag);
    el.textContent = text;
    if (cls) el.className = cls;
    return el;
  }
  function button(text, key, label, action) {
    const el = node("button", text);
    el.type = "button";
    el.dataset.focus = key;
    el.setAttribute("aria-label", label);
    el.addEventListener("click", action);
    return el;
  }
  function say(message) { get("notice").textContent = message; }
  function persist() {
    try { localStorage.setItem(storageKey, JSON.stringify(engine.make(events))); }
    catch { say("浏览器未能保存进度。可用「保存谱件」留存。"); }
  }
  function change(event, message) {
    if (events.length >= engine.limit) { say("已到 4096 步，可保存谱件或先撤回一步。"); return; }
    engine.apply(state, event);
    events.push(event);
    render();
    say(message);
    persist();
  }
  function loadScore(score, message) {
    const next = engine.read(score);
    state = next;
    events = score.events.slice();
    compare = false;
    get("detail").open = false;
    render();
    say(message);
    persist();
  }

  function makeVerse(poem) {
    const page = state.pages[state.station];
    const original = engine.fresh();
    original.station = state.station;
    const originalLines = engine.text(original);
    get("poem").replaceChildren(...poem.lines.map((parts, i) => {
      const row = node("div", "", "line"), verse = node("div", "", "verse");
      row.append(node("span", String(i + 1).padStart(2, "0"), "ln"), verse);
      for (const [j, part] of parts.entries()) {
        if (typeof part === "string") { verse.append(part); continue; }
        const t = engine.trace(state, i, j);
        const word = button(t.word, "word-" + i + "-" + j,
          "第" + (i + 1) + "行，" + t.word + (t.pinned ? "，松开" : "，钉住"),
          () => change(["pin", i, j], (t.pinned ? "已松开" : "已钉住") + "第" + (i + 1) + "行的「" + t.word + "」。"));
        word.className = "word";
        word.setAttribute("aria-pressed", t.pinned);
        verse.append(word);
      }
      if (compare) row.append(node("div", "原句　" + originalLines[i], "original"));
      return row;
    }));
    const rows = [];
    poem.lines.forEach((parts, i) => {
      const positions = parts.map((part, j) => typeof part === "number" ? j : -1).filter(j => j >= 0);
      if (!positions.length) return;
      const row = node("div", "", "insrow"), delta = page.lines[i];
      const controls = node("div", "", "inscontrols");
      controls.append(node("b", "第 " + (i + 1) + " 行"), node("span", "行距 " + engine.signed(delta)));
      for (const direction of [-1, 1]) {
        const target = delta + direction;
        const adjust = button(direction < 0 ? "−" : "＋", "line-" + i + "-" + direction,
          "第" + (i + 1) + "行" + (direction < 0 ? "减" : "加") + "一格",
          () => change(["line", i, target], "第" + (i + 1) + "行的行距为 " + engine.signed(target) + "。"));
        adjust.disabled = Math.abs(target) > 99;
        controls.append(adjust);
      }
      row.append(controls);
      for (const j of positions) {
        const t = engine.trace(state, i, j), b = engine.books[t.book];
        row.append(node("p", "原词「" + engine.books[0].words[t.seed] + "」 · " + b.theme + "册 " +
          (t.start + 1) + "/" + b.words.length + "「" + b.words[t.start] + "」 → " + engine.signed(t.step) +
          " 格 → " + (t.target + 1) + "/" + b.words.length + "「" + t.word + "」" + (t.pinned ? " · 已钉住" : "")));
      }
      rows.push(row);
    });
    get("inspector").replaceChildren(...rows);
  }
  function makePaper(poem) {
    const paper = get("paper"), p = state.pages[state.station];
    const code = node("code", PaperScore.encode(events));
    const tail = node("div", "", "ptail");
    tail.append(node("strong", "夜班词典　/　纸面还原码"), node("p", "在「打开诗谱」抄入下码，可重演三站全部 " + events.length + " 步。"), code);
    paper.replaceChildren(node("small", "武 汉　 •　 末 班 车 诗 笺"), node("h1", poem.title),
      node("p", poem.time + "　" + poem.place + "　／　" + engine.books[p.book].theme + "册　" + engine.signed(p.shift), "pmeta"),
      ...engine.text(state).map(line => node("p", line, "pverse")), tail);
  }
  function render() {
    const focused = document.activeElement?.dataset.focus;
    const poem = engine.poems[state.station], p = state.pages[state.station], b = engine.books[p.book];
    get("title").textContent = poem.title;
    get("here").textContent = poem.time + "　/　" + poem.place;
    if (lastScene !== state.station) { drawScene(state.station); lastScene = state.station; }
    get("route").replaceChildren(...engine.poems.map((x, i) => {
      const el = button("", "station-" + i, x.time + "，" + x.place,
        () => { if (i !== state.station) change(["station", i], "抵达" + x.place + "。"); });
      el.append(node("b", x.time), node("em", x.place));
      el.setAttribute("aria-current", i === state.station);
      return el;
    }));
    get("books").replaceChildren(...engine.books.map((book, i) => {
      const el = button(book.theme + "册", "book-" + i, book.name,
        () => { if (i !== p.book) change(["book", i], "已翻到《" + book.name + "》。"); });
      el.setAttribute("aria-pressed", i === p.book);
      return el;
    }));
    get("shift").textContent = engine.signed(p.shift);
    get("back").disabled = p.shift <= -99;
    get("next").disabled = p.shift >= 99;
    get("undo").disabled = !events.length;
    get("compare").setAttribute("aria-pressed", compare);
    get("compare").textContent = compare ? "收起原文" : "对照原文";
    get("bookdesc").textContent = "《" + b.name + "》　" + b.note;
    get("chain").textContent = b.words.join(" · ");
    makeVerse(poem);
    makePaper(poem);
    if (focused) document.querySelector('[data-focus="' + CSS.escape(focused) + '"]')?.focus({preventScroll: true});
  }

  for (const [id, step] of [["back", -1], ["next", 1]]) get(id).onclick = () => {
    const shift = state.pages[state.station].shift + step;
    change(["whole", shift], "全篇位移 " + engine.signed(shift) + " 格。");
  };
  get("compare").onclick = () => { compare = !compare; render(); };
  get("undo").onclick = () => {
    if (!events.length) return;
    events.pop();
    state = engine.read(engine.make(events));
    render();
    say("已撤回最后一步。");
    persist();
  };
  get("presets").replaceChildren(...engine.presets.map((preset, i) => {
    const el = button("", "preset-" + i, "载入作者谱「" + preset.name + "」",
      () => loadScore(engine.make(preset.events), "已载入《" + preset.name + "》，可继续改谱。"));
    el.append(node("span", engine.poems[i].time, "scoretime"), node("span", preset.name));
    return el;
  }));
  get("save").onclick = () => {
    const url = URL.createObjectURL(new Blob([JSON.stringify(engine.make(events), null, 2)], {type:"application/json"}));
    const a = document.createElement("a");
    a.href = url; a.download = "夜班词典-" + engine.poems[state.station].title + ".json";
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    say("已生成三站谱件，共 " + events.length + " 步。");
  };
  get("print").onclick = () => window.print();
  get("open").onclick = () => {
    get("loaderror").textContent = "";
    get("code").value = "";
    get("loader").showModal();
    get("choose").focus();
  };
  get("choose").onclick = () => get("file").click();
  function open(score) {
    loadScore(score, "已按谱还原，共 " + score.events.length + " 步。");
    get("loader").close();
  }
  function error(err) { get("loaderror").textContent = "未能打开。"+err.message+"。当前诗谱已保留。"; }
  get("restore").onclick = () => {
    try { open(PaperScore.decode(get("code").value)); } catch (err) { error(err); }
  };
  get("file").onchange = async () => {
    const file = get("file").files[0];
    if (!file) return;
    try {
      if (file.size > 350000) throw Error("文件超过 350 KB");
      let score;
      try { score = JSON.parse(await file.text()); } catch { throw Error("文件无法读为 JSON"); }
      open(score);
    } catch (err) { error(err); }
    get("file").value = "";
  };
  try {
    const previous = localStorage.getItem(storageKey);
    if (previous) { const score = JSON.parse(previous); state = engine.read(score); events = score.events; }
  } catch { say("本地进度无法读取，已打开原作。"); }
  render();
  window.addEventListener("resize", () => drawScene(state.station));
})();

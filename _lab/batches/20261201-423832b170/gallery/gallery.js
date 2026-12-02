(() => {
  "use strict";
  const byId = (id) => document.getElementById(id);
  const records = JSON.parse(byId("records").textContent);
  const order = [
    "视觉与交互作品",
    "完整游戏",
    "创作工具",
    "工程与科研",
    "实用独立软件",
    "基础系统",
    "AI 工作流应用",
  ];
  const catalog = records
    .slice()
    .sort(
      (a, b) =>
        order.indexOf(a.category) - order.indexOf(b.category) ||
        a.slot.localeCompare(b.slot),
    );
  const mobile = matchMedia("(max-width:640px)");
  const search = byId("query"),
    categories = byId("category"),
    list = byId("list");
  const groups = order.filter((c) => records.some((r) => r.category === c));
  let current =
    records.find((r) => "#" + r.slot === location.hash) ||
    records.find((r) => r.slot === "P09") ||
    catalog[0];
  for (const group of groups) categories.add(new Option(group, group));
  byId("total").textContent =
    records.length + " 件作品 · " + groups.length + " 个类别";
  const write = (id, t) => {
    byId(id).textContent = t;
  };
  function element(tag, cls, value) {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (value !== undefined) el.textContent = value;
    return el;
  }
  function audioView(row) {
    const box = element("div", "sound");
    const title = element("h3", "", "Threading Water");
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 400 80");
    svg.setAttribute("preserveAspectRatio", "none");
    svg.setAttribute("aria-hidden", "true");
    const path = document.createElementNS(svg.namespaceURI, "path");
    const max = Math.max(...row.audio.peaks, 0.01);
    path.setAttribute(
      "d",
      row.audio.peaks
        .map(
          (v, i) =>
            "M" +
            (i * 4 + 2) +
            " " +
            (40 - (v / max) * 36) +
            "v" +
            ((2 * v) / max) * 36,
        )
        .join(""),
    );
    path.setAttribute("stroke", "currentColor");
    path.setAttribute("stroke-width", "2");
    svg.append(path);
    const player = element("audio");
    player.controls = true;
    player.preload = "metadata";
    player.src = row.media;
    player.setAttribute("aria-label", row.caption);
    box.append(title, svg, player);
    return box;
  }
  function show(row) {
    current = row;
    byId("exhibit").hidden = !row;
    byId("emptyView").hidden = !!row;
    const media = byId("media");
    media.querySelector("audio")?.pause();
    media.replaceChildren();
    if (!row) return;
    write("slot", row.slot);
    write("class", row.category);
    write("name", row.name);
    write("official", row.title);
    write("purpose", row.purpose);
    write("mechanism", row.mechanism);
    write("io", row.io);
    write("cwd", "项目目录  " + row.directory + "/");
    write("command", row.run);
    byId("source").href = row.source;
    byId("readme").href = row.readme;
    byId("review").href = row.review;
    byId("demo").href = row.demo;
    write(
      "demo",
      row.demoName.endsWith(".html")
        ? "打开作品"
        : row.kind === "audio"
          ? "打开音频"
          : "查看演示文件",
    );
    write("caption", row.caption);
    if (row.kind === "image") {
      const image = element("img");
      image.src = row.media;
      image.alt = row.caption;
      media.dataset.kind = row.slot === "P09" ? "art" : "screen";
      media.append(image);
      write("mediaType", row.media.split(".").at(-1).toUpperCase());
    } else if (row.kind === "audio") {
      media.dataset.kind = "audio";
      media.append(audioView(row));
      write("mediaType", "WAV · " + row.audio.seconds + " s");
    } else {
      media.dataset.kind = "text";
      media.append(element("pre", "", row.sample));
      write("mediaType", "文件节选");
    }
  }
  function toggle(open) {
    document.querySelector(".catalog").classList.toggle("open", open);
    const btn = byId("toggle");
    btn.setAttribute("aria-expanded", String(open));
    btn.firstChild.textContent = open ? "收起目录 " : "选择作品 ";
    btn.lastElementChild.textContent = open ? "−" : "＋";
  }
  function select(row, focusDetail = false) {
    show(row);
    for (const btn of list.children)
      btn.setAttribute("aria-pressed", String(btn.dataset.id === row.slot));
    if (location.hash !== "#" + row.slot) location.hash = row.slot;
    if (focusDetail && mobile.matches) {
      toggle(false);
      byId("name").focus({ preventScroll: true });
    }
    write("announce", "已选择 " + row.name);
  }
  function filtered() {
    const words = search.value
      .trim()
      .toLocaleLowerCase()
      .split(/\s+/)
      .filter(Boolean);
    return catalog.filter(
      (r) =>
        (!categories.value || r.category === categories.value) &&
        words.every((w) =>
          [r.slot, r.name, r.title, r.purpose, r.category, r.mechanism]
            .join(" ")
            .toLocaleLowerCase()
            .includes(w),
        ),
    );
  }
  function applyFilters() {
    const rows = filtered();
    if (!current || !rows.includes(current)) {
      show(rows[0] || null);
      if (current) history.replaceState(null, "", "#" + current.slot);
    }
    const items = rows.map((row) => {
      const b = element("button", "item");
      b.type = "button";
      b.dataset.id = row.slot;
      b.setAttribute("aria-pressed", String(row === current));
      b.append(element("span", "id", row.slot));
      const text = element("span");
      text.append(
        element("strong", "", row.name),
        element("small", "", row.title),
      );
      b.append(text);
      const mark = element("span", "mark", "›");
      mark.setAttribute("aria-hidden", "true");
      b.append(mark);
      b.addEventListener("click", () => select(row, true));
      return b;
    });
    list.replaceChildren(...items);
    byId("nothing").hidden = !!rows.length;
    write(
      "listStatus",
      rows.length +
        " / " +
        records.length +
        " 件" +
        (rows.length > 4 ? " · 上下滑动目录" : ""),
    );
    write(
      "found",
      String(rows.length).padStart(2, "0") +
        " / " +
        String(records.length).padStart(2, "0"),
    );
    write("announce", rows.length + " 件匹配作品");
  }
  search.addEventListener("input", applyFilters);
  categories.addEventListener("change", applyFilters);
  byId("reset").onclick = () => {
    search.value = "";
    categories.value = "";
    applyFilters();
    search.focus();
  };
  byId("toggle").onclick = () =>
    toggle(byId("toggle").getAttribute("aria-expanded") !== "true");
  list.addEventListener("keydown", (e) => {
    const buttons = Array.from(list.children),
      index = buttons.indexOf(e.target);
    if (index < 0) return;
    const target = {
      ArrowUp: Math.max(0, index - 1),
      ArrowDown: Math.min(buttons.length - 1, index + 1),
      Home: 0,
      End: buttons.length - 1,
    }[e.key];
    if (target !== undefined) {
      e.preventDefault();
      buttons[target].focus();
    }
  });
  window.addEventListener("hashchange", () => {
    const row = records.find((r) => "#" + r.slot === location.hash);
    if (row && row !== current) {
      if (!filtered().includes(row)) {
        search.value = "";
        categories.value = "";
      }
      show(row);
      applyFilters();
    }
  });
  show(current);
  applyFilters();
})();

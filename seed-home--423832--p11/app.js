"use strict";
(() => {
  const E = SeedEngine,
    J = SeedJournal,
    levels = SeedCampaign;
  const $ = (id) => document.getElementById(id),
    alpha = (i) => String.fromCharCode(65 + i);
  const actionName = (a) => (a.dir === -1 ? "↺ " : "") + alpha(a.pit);
  const key = "seed-home.journal.v1";
  let active = levels[0].id,
    books = {},
    reversed = false,
    animation = null,
    timer = 0,
    hintText = "";
  let storage = "Saved on this device";
  function button(label, callback, cls) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = label;
    if (cls) b.className = cls;
    b.onclick = callback;
    return b;
  }
  function para(text) {
    const p = document.createElement("p");
    p.className = "dlgcopy";
    p.textContent = text;
    return p;
  }
  const level = () => levels.find((l) => l.id === active),
    book = () => (books[active] ||= J.fresh(level()));
  const node = () => book().nodes[book().cursor];
  function pack() {
    return {
      version: 1,
      active,
      books: Object.fromEntries(
        Object.entries(books).map(([id, b]) => [id, J.encode(b)]),
      ),
    };
  }
  function unpack(data) {
    if (
      !data ||
      data.version !== 1 ||
      !levels.some((l) => l.id === data.active) ||
      !data.books ||
      typeof data.books !== "object" ||
      Array.isArray(data.books)
    )
      throw new Error("Unsupported journal.");
    const loaded = {};
    for (const [id, saved] of Object.entries(data.books)) {
      const l = levels.find((x) => x.id === id);
      if (!l) throw new Error("Unknown plot.");
      loaded[id] = J.decode(saved, l);
    }
    return { active: data.active, books: loaded };
  }
  function store() {
    try {
      localStorage.setItem(key, JSON.stringify(pack()));
      storage = "Saved on this device";
    } catch {
      storage = "Storage unavailable · export to keep progress";
    }
    $("storage-status").textContent = storage;
  }
  try {
    const raw = localStorage.getItem(key);
    if (raw) {
      const restored = unpack(JSON.parse(raw));
      active = restored.active;
      books = restored.books;
    }
  } catch {
    storage = "Local journal unavailable · export to keep progress";
  }
  function download(filename, data) {
    const a = document.createElement("a"),
      url = URL.createObjectURL(
        new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
      );
    a.href = url;
    a.download = filename;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
  }
  function dialog(title, ...contents) {
    $("dialog-title").textContent = title;
    $("dialog-body").replaceChildren(...contents);
    if (!$("overlay").open) $("overlay").showModal();
  }
  const close = () => $("overlay").close();
  $("close").onclick = close;
  function stop() {
    clearTimeout(timer);
    animation = null;
  }
  function jump(id) {
    stop();
    book().cursor = id;
    reversed = false;
    hintText = "";
    store();
    render();
  }
  function select(id) {
    stop();
    active = id;
    reversed = false;
    hintText = "";
    book();
    store();
    render();
    if ($("overlay").open) close();
  }
  function campaign() {
    const list = document.createElement("div");
    list.className = "list";
    levels.forEach((l, i) => {
      const b = button("", () => select(l.id));
      const label = document.createElement("span");
      label.textContent = String(i + 1).padStart(2, "0") + "   " + l.name;
      const info = document.createElement("small");
      info.textContent =
        books[l.id] && J.complete(books[l.id]) ? "Completed ✓" : l.group;
      b.append(label, info);
      b.setAttribute("aria-current", l.id === active);
      list.append(b);
    });
    dialog(
      "Campaign",
      para(
        levels.filter((l) => books[l.id] && J.complete(books[l.id])).length +
          " of " +
          levels.length +
          " plots completed. Revisit any plot to continue its journal.",
      ),
      list,
    );
  }
  function journal() {
    const b = book(),
      list = document.createElement("div");
    list.className = "list";
    b.nodes.forEach((n, i) => {
      const row = button("", () => {
        close();
        jump(i);
      });
      const label = document.createElement("span");
      label.textContent =
        i === 0
          ? "Opening board"
          : "#" +
            i +
            "   " +
            actionName(n.action) +
            "  ·  " +
            {
              won: "Harvest",
              home: "Home",
              stranded: "Stranded",
              cycle: "Cycle",
            }[n.outcome];
      const info = document.createElement("small");
      info.textContent = i === 0 ? "Start" : "from #" + n.parent;
      row.append(label, info);
      row.setAttribute("aria-current", i === b.cursor);
      list.append(row);
    });
    const actions = document.createElement("div");
    actions.className = "tools";
    if (b.cursor) actions.append(button("Replay this sow", sowTrace));
    if (["start", "home"].includes(node().outcome))
      actions.append(button("Compare choices", compareChoices));
    dialog(
      "Move log",
      para(
        "Open any recorded turn to branch from it. Previous attempts stay here. The selected turn has a dark border.",
      ),
      actions,
      list,
    );
  }
  function compareChoices() {
    const { root, graph } = E.analyse(node().state);
    const table = document.createElement("table");
    table.className = "compare";
    const head = table.createTHead().insertRow();
    for (const label of ["Sow", "Landing", "Winning lines", "Fewest turns"]) {
      const cell = document.createElement("th");
      cell.scope = "col";
      cell.textContent = label;
      head.append(cell);
    }
    const body = table.createTBody();
    for (const edge of root.edges) {
      const row = body.insertRow(),
        child = graph.get(edge.to);
      const valid = edge.outcome === "home" || edge.outcome === "won";
      const record = [
        (edge.action.dir === 1 ? "↻ " : "↺ ") + alpha(edge.action.pit),
        { stranded: "Empty pit", home: "Home", won: "Harvest", cycle: "Cycle" }[
          edge.outcome
        ],
        valid ? child.wins : 0,
        valid && child.best !== null ? 1 + child.best.length : "—",
      ];
      for (const value of record) row.insertCell().textContent = value;
    }
    dialog(
      "Compare choices",
      para(
        "Spoilers for this turn. Winning lines count distinct choices through to harvest. Fewest turns includes the sow shown. ↺ spends the single reverse token.",
      ),
      table,
      button("Back to move log", journal),
    );
  }
  function sowTrace() {
    const n = node(),
      parent = book().nodes[n.parent],
      result = E.play(parent.state, n.action, true);
    const labels = parent.state.board.map((_, i) =>
      i === parent.state.board.length - 1 ? "Home" : alpha(i),
    );
    const list = document.createElement("ol");
    list.className = "trace-list";
    for (const leg of result.legs) {
      const item = document.createElement("li"),
        title = document.createElement("strong"),
        drops = document.createElement("div");
      title.textContent =
        "Lift " +
        leg.count +
        " from " +
        labels[leg.from] +
        " · land in " +
        labels[leg.to];
      const route = [];
      for (let i = 1; i <= leg.count; i++)
        route.push(
          labels[
            (leg.from + n.action.dir * i + labels.length * leg.count) %
              labels.length
          ],
        );
      drops.textContent = route.join(" → ");
      item.append(title, drops);
      list.append(item);
    }
    const controls = document.createElement("div");
    controls.className = "tools";
    controls.append(button("Back to move log", journal));
    if (!matchMedia("(prefers-reduced-motion: reduce)").matches)
      controls.append(
        button(
          "Animate on board",
          () => {
            close();
            animate(result, n.action);
          },
          "action",
        ),
      );
    dialog(
      "Sow trace",
      para(
        (n.action.dir === 1 ? "Clockwise" : "Counterclockwise") +
          " from " +
          alpha(n.action.pit) +
          ". Each arrow follows one seed drop. " +
          {
            stranded: "The final seed landed in an empty pit.",
            home: "The final seed landed in Home.",
            won: "Every seed reached Home.",
            cycle: "The relay repeated a position.",
          }[result.outcome],
      ),
      list,
      controls,
    );
  }
  function proofPanel() {
    const start = book().nodes[0].state,
      proof = E.certificate(start);
    const states = proof.positions.length,
      attempts = proof.positions.reduce((n, s) => n + E.choices(s).length, 0);
    dialog(
      "Closed field",
      para(
        states +
          " reachable positions and " +
          attempts +
          " legal choices were checked. Every choice strands the hand or reaches another listed position. None clears the field.",
      ),
      button("Download proof", () =>
        download(level().id + "-closure.json", proof),
      ),
      button("Back to plot", close, "secondary"),
    );
  }
  function declare() {
    if (E.analyse(book().nodes[0].state).root.best) {
      hintText =
        "The opening board has a winning route. Try a different branch.";
      render();
      return;
    }
    book().declared = true;
    store();
    render();
    proofPanel();
  }
  function hint() {
    const r = E.analyse(node().state).root;
    hintText = r.best
      ? "Try pit " +
        actionName(r.best[0]) +
        ". A shortest harvest takes " +
        r.best.length +
        " more " +
        (r.best.length === 1 ? "choice." : "choices.")
      : "Every continuation from here strands. " +
        (book().cursor
          ? "Open an earlier turn in the move log."
          : "This opening has no harvest.");
    render();
  }
  function step(action) {
    if (
      animation ||
      !["start", "home"].includes(node().outcome) ||
      book().declared
    )
      return;
    hintText = "";
    const result = J.append(book(), action);
    reversed = false;
    store();
    animate(result, action);
  }
  function animate(result, action) {
    stop();
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
      render();
      return;
    }
    animation = { result, action, index: 0 };
    render();
    function advance() {
      if (!animation) return;
      if (++animation.index >= result.frames.length) {
        stop();
        render();
        return;
      }
      render();
      timer = setTimeout(
        advance,
        result.frames[animation.index].kind === "lift" ? 310 : 140,
      );
    }
    timer = setTimeout(advance, 310);
  }
  function xy(index, n) {
    const a = ((90 + ((index + 1) * 360) / n) * Math.PI) / 180;
    return [200 + 137 * Math.cos(a), 154 + 107 * Math.sin(a)];
  }
  function engraving(n) {
    const ink = "#98a482";
    let svg = '<g fill="none" stroke="' + ink + '" stroke-width=".75">';
    svg +=
      '<ellipse cx="200" cy="154" rx="139" ry="109" stroke-dasharray="2 3"/><ellipse cx="200" cy="154" rx="147" ry="116" opacity=".4"/>';
    for (let i = 0; i < n; i++) {
      const t = ((90 + ((i + 1.5) * 360) / n) * Math.PI) / 180,
        x = 200 + 137 * Math.cos(t),
        y = 154 + 107 * Math.sin(t);
      const theta =
        (Math.atan2(107 * Math.cos(t), -137 * Math.sin(t)) * 180) / Math.PI +
        (reversed || animation?.action.dir === -1 ? 180 : 0);
      svg +=
        '<g transform="translate(' +
        x +
        " " +
        y +
        ") rotate(" +
        theta +
        ')"><path d="M-6 0h12m-4 -3 4 3-4 3" stroke="#e6d4a3" stroke-width="1.35"/></g>';
    }
    // Original line engravings of leaf stalks. Mirror two botanical sprigs in the margins.
    const sprig =
      '<path d="M0 0Q9 -23 4 -48Q2 -62 7 -77"/><path d="M5 -13Q-9 -13 -10 -27Q1 -24 5 -13ZM6 -22Q18 -24 20 -37Q9 -31 6 -22ZM6 -33Q-7 -35 -8 -49Q2 -45 6 -33ZM5 -43Q16 -46 17 -61Q8 -53 5 -43ZM4 -54Q-6 -58 -5 -69Q2 -64 4 -54ZM4 -63Q12 -68 10 -80Q6 -73 4 -63Z"/>';
    for (const [x, y, rot, scale] of [
      [17, 83, -12, 0.75],
      [382, 83, 12, -0.75],
      [20, 287, 20, 0.83],
      [380, 287, -20, -0.83],
    ])
      svg +=
        '<g transform="translate(' +
        x +
        " " +
        y +
        ") rotate(" +
        rot +
        ") scale(" +
        scale +
        " " +
        Math.abs(scale) +
        ')" opacity=".7">' +
        sprig +
        "</g>";
    svg +=
      '<path d="M166 126q34 -5 68 0M176 184q24 4 48 0" opacity=".55"/></g>';
    $("engraving").innerHTML = svg;
  }
  function draw(board, focused, hand) {
    const n = board.length,
      home = n - 1,
      locked =
        Boolean(animation) ||
        book().declared ||
        !["start", "home"].includes(node().outcome);
    engraving(n);
    const fragment = document.createDocumentFragment();
    board.forEach((count, i) => {
      const b = button(
        "",
        () => step({ pit: i, dir: reversed ? -1 : 1 }),
        "pit",
      );
      const isHome = i === home,
        id = isHome ? "Home" : "Pit " + alpha(i);
      b.classList.toggle("home", isHome);
      b.classList.toggle("empty", !count && !isHome);
      b.classList.toggle("selected", focused === i);
      b.disabled = isHome || !count || locked;
      b.setAttribute(
        "aria-label",
        id + ", " + count + (count === 1 ? " seed" : " seeds"),
      );
      const [x, y] = xy(i, n);
      b.style.left = x / 4 + "%";
      b.style.top = y / 3.2 + "%";
      const name = document.createElement("span");
      name.className = "mb";
      name.textContent = isHome ? "HOME" : alpha(i);
      const pict = document.createElement("span");
      pict.className = "seeds";
      pict.setAttribute("aria-hidden", "true");
      for (let z = 0; z < Math.min(count, 6); z++) {
        const seed = document.createElement("i");
        seed.className = "seed";
        pict.append(seed);
      }
      if (count > 6) {
        const more = document.createElement("span");
        more.textContent = "+";
        pict.append(more);
      }
      const value = document.createElement("span");
      value.className = "pitnum";
      value.textContent = count;
      b.append(name, pict, value);
      fragment.append(b);
    });
    $("pits").replaceChildren(fragment);
    $("middle-title").textContent = hand !== null ? "IN HAND" : "SEEDS HOME";
    $("tally").textContent =
      hand !== null ? hand : board[home] + " / " + E.sum(node().state.board);
  }
  function render() {
    const l = level(),
      b = book(),
      n = node(),
      depth = J.lineage(b).length - 1,
      phase = n.outcome;
    const home = n.state.board.length - 1,
      terminal = !["start", "home"].includes(phase),
      idx = levels.indexOf(l);
    const frame = animation?.result.frames[animation.index],
      prev = n.parent === null ? null : b.nodes[n.parent];
    const result = prev ? E.play(prev.state, n.action) : null;
    $("level-name").textContent = l.name;
    $("plate").textContent =
      "Plot " +
      String(idx + 1).padStart(2, "0") +
      " / " +
      String(levels.length).padStart(2, "0");
    $("direction").textContent =
      reversed || animation?.action.dir === -1
        ? "↺ Counterclockwise"
        : "↻ Clockwise";
    $("board-count").textContent =
      home + " pits · " + E.sum(n.state.board) + " seeds";
    $("goal").textContent = l.diagnostic
      ? "Assess the opening board"
      : "Gather every seed in Home";
    draw(
      frame?.board || n.state.board,
      frame?.pit ?? (result ? result.legs.at(-1).to : null),
      frame?.hand ?? null,
    );
    $("turn-label").textContent =
      l.group +
      "   /   Turn " +
      String(depth + (terminal ? 0 : 1)).padStart(2, "0");
    $("status").textContent = animation
      ? frame.kind === "lift"
        ? "Lifting seeds"
        : "Sowing seeds"
      : b.declared
        ? "Field proven closed"
        : phase === "won"
          ? "Harvest complete"
          : phase === "stranded"
            ? "Stranded in " + alpha(result.legs.at(-1).to)
            : phase === "cycle"
              ? "Repeated relay"
              : phase === "home"
                ? "Landed in Home"
                : "Choose a pit";
    $("message").textContent = animation
      ? frame.kind === "lift"
        ? "Lift " + frame.hand + " from pit " + alpha(frame.pit) + "."
        : "Drop one in " +
          (frame.pit === home ? "Home" : "pit " + alpha(frame.pit)) +
          "."
      : hintText ||
        (b.declared
          ? "The opening has no winning route. Its proof covers every legal choice."
          : phase === "won"
            ? "Every seed made it home in " +
              depth +
              " turns. Revisit the move log to explore another line."
            : phase === "stranded"
              ? "The last seed fell in an empty pit. Undo this sow to try a different route."
              : phase === "cycle"
                ? "This relay repeated a position. Undo to try another route."
                : phase === "home"
                  ? result.legs.map((a) => alpha(a.from)).join(" → ") +
                    " → Home. Choose another filled pit."
                  : l.note);
    const primary = $("primary"),
      tokens = $("token-row");
    primary.replaceChildren();
    tokens.replaceChildren();
    if (animation)
      primary.append(
        button(
          "Finish sow",
          () => {
            stop();
            render();
          },
          "action",
        ),
      );
    else if (b.declared || phase === "won") {
      primary.append(
        button(
          idx + 1 < levels.length ? "Next plot →" : "Open campaign",
          () =>
            idx + 1 < levels.length ? select(levels[idx + 1].id) : campaign(),
          "action",
        ),
      );
      if (b.declared)
        primary.append(button("See proof", proofPanel, "secondary"));
    } else if (terminal)
      primary.append(button("Try another pit", () => jump(n.parent), "action"));
    else {
      if (l.diagnostic)
        primary.append(button("Declare opening impossible", declare));
      if (l.turns)
        tokens.append(
          button(
            reversed
              ? "↺ Reverse armed · cancel"
              : n.state.turns
                ? "↺ Reverse next sow"
                : "Reverse spent",
            () => {
              reversed = !reversed;
              render();
            },
            "shift",
          ),
        );
      if (tokens.firstChild) {
        tokens.firstChild.disabled = !n.state.turns;
        tokens.firstChild.setAttribute("aria-pressed", String(reversed));
      }
    }
    $("undo").disabled = Boolean(animation) || n.parent === null;
    $("hint").disabled = Boolean(animation) || terminal || b.declared;
    $("journal").disabled = Boolean(animation);
    $("storage-status").textContent = storage;
  }
  $("undo").onclick = () => jump(node().parent);
  $("hint").onclick = hint;
  $("journal").onclick = journal;
  $("campaign").onclick = campaign;
  $("save").onclick = () => download("seed-home-journal.json", pack());
  $("load").onclick = () => $("file").click();
  $("file").onchange = async (e) => {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file) return;
    try {
      const incoming = unpack(JSON.parse(await file.text()));
      dialog(
        "Import journal?",
        para(
          "Replace the journal on this device with the selected file. Export your current journal first if you want to keep it.",
        ),
        button(
          "Import",
          () => {
            stop();
            active = incoming.active;
            books = incoming.books;
            reversed = false;
            hintText = "";
            store();
            close();
            render();
          },
          "action",
        ),
        button("Cancel", close, "secondary"),
      );
    } catch {
      dialog(
        "Journal could not be read",
        para(
          "Choose a Seed Home version 1 journal with valid moves and branches.",
        ),
      );
    }
  };
  document.addEventListener("keydown", (e) => {
    if (
      e.ctrlKey ||
      e.metaKey ||
      e.altKey ||
      e.repeat ||
      $("overlay").open ||
      animation ||
      e.target.tagName === "INPUT"
    )
      return;
    const i = "abcdef".indexOf(e.key.toLowerCase());
    if (
      e.key.length === 1 &&
      i >= 0 &&
      i < level().pits.length &&
      node().state.board[i]
    )
      step({ pit: i, dir: reversed ? -1 : 1 });
    if (e.key.toLowerCase() === "z" && !$("undo").disabled) $("undo").click();
  });
  render();
})();

(() => {
  const K = Kayles;
  const $ = (id) => document.getElementById(id);
  const key = "footlight-kayles-v1";
  let game = K.fresh(),
    wins = [],
    selected = null,
    timer,
    cursor,
    storageOK = true;
  const letters = "ABCD",
    pad = (n) => String(n).padStart(2, "0");
  const cue = ([r, p, n]) =>
    letters[r] + (p + 1) + (n === 2 ? "–" + letters[r] + (p + 2) : "");
  const player = (index) =>
    game.mode === "house"
      ? ["You", "House"][index % 2]
      : ["Player 1", "Player 2"][index % 2];
  const actor = (index) => (player(index) === "You" ? "You" : player(index));
  const houseTurn = () => game.mode === "house" && game.moves.length % 2 === 1;
  const dialog = $("dialog"),
    panel = $("panel");
  function persist() {
    try {
      localStorage.setItem(key, JSON.stringify({ game, wins }));
    } catch {
      storageOK = false;
    }
  }
  try {
    const raw = localStorage.getItem(key);
    if (raw) {
      const record = JSON.parse(raw);
      game = K.decode(JSON.stringify(record.game));
      if (Array.isArray(record.wins))
        wins = [
          ...new Set(
            record.wins.filter((n) => Number.isInteger(n) && K.acts[n]),
          ),
        ];
    }
  } catch {
    /* The active game starts fresh when stored data is invalid or unavailable. */
  }
  function show(title, body) {
    clearTimeout(timer);
    panel.innerHTML = "<h2>" + title + "</h2>" + body;
    if (!dialog.open) dialog.showModal();
  }
  const action = (id, label, detail = "") =>
    '<button class="action" id="' +
    id +
    '">' +
    label +
    "<small>" +
    detail +
    "</small></button>";
  const on = (id, fn) => $(id).addEventListener("click", fn);
  function announce(message) {
    $("prompt").textContent = message;
  }
  function schedule() {
    clearTimeout(timer);
    if (!dialog.open && houseTurn() && K.best(K.at(game)))
      timer = setTimeout(() => {
        apply(K.best(K.at(game)).move);
      }, 700);
  }
  function render(message, focus) {
    const board = K.at(game),
      left = board.join("").split("1").length - 1;
    $("actName").textContent =
      pad(game.act + 1) + " / " + K.acts[game.act].name;
    $("mode").value = game.mode;
    $("counter").textContent = pad(left) + " LIGHTS LEFT";
    $("stageStatus").textContent = left ? "STAGE LIVE" : "BLACKOUT";
    $("turn").textContent = !left
      ? player(game.moves.length - 1) === "You"
        ? "You win"
        : player(game.moves.length - 1) + " wins"
      : houseTurn()
        ? "House is playing…"
        : game.mode === "duet"
          ? player(game.moves.length) + "’s turn"
          : "Your turn";
    $("banks").innerHTML = board
      .map(
        (r, i) =>
          '<div class="bank"><span class="bankTag" aria-hidden="true">' +
          letters[i] +
          '</span><div class="rail" role="group" aria-label="Bank ' +
          letters[i] +
          '">' +
          [...r]
            .map((s, j) => {
              const picked =
                selected &&
                selected[0] === i &&
                j >= selected[1] &&
                j < selected[1] + selected[2];
              return (
                '<button class="socket ' +
                (s === "0" ? "off" : "") +
                '" data-bank="' +
                i +
                '" data-pos="' +
                j +
                '" aria-label="Light ' +
                letters[i] +
                (j + 1) +
                ", " +
                (s === "1" ? "lit" : "out") +
                '" aria-pressed="' +
                !!picked +
                '" ' +
                (s === "0" || houseTurn() ? "disabled" : "") +
                '><span class="bulb"></span><span class="base"></span><span class="num">' +
                (j + 1) +
                "</span></button>"
              );
            })
            .join("") +
          "</div></div>",
      )
      .join("");
    $("commit").innerHTML = !left
      ? (game.act === K.acts.length - 1 ? "First act" : "Next act") +
        " <span>→</span>"
      : selected
        ? "Dim " + (selected[2] === 1 ? "light" : "pair") + " <span>→</span>"
        : "Dim lights <span>→</span>";
    $("commit").disabled = !!left && (!selected || houseTurn());
    announce(
      message ||
        (!left
          ? "The last light is out. Replay each cue from the sheet."
          : houseTurn()
            ? "The house is choosing its reply."
            : selected
              ? cue(selected) +
                (selected[2] === 2
                  ? " selected. Dim the pair or choose a different bulb."
                  : " selected. Add a neighbor or dim now.")
              : "Select a lit bulb. Add its neighbor to play a pair."),
    );
    const count = game.moves.length;
    $("logCount").textContent = pad(count) + " CUES";
    $("log").innerHTML = count
      ? game.moves
          .map(
            (m, i) =>
              '<div class="entry"><span>' +
              pad(i + 1) +
              " · " +
              actor(i) +
              "</span><b>" +
              cue(m) +
              "</b></div>",
          )
          .reverse()
          .join("")
      : "Your first move will appear here.";
    $("hintBtn").disabled = !left || houseTurn();
    $("completion").textContent =
      wins.length +
      " / " +
      K.acts.length +
      " ACTS WON" +
      (storageOK ? "" : " · SAVE UNAVAILABLE");
    if (focus)
      document
        .querySelector(
          '.socket[data-bank="' + focus[0] + '"][data-pos="' + focus[1] + '"]',
        )
        ?.focus();
    schedule();
  }
  function apply(move) {
    const start = K.at(game);
    if (!K.legal(start, move)) return;
    game.moves.push(move);
    selected = null;
    const board = K.at(game),
      ended = !board.some((row) => row.includes("1"));
    if (
      ended &&
      game.mode === "house" &&
      game.moves.length % 2 === 1 &&
      !wins.includes(game.act)
    )
      wins.push(game.act);
    persist();
    render();
  }
  function start(act, mode) {
    game = K.fresh(act, mode);
    selected = null;
    persist();
    dialog.close();
    render();
  }
  function propose(act, mode) {
    if (!game.moves.length || !K.best(K.at(game))) return start(act, mode);
    show(
      "Start a new game?",
      "<p>This replaces the current cue sheet. Export it first to keep a copy.</p>" +
        action("replace", "Start new game") +
        action("keep", "Keep playing"),
    );
    on("replace", () => start(act, mode));
    on("keep", () => dialog.close());
  }
  $("banks").addEventListener("click", (e) => {
    const button = e.target.closest("button.socket");
    if (!button || button.disabled) return;
    const bank = Number(button.dataset.bank),
      p = Number(button.dataset.pos);
    if (selected?.[0] === bank && selected[2] === 1 && selected[1] === p)
      selected = null;
    else if (
      selected?.[0] === bank &&
      selected[2] === 1 &&
      Math.abs(selected[1] - p) === 1
    )
      selected = [bank, Math.min(p, selected[1]), 2];
    else selected = [bank, p, 1];
    render(null, [bank, p]);
  });
  $("banks").addEventListener("keydown", (e) => {
    const b = e.target.closest(".socket");
    if (!b) return;
    const all = [...$("banks").querySelectorAll(".socket:not(:disabled)")],
      i = all.indexOf(b);
    if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
      e.preventDefault();
      all[
        (i + (e.key === "ArrowRight" ? 1 : -1) + all.length) % all.length
      ]?.focus();
    }
    if (e.key === "Escape") {
      selected = null;
      render(null, [Number(b.dataset.bank), Number(b.dataset.pos)]);
    }
  });
  on("commit", () => {
    if (!K.best(K.at(game))) propose((game.act + 1) % K.acts.length, game.mode);
    else if (selected && !houseTurn()) apply(selected);
  });
  on("closeBtn", () => dialog.close());
  dialog.addEventListener("close", schedule);
  on("rulesBtn", () =>
    show(
      "How to play",
      '<ol><li>Choose one lit bulb, or two lit neighbors in the same bank.</li><li>Press <b>Dim</b> to commit. Empty sockets stay in place and break adjacency.</li><li>Whoever dims the final bulb wins. Beat the house to mark an act complete.</li></ol><p class="quiet">Use Tab or ← / → to reach a bulb, Space or Enter to select, then Tab to Dim. Escape clears a selection or closes this sheet.</p>',
    ),
  );
  on("actsBtn", () => {
    show(
      "Choose an act",
      K.acts
        .map((a, i) =>
          action(
            "act" + i,
            pad(i + 1) + "  " + a.name,
            (wins.includes(i) ? "✓  " : "") + a.rows.join(" · "),
          ),
        )
        .join("") +
        '<p class="quiet">Win against the house to mark an act. All six are open to rehearsal.</p>',
    );
    K.acts.forEach((_, i) => on("act" + i, () => propose(i, game.mode)));
  });
  $("mode").addEventListener("change", (e) => {
    const mode = e.target.value;
    e.target.value = game.mode;
    propose(game.act, mode);
  });
  function proof(board) {
    const parts = K.runs(board),
      labels = parts.map((part) => part.value);
    return (
      '<div class="proof">' +
      (labels.join(" ⊕ ") || "0") +
      " = " +
      K.value(board) +
      "</div>"
    );
  }
  on("hintBtn", () => {
    const b = K.at(game),
      parts = K.runs(b);
    show(
      "A nudge",
      "<p>Dark sockets divide the board into independent runs. Their lengths now are <b>" +
        parts.map((p) => p.length).join(", ") +
        "</b>.</p><p>Each length has a Grundy value. A move that leaves their bitwise XOR at zero hands the opponent a losing position.</p>" +
        action("math", "Show the values"),
    );
    on("math", () => {
      show(
        "Read the position",
        proof(b) +
          "<p>" +
          (K.value(b)
            ? "There is a move to zero. Try splitting one run."
            : "Every legal move gives a perfect opponent a winning reply.") +
          "</p>" +
          action("reveal", "Reveal a legal cue"),
      );
      on("reveal", () => {
        const option = K.best(b);
        selected = option.move;
        dialog.close();
        render(
          "Hint: " +
            cue(selected) +
            " leaves XOR " +
            option.after +
            ". Dim to play it.",
        );
      });
    });
  });
  function download() {
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(game, null, 2)], { type: "application/json" }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "kayles-act-" + pad(game.act + 1) + ".json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1500);
  }
  function diagram(board) {
    return (
      '<div class="replayState" aria-label="Live bulbs and empty sockets">' +
      board
        .map(
          (r, i) =>
            letters[i] + "  " + r.replaceAll("1", "●").replaceAll("0", "·"),
        )
        .join("\n") +
      "</div>"
    );
  }
  function reviewCue() {
    const move = game.moves[cursor - 1],
      b = K.at(game, cursor - 1),
      result = K.inspect(b, move);
    const { left, right, removedFrom } = result,
      old = removedFrom.length;
    const note = result.missed
      ? "A forced win slipped away. The next player can reach zero."
      : result.after === 0
        ? "This cue leaves zero. Perfect replies keep the last light within reach."
        : "The board began at zero. Against perfect replies, every cue here loses.";
    const compare = result.alternative
      ? "<p>Compare <b>" +
        cue(result.alternative) +
        "</b>, which hands the next player XOR 0.</p>" +
        action("alternateLine", "Play out the alternative")
      : "";
    show(
      "Cue " + pad(cursor) + " analysis",
      "<p><b>" +
        actor(cursor - 1) +
        " · " +
        cue(move) +
        "</b></p><p>" +
        note +
        "</p><p>Bank " +
        letters[move[0]] +
        " had a run of " +
        old +
        ". This cue leaves " +
        left +
        " on its left and " +
        right +
        ' on its right.</p><div class="proof">Run G(' +
        old +
        ") = " +
        removedFrom.value +
        "<br>Split G(" +
        left +
        ") ⊕ G(" +
        right +
        ") = " +
        (K.grundy(left) ^ K.grundy(right)) +
        "<br>Whole board " +
        result.before +
        " → " +
        result.after +
        "</div>" +
        compare +
        action("actualLine", "Play out the recorded cue") +
        action("backReplay", "Back to replay"),
    );
    if (result.alternative)
      on("alternateLine", () => lineReview(b, result.alternative, true));
    on("actualLine", () => lineReview(b, move, false));
    on("backReplay", () => replay());
  }
  function lineReview(before, move, alternative) {
    const start = K.play(before, move),
      line = K.continuation(start);
    const title = alternative ? "Alternative line" : "Recorded cue line";
    show(
      title,
      "<p>Starting with <b>" +
        actor(cursor - 1) +
        " · " +
        cue(move) +
        '</b>. Both players then choose a winning move whenever one exists. Your saved sheet stays in place.</p><label for="lineStep">Reply <b id="lineLabel"></b> of ' +
        line.length +
        '</label><input id="lineStep" type="range" min="0" max="' +
        line.length +
        '" value="0"><div id="lineBoard"></div>' +
        action("backAnalysis", "Back to cue analysis"),
    );
    function draw() {
      const step = Number($("lineStep").value);
      const position = line.slice(0, step).reduce(K.play, start);
      const label = step
        ? actor(cursor + step - 1) + " · " + cue(line[step - 1])
        : "After " + cue(move);
      const winner =
        step === line.length
          ? " · " +
            player(cursor - 1 + step) +
            (player(cursor - 1 + step) === "You" ? " win" : " wins")
          : "";
      $("lineLabel").textContent = step;
      $("lineBoard").innerHTML =
        diagram(position) +
        "<p><strong>" +
        label +
        winner +
        "</strong></p>" +
        proof(position);
    }
    $("lineStep").oninput = draw;
    draw();
    on("backAnalysis", reviewCue);
  }
  function replay(message = "") {
    cursor = Math.max(
      0,
      Math.min(game.moves.length, cursor ?? game.moves.length),
    );
    const turningPoint = K.firstMiss(game);
    show(
      "Replay & files",
      '<label for="scrub">Cue <b id="step"></b> of ' +
        game.moves.length +
        '</label><input type="range" min="0" max="' +
        game.moves.length +
        '" value="' +
        cursor +
        '" id="scrub"><div id="scene"></div>' +
        action("analyse", "Analyze this cue") +
        (turningPoint
          ? action("swing", "Find first missed win", "Cue " + pad(turningPoint))
          : "") +
        action("resume", "Return to game") +
        action("save", "Export cue file", "JSON ↓") +
        action("load", "Import cue file", "JSON ↑") +
        action("restart", "Restart this act") +
        '<p class="msg" id="fileStatus" role="status"></p>',
    );
    function scene() {
      const b = K.at(game, cursor),
        mv = cursor ? game.moves[cursor - 1] : null;
      $("analyse").disabled = cursor === 0;
      $("resume").textContent =
        cursor === game.moves.length
          ? "Return to game"
          : "Rewind to cue " + cursor + "…";
      $("step").textContent = cursor;
      $("scene").innerHTML =
        diagram(b) +
        "<p>" +
        (mv ? actor(cursor - 1) + " · " + cue(mv) : "Opening position") +
        "</p>" +
        proof(b);
    }
    scene();
    $("fileStatus").textContent = message;
    on("analyse", reviewCue);
    if (turningPoint)
      on("swing", () => {
        cursor = turningPoint;
        reviewCue();
      });
    $("scrub").addEventListener("input", (e) => {
      cursor = Number(e.target.value);
      scene();
    });
    on("resume", () => {
      if (cursor === game.moves.length) {
        dialog.close();
        return;
      }
      const later = game.moves.length - cursor;
      show(
        "Rewind to cue " + cursor + "?",
        "<p>Rewinding removes " +
          later +
          " later " +
          (later === 1 ? "cue" : "cues") +
          " from this sheet. Export the complete line first if you want to keep it.</p>" +
          action("exportBefore", "Export complete line", "JSON ↓") +
          action(
            "rewind",
            "Rewind and discard " +
              later +
              " " +
              (later === 1 ? "cue" : "cues"),
          ) +
          action("cancelRewind", "Keep the complete line"),
      );
      on("exportBefore", download);
      on("cancelRewind", () => replay());
      on("rewind", () => {
        game.moves = game.moves.slice(0, cursor);
        selected = null;
        persist();
        dialog.close();
        render();
      });
    });
    on("restart", () => propose(game.act, game.mode));
    on("save", download);
    on("load", () => $("file").click());
  }
  on("replayBtn", () => {
    cursor = game.moves.length;
    replay();
  });
  $("file").addEventListener("change", async (e) => {
    const file = e.target.files[0];
    e.target.value = "";
    if (!file) return;
    try {
      if (file.size > 12000) throw Error("Cue file exceeds the 12 KB limit.");
      const imported = K.decode(await file.text());
      game = imported;
      selected = null;
      persist();
      cursor = game.moves.length;
      render();
      replay("Cue file loaded.");
    } catch (err) {
      replay(err.message);
    }
  });
  render();
})();

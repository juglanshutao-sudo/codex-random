import { debrief, notation, ranking, showVariation } from "./analysis.js";
import {
  NAMES,
  coord,
  slides,
  seals,
  play,
  winner,
  analyze,
  choose,
  openCount,
} from "./engine.js";
import { CHARTS, STUDIES, chartFor } from "./charts.js";
import { readRecord, fresh } from "./record.js";
import { drawPlate } from "./plate.js";
const $ = (id) => document.getElementById(id),
  saveKey = "island-after.v1";
const names = {
  coral: "Coral only",
  tide: "Tide only",
  shared: "Shared",
  stranded: "Unreachable",
};
let { record, states, chart } = readRecord(fresh());
let baseSave = null;
let cursor = 0,
  pending = null,
  overlay = false,
  focus = states[0].pieces[0],
  timer = null,
  hint = false,
  notice = "";
function savedView(data) {
  try {
    const view = JSON.parse(sessionStorage.getItem(saveKey));
    if (view && view.base === baseSave) return view;
  } catch {
    // A missing or unreadable tab view leaves the shared game's position intact.
  }
  return data;
}
function restore() {
  try {
    baseSave = localStorage.getItem(saveKey);
    const data = baseSave === null ? { record } : JSON.parse(baseSave);
    const loaded = readRecord(data.record);
    const view = savedView(data);
    ({ record, states, chart } = loaded);
    cursor = Number.isInteger(view.cursor)
      ? Math.max(0, Math.min(view.cursor, states.length - 1))
      : states.length - 1;
    const state = states[cursor];
    if (cursor === record.moves.length && slides(state).includes(view.pending))
      pending = view.pending;
    overlay = view.overlay === true;
    focus = pending ?? state.pieces[state.turn];
  } catch {
    notice = "Saved game could not be read. A fresh chart is open.";
  }
}
function saveView() {
  try {
    sessionStorage.setItem(
      saveKey,
      JSON.stringify({ base: baseSave, cursor, pending, overlay }),
    );
  } catch {
    notice = "This tab could not save its view for reload.";
  }
}
function save({ navigatorReply = false } = {}) {
  try {
    // Returning to Live can restart a reply after another tab has begun a game.
    if (navigatorReply && localStorage.getItem(saveKey) !== baseSave) return;
    const raw = JSON.stringify({ record, cursor, pending, overlay });
    localStorage.setItem(saveKey, raw);
    baseSave = raw;
    saveView();
  } catch {
    notice = "Local storage is unavailable. Use Record file to save a copy.";
  }
}
function install(value) {
  const loaded = readRecord(value);
  ({ record, states, chart } = loaded);
  cursor = record.moves.length;
  pending = null;
  focus = states[cursor].pieces[states[cursor].turn];
  hint = false;
  notice = "";
  save();
  render();
}
const grid = $("grid");
const axis = (el, labels) => {
  document.querySelector(el).innerHTML = labels
    .map((x) => "<span>" + x + "</span>")
    .join("");
};
axis(".letters", [..."ABCDEFG"]);
axis(".numbers", [..."1234567"]);
const tileButtons = Array.from({ length: 49 }, (_, i) => {
  const b = document.createElement("button");
  b.type = "button";
  b.id = "cell-" + i;
  b.onclick = () => activate(i);
  b.onfocus = () => {
    focus = i;
    for (const tile of tileButtons) tile.tabIndex = tile === b ? 0 : -1;
  };
  b.onkeydown = (e) => {
    const dx = { ArrowLeft: -1, ArrowRight: 1 }[e.key],
      dy = { ArrowUp: -1, ArrowDown: 1 }[e.key];
    if (dx !== undefined || dy !== undefined) {
      e.preventDefault();
      const x = Math.max(0, Math.min(6, (i % 7) + (dx ?? 0))),
        y = Math.max(0, Math.min(6, Math.floor(i / 7) + (dy ?? 0)));
      tileButtons[y * 7 + x].focus();
    }
    if (e.key === "Escape" && pending !== null) {
      pending = null;
      notice = "";
      save();
      render();
    }
  };
  grid.append(b);
  return b;
});
const piece = (i) =>
  '<span aria-hidden="true" class="piece ' +
  (i === 0 ? "coral" : "tide") +
  '"></span>';
const isAI = () => record.mode === "solo" && states[cursor].turn === 1;
function commit(m) {
  const s = states.at(-1);
  states.push(play(s, m));
  record.moves.push(m);
  cursor = record.moves.length;
  pending = null;
  hint = false;
  notice = "";
  save({ navigatorReply: record.mode === "solo" && s.turn === 1 });
  render();
}
function activate(i) {
  const s = states[cursor];
  if (cursor !== record.moves.length || winner(s) !== null || isAI()) return;
  if (pending === null) {
    if (!slides(s).includes(i)) {
      notice =
        i === s.pieces[s.turn]
          ? "Your beacon is selected. Choose a marked square."
          : "Choose a marked square on an open line.";
      render();
      return;
    }
    pending = i;
    notice = "";
    save();
    render();
    return;
  }
  if (!seals(s, pending).includes(i)) {
    notice = "Choose a cross to seal, or choose another slide.";
    render();
    return;
  }
  commit({ to: pending, seal: i });
}
function locate(n) {
  cursor = Math.max(0, Math.min(n, record.moves.length));
  pending = null;
  notice = "";
  hint = false;
  focus = states[cursor].pieces[states[cursor].turn];
  saveView();
  render();
}
function render() {
  clearTimeout(timer);
  const s = states[cursor],
    live = cursor === record.moves.length,
    won = winner(s),
    finished = won !== null,
    computer = live && !finished && isAI(),
    study = STUDIES[record.chart];
  const legal =
    live && !finished && !computer
      ? pending === null
        ? slides(s)
        : seals(s, pending)
      : [];
  const visible = s.pieces.slice();
  if (pending !== null) visible[s.turn] = pending;
  const a = analyze({ ...s, pieces: visible });
  const current = finished ? won : s.turn,
    last = record.moves[cursor - 1];
  $("chartname").textContent = chart.name;
  $("chartmeta").textContent = "7 × 7  /  " + (study ? "STUDY" : "CHART");
  drawPlate($("drawing"), s.terrain);
  tileButtons.forEach((b, i) => {
    const side = visible.indexOf(i),
      available = legal.includes(i),
      owner = a.owners[i];
    b.className = [
      "tile",
      s.terrain[i] === "." ? "land" : "water",
      available ? "legal" : "",
      overlay && owner ? "tint-" + owner : "",
      last?.seal === i ? "lastseal" : "",
      pending !== null && i === s.pieces[s.turn] ? "origin" : "",
    ]
      .filter(Boolean)
      .join(" ");
    b.tabIndex = i === focus ? 0 : -1;
    const label =
      side !== -1
        ? NAMES[side] + " beacon"
        : s.terrain[i] === "#"
          ? "sea"
          : s.terrain[i] === "x"
            ? "sealed"
            : "land";
    b.setAttribute(
      "aria-label",
      coord(i) +
        ", " +
        label +
        (available ? ", legal " + (pending === null ? "slide" : "seal") : "") +
        (overlay && owner ? ", " + names[owner] : "") +
        (last?.seal === i ? ", most recent seal" : ""),
    );
    b.innerHTML =
      side !== -1
        ? piece(side)
        : available
          ? pending === null
            ? '<i class="dot"></i>'
            : '<span class="seal">×</span>'
          : "";
  });
  $("turnnum").textContent =
    (live ? "TURN " : "REPLAY ") +
    String(cursor + (finished || !live ? 0 : 1)).padStart(2, "0");
  $("modebadge").textContent = study
    ? "ENDGAME STUDY"
    : record.mode === "solo"
      ? "SOLO GAME"
      : "TWO PLAYERS";
  $("badge").innerHTML = piece(current);
  $("turnheading").textContent = finished
    ? NAMES[won] + " wins"
    : !live
      ? "Review position"
      : computer
        ? "Tide is thinking"
        : pending === null
          ? NAMES[current] + " to move"
          : "Seal a square";
  $("instruction").textContent = finished
    ? NAMES[s.turn] +
      " has no legal slide. " +
      (study && won === 0 ? "Study solved. " : "") +
      "Review the game in the move log."
    : !live
      ? "Position after " +
        cursor +
        " completed " +
        (cursor === 1 ? "turn" : "turns") +
        ". Use Live to resume."
      : computer
        ? "The navigator is choosing a slide and seal."
        : pending === null
          ? "Move the " +
            NAMES[current].toLowerCase() +
            " beacon from " +
            coord(s.pieces[current]) +
            " to any marked square."
          : "From " +
            coord(pending) +
            ", choose a marked square to flood permanently.";
  $("steps").hidden = !live || finished;
  $("step1").className = pending === null ? "on" : "";
  $("step2").className = pending !== null ? "on" : "";
  $("cancel").hidden = pending === null;
  $("legend").textContent = !live
    ? "Replay position"
    : finished
      ? "Final position"
      : computer
        ? "Navigator’s turn"
        : pending === null
          ? "Legal slide"
          : "Legal seal";
  $("legendmark").className =
    "sample " + (legal.length ? (pending === null ? "dot" : "seal") : "");
  $("legendmark").textContent = pending === null ? "" : "×";
  $("lastkey").hidden = !last;
  $("lastkey").textContent = last ? "Last seal " + coord(last.seal) : "";
  $("open").textContent = openCount(s) + " open cells";
  $("regionnote").textContent =
    a.islands.length +
    " connected " +
    (a.islands.length === 1 ? "island" : "islands") +
    " · reachable open cells";
  $("overlay").setAttribute("aria-pressed", String(overlay));
  $("overlay").textContent = overlay ? "Hide overlay" : "Show on chart";
  $("bar").innerHTML = Object.entries(a.counts)
    .filter(([, v]) => v > 0)
    .map(([k, v]) => '<span class="' + k + '" style="flex:' + v + '"></span>')
    .join("");
  $("counts").innerHTML = Object.entries(a.counts)
    .filter(([k, v]) => k !== "stranded" || v)
    .map(
      ([k, v]) =>
        '<span><i class="' +
        k +
        '"></i>' +
        names[k] +
        " <b>" +
        v +
        "</b></span>",
    )
    .join("");
  $("log").replaceChildren();
  if (!record.moves.length) $("log").textContent = "No moves yet.";
  record.moves.forEach((m, k) => {
    const before = states[k];
    const b = document.createElement("button");
    b.className = cursor === k + 1 ? "current" : "";
    b.innerHTML =
      "<span>" +
      String(k + 1).padStart(2, "0") +
      " &nbsp; " +
      NAMES[before.turn] +
      "</span><span>" +
      coord(before.pieces[before.turn]) +
      " → " +
      coord(m.to) +
      " &nbsp; × " +
      coord(m.seal) +
      "</span>";
    b.onclick = () => locate(k + 1);
    $("log").append(b);
  });
  if (live) $("log").scrollTop = $("log").scrollHeight;
  $("replaylabel").textContent = cursor + " / " + record.moves.length;
  $("prev").disabled = cursor === 0;
  $("next").disabled = live;
  $("live").disabled = live;
  $("tablebtn").hidden =
    finished || openCount(s) > 8 || computer || pending !== null;
  $("tablebtn").onclick = () => showVariation(dialog, s, record.moves[cursor]);
  $("debrief").hidden = !finished;
  if (finished) renderDebrief();
  $("studyinfo").hidden = !study || finished || !live || computer;
  if (study && !finished && live) {
    $("studyinfo").innerHTML = '<button id="hint">Hint</button><span></span>';
    let guidance = study.note + ". Win against the navigator.";
    if (hint) {
      if (pending !== null) {
        const best = ranking(s).find(({ move }) => move.to === pending);
        guidance =
          "From " +
          coord(pending) +
          ", try sealing " +
          coord(best.move.seal) +
          ". " +
          (best.value > 0
            ? "This slide can force a win."
            : "Tide can answer every seal from here.");
      } else if (cursor === 0) guidance = study.hint;
      else guidance = "From here, try " + notation(s, ranking(s)[0].move) + ".";
    }
    $("studyinfo").lastChild.textContent = guidance;
    $("hint").onclick = () => {
      hint = !hint;
      render();
    };
  }
  $("notice").textContent = notice;
  if (computer)
    timer = setTimeout(() => {
      const m = choose(s);
      if (m) commit(m);
    }, 240);
}
function renderDebrief() {
  const { separation, endgame, slip } = debrief(states, record.moves);
  $("recap").replaceChildren();
  function moment(text, position) {
    const element = document.createElement(position === null ? "p" : "button");
    element.textContent = text;
    if (position !== null) element.onclick = () => locate(position);
    $("recap").append(element);
  }
  if (separation === -1)
    moment("Both beacons finished on the same island.", null);
  else if (separation === 0)
    moment("The beacons began on separate islands.", 0);
  else
    moment(
      "Turn " +
        separation +
        " · " +
        coord(record.moves[separation - 1].seal) +
        " split the beacons onto different islands.",
      separation,
    );
  if (slip >= 0)
    moment(
      "Before turn " +
        (slip + 1) +
        " · " +
        NAMES[states[slip].turn] +
        " had a winning alternative.",
      slip,
    );
  else if (endgame >= 0)
    moment(
      "Before turn " +
        (endgame + 1) +
        " · examine the first fully solved position.",
      endgame,
    );
  else moment("The game ended before the eight-cell endgame.", null);
}
$("overlay").onclick = () => {
  overlay = !overlay;
  saveView();
  render();
};
$("cancel").onclick = () => {
  focus = states[cursor].pieces[states[cursor].turn];
  pending = null;
  notice = "";
  save();
  render();
  tileButtons[focus].focus();
};
$("prev").onclick = () => locate(cursor - 1);
$("next").onclick = () => locate(cursor + 1);
$("live").onclick = () => locate(record.moves.length);
function dialog(title, html) {
  $("dlgtitle").textContent = title;
  $("dlgcontent").innerHTML = html;
  $("dialog").showModal();
}
$("close").onclick = () => $("dialog").close();
$("rules").onclick = () =>
  dialog(
    "How to play",
    "<ol><li><b>Slide.</b> Move your beacon along an open row, column or diagonal. You must move at least one square.</li><li><b>Seal.</b> From the landing square, select another square on a clear straight line. It becomes water. You may seal the cell you left, or pass through it.</li><li><b>Outlast.</b> Play alternates. The first player unable to slide loses. Neither beacon can cross water or the other beacon.</li></ol><hr><p><b>Territory</b> counts empty cells each beacon can reach over several slides with the other beacon stationary. Separation alone does not end play.</p><p><b>Keyboard</b> Tab to the chart, explore with the arrows, and use Enter or Space to choose. Escape cancels a pending slide.</p>",
  );
$("new").onclick = () => {
  const opts = (group) =>
    Object.entries(group)
      .map(([key, v]) => '<option value="' + key + '">' + v.name + "</option>")
      .join("");
  dialog(
    "New game",
    '<label class="dlg-label" for="pickchart">CHART</label><select id="pickchart"><optgroup label="Islands">' +
      opts(CHARTS) +
      '<option value="seed">Seeded sounding</option></optgroup><optgroup label="Guided endgames">' +
      opts(STUDIES) +
      '</optgroup></select><p id="chartnote"></p><div id="seedarea" hidden><label class="dlg-label" for="seed">CHART SEED · 0 TO 999999</label><input id="seed" type="number" min="0" max="999999" step="1"></div><label class="dlg-label" for="mode">PLAYERS</label><select id="mode"><option value="solo">Solo · Coral vs navigator</option><option value="duet">Two players · pass and play</option></select><button class="dark" id="start">Start game</button>',
  );
  $("pickchart").value = record.chart;
  $("mode").value = record.mode;
  $("seed").value = record.seed;
  function update() {
    const pick = $("pickchart").value;
    $("seedarea").hidden = pick !== "seed";
    $("chartnote").textContent = chartFor(
      pick,
      pick === "seed" ? record.seed : 0,
    ).note;
    $("mode").disabled = !!STUDIES[pick];
    if (STUDIES[pick]) $("mode").value = "solo";
  }
  $("pickchart").onchange = update;
  update();
  $("start").onclick = () => {
    if (
      $("pickchart").value === "seed" &&
      (!$("seed").value || !$("seed").reportValidity())
    )
      return;
    const val = fresh(
      $("pickchart").value,
      $("mode").value,
      $("pickchart").value === "seed" ? Number($("seed").value) : 1,
    );
    $("dialog").close();
    install(val);
  };
};
$("filemenu").onclick = () => {
  dialog(
    "Game record",
    '<p>Save the chart, players and move list as a replayable JSON file. Opening a file resumes that game.</p><div class="dlg-row"><button id="export">Save JSON</button><button id="import">Open JSON</button></div><p id="fileerror" role="status"></p>',
  );
  $("export").onclick = () => {
    const blob = new Blob([JSON.stringify(record, null, 2)], {
        type: "application/json",
      }),
      url = URL.createObjectURL(blob),
      a = document.createElement("a");
    a.href = url;
    a.download = "island-after-" + record.chart + ".json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  $("import").onclick = () => $("importfile").click();
};
$("importfile").onchange = async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  try {
    if (file.size > 65536) throw Error("Record exceeds 64 KB");
    const data = JSON.parse(await file.text());
    install(data);
    $("dialog").close();
  } catch (err) {
    $("fileerror").textContent = "Could not open record. " + err.message;
  }
  e.target.value = "";
};
restore();
render();

const byId = id => document.getElementById(id);
function el(tag, text = "", cls = "") {
  const node = document.createElement(tag);
  node.textContent = text;
  if (cls) node.className = cls;
  return node;
}
const editor = byId("editor");
let sheets, packet, chosen, raceCopy, rulingTarget, generation = 0;
const inputs = {};
for (const [key, title] of [["starts", "Start groups"], ["entries", "Entries and local PN"], ["finishes", "Finish observations"]]) {
  const block = el("div", "", "sheet-edit");
  const label = el("label", title);
  const area = el("textarea");
  area.id = key;
  label.htmlFor = key;
  const file = el("input");
  file.type = "file";
  file.accept = ".csv,text/csv";
  file.setAttribute("aria-label", "Load " + title + " CSV");
  file.addEventListener("change", async () => {
    if (file.files[0]) area.value = await file.files[0].text();
  });
  block.append(label, file, area);
  byId("sheets").append(block);
  inputs[key] = area;
}
function details(row) {
  const box = byId("receipt");
  box.replaceChildren();
  byId("boat").textContent = row?.boat || row?.sail || "Select a boat";
  byId("identity").textContent = row ? [row.sail, row.group ? row.group + " start" : ""].filter(Boolean).join("  ·  ") : "";
  if (!row) return;
  box.append(el("p", row.reason || ((row.tied ? "Tied " : "") + "place " + row.place + "  ·  " + row.corrected + " s"),
    row.reason ? "result hold" : "result"));
  const dl = el("dl");
  const values = [["Group start (UTC)", row.start], ["Local PN", row.pn], ["Actual laps", row.laps], ["Elapsed (s)", row.elapsed]];
  if (!row.reason) values.push(["Lap multiplier", row.factor], ["Normalized (s)", row.normalized]);
  for (const [key, value] of values) dl.append(el("dt", key), el("dd", value || "—"));
  box.append(dl);
  if (!row.reason) {
    box.append(el("h3", "Correction"));
    box.append(el("div", row.elapsed + " × " + row.factor + " × 1000/" + row.pn + " = " + row.exact + " s", "trace"));
  }
  box.append(el("h3", "Finish sheet"));
  for (const obs of row.observations) {
    const record = el("div", "", "obs");
    record.append(el("b", "Record " + obs.record + "  ·  " + (obs.status || "blank code") + (obs.line ? "  ·  line " + obs.line : "")),
      document.createTextNode((obs.finish || "No finish time") + "  ·  " + (obs.laps || "—") + " laps"));
    if (row.ruling_state === "applied") {
      const selected = row.rulings.at(-1).selected === obs.record;
      record.append(el("b", selected ? "Used for scoring" : "Set aside"));
    }
    box.append(record);
  }
  if (!row.observations.length) box.append(el("p", "No matching sail on the finish sheet.", "obs"));
  if (row.rulings.length) {
    box.append(el("h3", "Ruling history · " + row.ruling_state));
    row.rulings.forEach((ruling, index) => {
      const history = el("div", "", "history-item");
      const picked = ruling.selected === null ? "Withdrawn" : "Record " + ruling.selected;
      history.append(el("strong", (index + 1) + ". " + picked + " · " + ruling.officer), document.createTextNode(ruling.reason));
      const prior = el("details");
      prior.append(el("summary", "Evidence at decision"));
      prior.append(el("p", ruling.recorded_at + " · " + ruling.source_id.slice(0, 12)));
      for (const old of ruling.snapshot) {
        prior.append(el("p", "#" + old.record + " · " + old.sail + " · " + (old.finish || "—") + " · " + old.laps + " laps · " + old.status));
      }
      history.append(prior);
      box.append(history);
    });
  }
  if (row.observations.length > 1 || row.ruling_state === "stale") {
    const button = el("button", row.rulings.length ? "Review ruling" : "Resolve observations", "ruling-action");
    button.addEventListener("click", () => showRuling(row));
    box.append(button);
  }
}
function render() {
  const result = packet.result;
  byId("summary").replaceChildren(el("strong", result.scored + " scored"), el("b", "/"), el("span", result.held + " held"));
  byId("policy-note").textContent = (result.mode === "average" ?
    "Common laps: " + (result.common || "—") : "Course: " + result.course_laps + " laps") + "  ·  Half-up rounding";
  const view = byId("order").value;
  let rows = result.rows.slice();
  if (view === "held") rows = rows.filter(row => row.reason);
  if (view === "line") rows.sort((a, b) => (parseInt(a.line) || Infinity) - (parseInt(b.line) || Infinity));
  if (!rows.some(row => row.sail === chosen)) chosen = rows[0]?.sail;
  const body = byId("rows");
  body.replaceChildren();
  for (const row of rows) {
    const tr = el("tr");
    if (row.sail === chosen) tr.className = "chosen";
    const button = el("button", row.boat || row.sail, "boat-link");
    button.setAttribute("aria-pressed", String(row.sail === chosen));
    button.append(el("small", row.sail));
    button.addEventListener("click", () => {
      chosen = row.sail;
      for (const line of body.children) {
        line.classList.toggle("chosen", line === tr);
        line.querySelector("button").setAttribute("aria-pressed", String(line === tr));
      }
      details(row);
      if (matchMedia("(max-width:680px)").matches) byId("audit").focus();
    });
    const boat = el("td"); boat.append(button);
    tr.append(el("td", row.place ? (row.tied ? "=" : "") + row.place : "—"), boat,
      el("td", row.line || "—"), el("td", row.corrected || "Held", row.reason ? "num hold" : "num"));
    body.append(tr);
  }
  byId("empty").hidden = rows.length > 0;
  details(rows.find(row => row.sail === chosen));
}
function exportsEnabled(enabled) {
  byId("save-copy").disabled = byId("csv").disabled = byId("txt").disabled = !enabled;
}
async function calculate(candidate, editing = false, opened = null, newRulings = null) {
  const token = ++generation;
  const mode = document.querySelector('[name="mode"]:checked').value;
  const copy = opened || {format: "yardstick-race/1", sheets: candidate, mode,
    rulings: newRulings ?? raceCopy?.rulings ?? [],
    precision: byId("precision").value, course_laps: mode === "ordinary" ? Number(byId("course").value) : 3};
  if (!opened) byId("course-box").hidden = mode !== "ordinary";
  byId("alert").hidden = true;
  exportsEnabled(false);
  try {
    const response = await fetch("/score", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify(copy)});
    const fresh = await response.json();
    if (token !== generation) return;
    if (!response.ok) throw Error(fresh.error || "Scoring failed.");
    sheets = copy.sheets;
    raceCopy = copy;
    if (opened) {
      document.querySelector('[name="mode"][value="' + fresh.result.mode + '"]').checked = true;
      byId("precision").value = fresh.result.precision;
      byId("course").value = fresh.result.course_laps;
      byId("course-box").hidden = fresh.result.mode !== "ordinary";
      byId("race-label").textContent = "Reopened race copy";
    }
    packet = fresh;
    if (newRulings && byId("order").value === "held" && !fresh.result.rows.find(row => row.sail === chosen)?.reason) {
      byId("order").value = "place";
    }
    render();
    exportsEnabled(true);
    if (newRulings) {
      byId("race-label").textContent = "Local race sheets";
      byId("ruling").close();
    }
    if (editing) {
      byId("race-label").textContent = "Local race sheets";
      editor.close();
    }
  } catch (error) {
    if (token !== generation) return;
    const target = byId(newRulings ? "ruling-error" : editing ? "edit-error" : "alert");
    target.textContent = error.message;
    target.hidden = false;
    if ((editing || opened || newRulings) && packet) exportsEnabled(true);
    if (!editing && !opened && !newRulings) {
      packet = null;
      byId("rows").replaceChildren();
      byId("summary").textContent = "Race sheets need attention.";
      byId("policy-note").textContent = "";
      details(null);
    }
  }
}
byId("policy").addEventListener("change", () => calculate(sheets));
byId("policy").addEventListener("submit", event => event.preventDefault());
byId("order").addEventListener("change", () => { if (packet) render(); });
byId("open-inputs").addEventListener("click", () => {
  for (const [key, area] of Object.entries(inputs)) area.value = sheets?.[key] || "";
  for (const file of editor.querySelectorAll('input[type="file"]')) file.value = "";
  byId("edit-error").textContent = "";
  editor.showModal();
});
for (const id of ["close", "cancel"]) byId(id).addEventListener("click", () => editor.close());
byId("sheets-form").addEventListener("submit", event => {
  event.preventDefault();
  calculate(Object.fromEntries(Object.entries(inputs).map(([key, area]) => [key, area.value])), true);
});
function showRuling(row) {
  rulingTarget = row;
  byId("ruling-form").reset();
  byId("ruling-error").textContent = "";
  byId("ruling-sail").textContent = (row.boat || row.sail) + " · " + row.sail;
  const list = byId("ruling-record");
  byId("ruling-preview").textContent = "";
  list.replaceChildren(new Option("Choose an observation", "", true, true));
  if (row.observations.length > 1) {
    for (const o of row.observations) {
      list.add(new Option("Record " + o.record + " · " + o.status + " · " + (o.finish.split("T").at(-1) || "—") + " · " + o.laps + " laps", o.record));
    }
  }
  if (row.rulings.length) list.add(new Option("Withdraw the previous selection", "withdraw"));
  byId("ruling").showModal();
}
byId("ruling-record").addEventListener("change", event => {
  const picked = rulingTarget.observations.find(o => String(o.record) === event.target.value);
  byId("ruling-preview").textContent = picked ? "Recorded finish: " + (picked.finish || "—") : "";
});
byId("ruling-close").addEventListener("click", () => byId("ruling").close());
byId("ruling-form").addEventListener("submit", event => {
  event.preventDefault();
  const pick = byId("ruling-record").value;
  const snapshot = rulingTarget.observations.map(({record, sail, finish, laps, status}) =>
    ({record, sail, finish, laps, status}));
  const decision = {sail: rulingTarget.sail, recorded_at: new Date().toISOString(), source_id: rulingTarget.source_id, snapshot,
    selected: pick === "withdraw" ? null : Number(pick),
    officer: byId("ruling-officer").value.trim(), reason: byId("ruling-reason").value.trim()};
  calculate(sheets, false, null, [...(raceCopy.rulings || []), decision]);
});
function download(name, text, media) {
  const link = el("a");
  link.href = URL.createObjectURL(new Blob([text], {type: media + ";charset=utf-8"}));
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}
byId("save-copy").addEventListener("click", () => {
  if (packet) download("race.yardstick.json", JSON.stringify(raceCopy, null, 2), "application/json");
});
byId("open-copy").addEventListener("change", async event => {
  const file = event.target.files[0];
  if (!file) return;
  try {
    const copy = JSON.parse(await file.text());
    if (copy?.format !== "yardstick-race/1") throw Error("Expected a Yardstick race copy.");
    await calculate(copy.sheets, false, copy);
  } catch (error) {
    byId("alert").textContent = error.message;
    byId("alert").hidden = false;
  }
  event.target.value = "";
});
for (const [id, key, media] of [["csv", "csv", "text/csv"], ["txt", "text", "text/plain"]]) {
  byId(id).addEventListener("click", () => {
    if (packet) download("provisional-finish." + id, packet[key], media);
  });
}
(async () => {
  exportsEnabled(false);
  try {
    const response = await fetch("/demo");
    if (!response.ok) throw Error("Example race could not be opened.");
    sheets = await response.json();
    await calculate(sheets);
  } catch (error) {
    byId("alert").textContent = error.message;
    byId("alert").hidden = false;
  }
})();

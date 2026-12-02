const { witnesses, exhibits } = Story;
const $ = (id) => document.getElementById(id);
const key = "bell-house.ninth.v1";
const fresh = () => ({ route: [], choice: null, page: "draft" });
function normalize(file) {
  if (!Desk.validFile(file)) return null;
  const pages = file.choice
    ? ["ending"]
    : file.route.length === 4
      ? ["reply", "file"]
      : file.route.length
        ? ["reply", "draft"]
        : ["draft"];
  const restored = {
    route: file.route,
    choice: file.choice,
    page: pages.includes(file.page) ? file.page : pages[0],
  };
  if (
    file.origin &&
    Number.isSafeInteger(file.origin.index) &&
    file.origin.index >= 0 &&
    file.origin.index < 4 &&
    Number.isSafeInteger(file.origin.reading) &&
    file.origin.reading >= 0
  ) {
    restored.origin = {
      reading: file.origin.reading,
      index: file.origin.index,
    };
  }
  return restored;
}
let state = { active: fresh(), cabinet: [], paused: [] },
  storageNotice = "";
try {
  const raw = localStorage.getItem(key);
  if (raw) {
    const parsed = JSON.parse(raw);
    const active = normalize(parsed?.active);
    const rawCabinet = Array.isArray(parsed?.cabinet) ? parsed.cabinet : [];
    const rawPaused = Array.isArray(parsed?.paused) ? parsed.paused : [];
    const cabinet = rawCabinet.map(normalize).filter((file) => file?.choice);
    const paused = rawPaused.map(normalize).filter(inProgress);
    state = { active: active || fresh(), cabinet, paused };
    if (
      !active ||
      rawCabinet.length !== cabinet.length ||
      rawPaused.length !== paused.length ||
      !Array.isArray(parsed?.cabinet)
    ) {
      storageNotice =
        "Some saved correspondence could not be read. Sealed readings recovered: " +
        cabinet.length +
        ".";
      // Index-based annotations must still point to the right surviving reading.
      const oldToNew = new Map();
      let next = 0;
      rawCabinet.forEach((file, i) => {
        if (Desk.validFile(file) && file.choice) oldToNew.set(i, next++);
      });
      for (const file of [state.active, ...cabinet, ...paused]) {
        if (!file.origin) continue;
        if (oldToNew.has(file.origin.reading))
          file.origin.reading = oldToNew.get(file.origin.reading);
        else delete file.origin;
      }
    }
  }
} catch {
  storageNotice =
    "Saved correspondence could not be opened. This reading is available in memory.";
}
function save() {
  try {
    localStorage.setItem(key, JSON.stringify(state));
  } catch {
    storageNotice =
      "This browser cannot save correspondence. Keep this tab open to continue reading.";
  }
}
const p = (t) => "<p>" + t + "</p>";
const button = (action, content, cls = "primary") =>
  '<button type="button" class="' +
  cls +
  '" data-action="' +
  action +
  '">' +
  content +
  "</button>";
const dispatchLabels = ["I", "II", "III", "IV"],
  dates = [
    "18 June 1984",
    "19 June 1984",
    "20 June 1984",
    "21 June 1984",
    "22 June 1984",
  ];
function eyebrow(text) {
  return '<div class="eyebrow">' + text + "</div>";
}
function sig(name, intro = "") {
  return (
    '<div class="signature">' +
    (intro ? intro + "<br>" : "") +
    "<strong>" +
    name +
    "</strong></div>"
  );
}
function exhibit(item) {
  return (
    '<div class="exhibit ' +
    item.ink +
    '"><canvas id="object-drawing" width="192" height="156" aria-hidden="true"></canvas><div><small>Enclosed · ' +
    item.type +
    "</small><p>" +
    item.inscription +
    "</p></div></div>"
  );
}
function inProgress(file) {
  return file && !file.choice && file.route.length > 0;
}
function preserveActive() {
  if (inProgress(state.active)) state.paused.push(state.active);
}
function draft(i) {
  const item = exhibits[i];
  return (
    eyebrow("Outgoing · Dispatch " + dispatchLabels[i] + " of IV") +
    "<h2>" +
    item.title +
    "</h2>" +
    exhibit(item) +
    branchNote(i) +
    '<a href="#addresses" class="skipaction">Choose an address ↓</a><div class="prose">' +
    item.letter.map(p).join("") +
    "</div>" +
    sig(item.sender) +
    '<div id="addresses" tabindex="-1" class="actionlabel">Send this original to</div>' +
    Object.entries(witnesses)
      .map(([id, w]) =>
        button(
          "send-" + id,
          '<span class="to"><strong>' +
            w.name +
            '</strong><span class="addr-role">' +
            w.role +
            '</span></span><span class="sendmark">Send<span class="pen-arrow" aria-hidden="true"></span></span>',
          "addr",
        ),
      )
      .join("")
  );
}
function branchNote(index) {
  const origin = state.active.origin;
  if (!origin || origin.index !== index) return "";
  const original = state.cabinet[origin.reading];
  if (!original || !witnesses[original.route[index]]) return "";
  return (
    '<p class="branch-note">Reading ' +
    (origin.reading + 1) +
    " sent this original to " +
    witnesses[original.route[index]].name +
    ". Choose its address for this reading.</p>"
  );
}
function testimony(route, i) {
  const answer = Desk.reply(route, i),
    w = witnesses[answer.who];
  return (
    eyebrow("Incoming · Reply " + dispatchLabels[i] + " of IV") +
    "<h2>A letter from " +
    w.name +
    "</h2><div class='detail'>" +
    w.address +
    " · Re: " +
    exhibits[i].title +
    "</div><div class='prose'><p>Dear Ada,</p>" +
    answer.paragraphs
      .map((line, j) =>
        j === 2 ? '<p class="discovery">' + line + "</p>" : p(line),
      )
      .join("") +
    "</div>" +
    sig(w.name, w.sign)
  );
}
function replyPage(f) {
  return (
    testimony(f.route, f.route.length - 1) +
    '<div class="actions">' +
    button(
      "next",
      f.route.length === 4
        ? "Prepare the ninth envelope →"
        : "Open the next dispatch →",
    ) +
    "</div>"
  );
}
function filing(f) {
  return (
    eyebrow("Outgoing · Final filing") +
    "<h2>The ninth envelope</h2><div class='prose'><p>The replies are in. I have the sticky flap under my thumb. Which instruction shall I leave for the person who opens the booth at noon today?</p></div>" +
    sig("Ada") +
    "<div class='actionlabel'>Choose the archive’s disposition</div>" +
    Desk.available(f.route)
      .map((item) =>
        button(
          "file-" + item.id,
          "<span><strong>" +
            item.label +
            '</strong><span class="filing-basis">' +
            item.basis +
            '</span></span><span aria-hidden="true">→</span>',
          "filing",
        ),
      )
      .join("")
  );
}
function endingPage(f) {
  const end = Desk.ending(f.route, f.choice);
  return (
    eyebrow("Filed · The ninth envelope") +
    "<h2>" +
    end.title +
    "</h2><div class='detail'>To the next custodian of Bell House</div><div class='prose'>" +
    end.paragraphs.map(p).join("") +
    "</div>" +
    sig("Ada Pym", "I leave you the key,") +
    '<div class="actions">' +
    button("cabinet", "Open the file cabinet") +
    button("new", "Begin another reading", "secondary") +
    "</div>"
  );
}
function render(focus = false) {
  const file = state.active,
    n = file.route.length,
    i = file.page === "draft" ? n : file.page === "reply" ? n - 1 : 4;
  $("date").textContent = dates[i];
  $("progress").textContent = file.choice
    ? "File sealed"
    : n + " / 4 dispatched";
  $("marks").innerHTML = Array.from(
    { length: 9 },
    (_, j) =>
      '<b class="' + (j < (file.choice ? 9 : 2 * n) ? "filled" : "") + '"></b>',
  ).join("");
  $("count").textContent = n;
  $("folio").textContent =
    "FOLIO " +
    String(
      file.page === "draft" ? 2 * n + 1 : file.page === "reply" ? 2 * n : 9,
    ).padStart(2, "0");
  $("leaf").innerHTML =
    (storageNotice
      ? '<p class="storage" role="status">' + storageNotice + "</p>"
      : "") +
    (file.page === "draft"
      ? draft(i)
      : file.page === "reply"
        ? replyPage(file)
        : file.page === "file"
          ? filing(file)
          : endingPage(file));
  if (file.page === "draft") drawExhibit(exhibits[i].id);
  if (focus) {
    $("reading").focus({ preventScroll: true });
    $("reading").scrollIntoView({ block: "start" });
  }
}
function openDrawer(title, html) {
  $("drawer-title").textContent = title;
  $("drawer-body").innerHTML = html;
  if (!$("drawer").open) $("drawer").showModal();
  $("drawer").scrollTop = 0;
  $("close").focus();
}
function ledger(file) {
  let content = file.route.length
    ? "<p class='formnote'>Each witness keeps the original you sent. Select a receipt to reread the reply.</p>"
    : "<p class='prose'>Your first receipt will appear when you send an original.</p>";
  content += file.route
    .map((who, i) =>
      button(
        "read-" + i,
        '<span><span class="listmeta">Dispatch ' +
          dispatchLabels[i] +
          " · " +
          witnesses[who].name +
          "</span><strong>" +
          exhibits[i].short +
          "</strong></span><span>→</span>",
        "archive-line",
      ),
    )
    .join("");
  if (file.route.length) {
    const received = Object.entries(witnesses)
      .map(([who, w]) => {
        const owned = Desk.holdings(file.route, who);
        const names = exhibits
          .filter((e) => owned.includes(e.id))
          .map((e) => e.short);
        return (
          "<div><dt>" +
          w.name +
          "</dt><dd>" +
          (names.join(" · ") || "No originals") +
          "</dd></div>"
        );
      })
      .join("");
    content +=
      '<h3 class="actionlabel">Originals in custody</h3><dl class="custody">' +
      received +
      "</dl>";
  }
  return content;
}
let drawerFile = null;
function showLedger(f) {
  drawerFile = f;
  openDrawer("Correspondence", ledger(f));
}
function showReceipt(index) {
  let controls = button("back-ledger", "Back to correspondence", "secondary");
  if (drawerFile.choice) {
    controls += button("branch-" + index, "Try another address");
  }
  openDrawer(
    "Received letter",
    testimony(drawerFile.route, index) +
      '<div class="actions">' +
      controls +
      "</div>",
  );
}
function branchAt(index) {
  if (
    !drawerFile?.choice ||
    !Number.isInteger(index) ||
    index < 0 ||
    index >= 4
  )
    return;
  let reading = state.cabinet.indexOf(drawerFile);
  if (reading < 0)
    reading = state.cabinet.findLastIndex(
      (file) =>
        file.choice === drawerFile.choice &&
        file.route.join("/") === drawerFile.route.join("/"),
    );
  if (reading < 0) return;
  preserveActive();
  state.active = {
    ...fresh(),
    route: drawerFile.route.slice(0, index),
    origin: { reading, index },
  };
  $("drawer").close();
}
function showCabinet() {
  const items = state.cabinet
    .map((f, i) =>
      button(
        "past-" + i,
        '<span><span class="listmeta">Reading ' +
          (i + 1) +
          " · filed</span><strong>" +
          Desk.ending(f.route, f.choice).title +
          "</strong></span><span>→</span>",
        "archive-line",
      ),
    )
    .reverse()
    .join("");
  const paused = state.paused
    .map((file, i) =>
      button(
        "resume-" + i,
        '<span><span class="listmeta">Set aside · ' +
          file.route.length +
          " / 4 dispatched</span><strong>Resume this reading</strong></span><span>→</span>",
        "archive-line",
      ),
    )
    .join("");
  openDrawer(
    "File cabinet",
    paused +
      (items ||
        "<p class='prose'>Your sealed readings will be kept here.</p>") +
      "<p class='formnote'>Open a sealed reading and select a receipt to try another address from that point. Its original file stays here. An unfinished reading is set aside when you switch.</p>",
  );
}
function routeAction(action) {
  const f = state.active;
  if (action.startsWith("send-") && f.page === "draft") {
    f.route = Desk.send(f.route, action.slice(5));
    f.page = "reply";
  } else if (action === "next" && f.page === "reply") {
    f.page = f.route.length === 4 ? "file" : "draft";
  } else if (action.startsWith("file-") && f.page === "file") {
    const choice = action.slice(5);
    Desk.ending(f.route, choice);
    f.choice = choice;
    f.page = "ending";
    state.cabinet.push({ ...f, route: [...f.route] });
  } else if (action === "cabinet") {
    showCabinet();
    return;
  } else if (action === "new" && f.choice) {
    state.active = fresh();
  } else if (action.startsWith("past-")) {
    const past = state.cabinet[Number(action.slice(5))];
    if (!past) return;
    drawerFile = past;
    openDrawer(
      "Sealed correspondence",
      eyebrow("Filed · The ninth envelope") +
        "<h3>" +
        Desk.ending(past.route, past.choice).title +
        "</h3><div class='prose'>" +
        Desk.ending(past.route, past.choice).paragraphs.map(p).join("") +
        "</div>" +
        ledger(past) +
        '<div class="actions">' +
        button("cabinet", "Back to cabinet", "secondary") +
        "</div>",
    );
    return;
  } else if (action.startsWith("read-") && drawerFile) {
    showReceipt(Number(action.slice(5)));
    return;
  } else if (action.startsWith("branch-")) {
    branchAt(Number(action.slice(7)));
  } else if (action.startsWith("resume-")) {
    const i = Number(action.slice(7));
    if (!state.paused[i]) return;
    const [saved] = state.paused.splice(i, 1);
    preserveActive();
    state.active = saved;
    $("drawer").close();
  } else if (action === "back-ledger" && drawerFile) {
    showLedger(drawerFile);
    return;
  } else {
    return;
  }
  save();
  render(true);
}
document.addEventListener("click", (event) => {
  const b = event.target.closest("[data-action]");
  if (b) routeAction(b.dataset.action);
});
$("ledger").onclick = () => showLedger(state.active);
$("shelf").onclick = showCabinet;
$("close").onclick = () => $("drawer").close();
drawHouse();
render();

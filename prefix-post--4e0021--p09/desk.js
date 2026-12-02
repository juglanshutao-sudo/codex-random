/* The dispatch desk uses the same referee as the replay reader. */
"use strict";
const $ = (id) => document.getElementById(id);
const storageKey = "prefix-post.edition.v1";
let stages = [Post.start("BRACKEN-17")],
  orderId,
  route,
  service = "direct";
let warning = "";
try {
  const raw = localStorage.getItem(storageKey);
  if (raw) stages = Post.restore(JSON.parse(raw));
} catch {
  warning = "Saved edition could not be read. A fresh office is open.";
}
const current = () => stages[stages.length - 1];
const rival = (s) => Post.OFFICES[s.chapter].rival;
const actorName = (s, actor) => (actor === 0 ? "You" : rival(s));
const announce = (msg) => {
  $("announcement").textContent = msg;
};
function save() {
  try {
    localStorage.setItem(storageKey, JSON.stringify(Post.pack(stages)));
    warning = "";
  } catch {
    warning = "Local autosave unavailable. Use Save edition to keep this game.";
  }
}
function modal(title, html) {
  $("modalTitle").textContent = title;
  $("modalBody").innerHTML = html;
  if (!$("modal").open) $("modal").showModal();
}
$("close").onclick = () => $("modal").close();
$("guide").onclick = () =>
  modal(
    "Rules of the Post",
    `<p>Win the three-office tour by earning more postage than the rival in total. You always open an office. Each shift gives its clerk one action, then play passes.</p><ul><li>Choose a live dispatch. West requires an address starting with 0, East starts with 1, and Any accepts either.</li><li><b>Direct</b> mails a whole terminal. Its address and all possible descendants leave the market. Earnings equal the listed fee minus traffic multiplied by the final address length.</li><li><b>Branch &amp; hold</b> mails the 0 child. Its 1 sibling stays yours through your next turn, then returns to the common circuit if unused. You pay one extra bit per message.</li><li><b>Pass</b> advances the clock, releases the next bulletin and may expire an old one. A dispatch marked “Last chance” expires before you can act again.</li><li>An office closes at its shift limit or when the last route is mailed. Unused reserves score zero. The complete arrival schedule is public to both clerks.</li></ul><p>Undo restores your preceding decision and the rival’s reply. Save edition exports a portable replay. Open edition accepts a saved campaign. Replay turns lets you inspect each position without changing play.</p><details><summary>How much does the starting seat matter?</summary><p>With 40 seeds, three offices and three pairs of deterministic policies switching seats, the opener won 465 of 720 games, drew 22, and lost 233. That measures these policies on these decks. Both seats have winning positions. <a href="evidence/seat-pairs.csv" download>Download the paired results</a>.</p></details>`,
  );
function district(d) {
  return d === "0" ? "West · 0" : d === "1" ? "East · 1" : "Any district";
}
function diagram(s, selected, interactive) {
  const terminals = [
    ...s.leaves.map((l) => ({ ...l, live: true })),
    ...s.sent,
  ].sort((a, b) => a.code.localeCompare(b.code));
  const byCode = new Map(
    terminals.map((l, i) => [l.code, { ...l, y: 30 + i * 38 }]),
  );
  let bottom = 60 + Math.max(0, terminals.length - 1) * 38;
  const narrow = window.innerWidth < 741;
  const width = narrow ? 360 : 560;
  const levels = Math.max(...terminals.map((t) => t.code.length), 1),
    step = (narrow ? 205 : 380) / levels;
  let lines = "",
    nodes = "";
  function walk(code) {
    const x = 30 + code.length * step,
      t = byCode.get(code);
    if (t) {
      const held = t.live && t.owner !== undefined && t.until >= s.tick;
      const desc = t.live
        ? held
          ? t.owner === 0
            ? "your hold"
            : "rival hold"
          : "open"
        : t.actor === 0
          ? "you"
          : "rival";
      const can = interactive && t.live && Post.usable(s, t) && !Post.ended(s);
      const targetWidth = code.length * 9 + 22 + desc.length * 7;
      nodes += `<g class="node ${t.live ? "" : "sent"} ${held ? "sealed" : ""} ${selected === code ? "selected" : ""}" ${can ? `data-route="${code}" role="button" tabindex="0" aria-label="Choose route ${code}"` : ""}><rect class="hitArea" x="${x - 2}" y="${t.y - 17}" width="${targetWidth}" height="34"/><rect x="${x}" y="${t.y - 12}" width="${code.length * 9 + 15}" height="24" rx="3"/><text x="${x + 6}" y="${t.y + 5}">${code}</text><text class="statusText" style="fill:#35554d;font-size:11px" x="${x + code.length * 9 + 21}" y="${t.y + 4}">${desc}</text></g>`;
      return t.y;
    }
    const children = [walk(code + "0"), walk(code + "1")];
    const y = (children[0] + children[1]) / 2;
    children.forEach((cy, b) => {
      const nx = x + step;
      lines += `<path class="edge" d="M${x} ${y}H${x + step * 0.47}V${cy}H${nx}"/><text class="branchLabel" style="font-size:10px" x="${x + step * 0.62}" y="${cy - 4}">${b}</text>`;
    });
    nodes += `<circle cx="${x}" cy="${y}" r="${code ? 3 : 6}" fill="#305248"/>`;
    return y;
  }
  walk("");
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${bottom}" aria-label="Binary route tree">${lines}${nodes}</svg>`;
}
function description(s, r) {
  if (r.action.mode === "pass") return `${actorName(s, r.actor)} passed.`;
  const o = s.deck[r.action.id - 1];
  const hold = r.action.mode === "branch" ? ` · held ${r.action.code}1` : "";
  return `${actorName(s, r.actor)} · ${o.name} #${o.id} → ${r.code} · +${r.profit} postage${hold}`;
}
function refresh() {
  const s = current(),
    office = Post.OFFICES[s.chapter],
    over = Post.ended(s);
  $("officeNo").textContent = `Office ${s.chapter + 1} of 3 / ${office.town}`;
  $("officeName").textContent = office.name;
  $("rivalStyle").textContent = `Rival: ${office.rival} · ${office.style}`;
  $("rivalName").textContent = office.rival;
  $("score0").textContent = s.scores[0];
  $("score1").textContent = s.scores[1];
  $("shift").textContent = over
    ? "Closed"
    : `Shift ${s.tick + 1}/${office.turns}`;
  const orders = Post.openOrders(s);
  if (!orders.some((o) => o.id === orderId)) orderId = orders[0]?.id;
  $("cards").innerHTML = "";
  $("orderCount").textContent = over
    ? "Closed"
    : `Shift ${s.tick + 1}/${office.turns} · ${orders.length} open`;
  for (const o of over ? [] : orders) {
    const b = document.createElement("button");
    b.className = "order " + (o.id === orderId ? "active" : "");
    b.setAttribute("aria-pressed", String(o.id === orderId));
    b.dataset.order = o.id;
    const closesAfter = Math.min(o.close, office.turns);
    const chances = Math.ceil((closesAfter - s.tick) / 2);
    const deadline = chances === 1 ? "Last chance" : `${chances} turns left`;
    b.innerHTML = `<span>${o.name} <small>#${o.id}</small></span><b>${o.fee} fee</b><small>${district(o.district)} · traffic ${o.frequency}</small><small>${deadline} · ends ${closesAfter}</small>`;
    b.onclick = () => {
      orderId = o.id;
      refresh();
      document.querySelector(`[data-order="${o.id}"]`)?.focus();
    };
    $("cards").append(b);
  }
  if (over) $("cards").textContent = "The ledger holds the final receipts.";
  else if (!orders.length)
    $("cards").textContent = "No live dispatches. Pass to the next bulletin.";
  $("editor").hidden = over;
  const moves = Post.legal(s).filter((a) => a.id && a.id === orderId);
  const routes = [...new Set(moves.map((a) => a.code))];
  if (!routes.includes(route)) route = routes[0];
  $("route").innerHTML = routes.length
    ? routes
        .map(
          (c) =>
            `<option value="${c}">${c} · ${c.length} ${c.length === 1 ? "bit" : "bits"}</option>`,
        )
        .join("")
    : "<option>No matching route</option>";
  $("route").disabled = !routes.length;
  if (route) $("route").value = route;
  const available = moves.filter((a) => a.code === route);
  if (!available.some((a) => a.mode === service)) service = "direct";
  document.querySelectorAll("input[name=mode]").forEach((i) => {
    i.checked = i.value === service;
    i.disabled = !available.some((a) => a.mode === i.value);
  });
  const chosen = available.find((a) => a.mode === service);
  $("send").disabled = !chosen;
  $("compare").hidden = available.length < 2;
  if (chosen) {
    const r = Post.receipt(s, chosen),
      o = s.deck[orderId - 1];
    $("quote").textContent =
      `${o.fee} fee − (${o.frequency} × ${r.code.length} bits) = ${r.profit} postage. ` +
      (service === "branch"
        ? `Mail ${r.code}, hold ${route}1.`
        : `Mail ${r.code} and close that terminal.`);
  } else
    $("quote").textContent = "Choose a different district or pass this shift.";
  $("map").innerHTML = diagram(s, route, true);
  $("map")
    .querySelectorAll("[data-route]")
    .forEach((n) => {
      const activate = () => {
        const c = n.dataset.route;
        if (routes.includes(c)) {
          route = c;
          refresh();
          document.querySelector(`[data-route="${c}"]`)?.focus();
        } else
          announce(
            `Route ${c} cannot carry this dispatch. Select one for its district.`,
          );
      };
      n.onclick = activate;
      n.onkeydown = (e) => {
        if (["Enter", " "].includes(e.key)) {
          e.preventDefault();
          activate();
        }
      };
    });
  const future = s.deck.filter((o) => o.arrival > s.tick);
  $("forecast").innerHTML =
    future
      .map(
        (o) =>
          `<div class="scheduleRow"><span>Shift ${o.arrival + 1} · ${o.name}</span><span>${o.district === "*" ? "Any" : o.district} / ${o.frequency}× / ${o.fee} fee</span></div>`,
      )
      .join("") || "<p>Final bulletin released.</p>";
  $("undo").disabled = !s.log.length;
  $("review").disabled = !stages.some((g) => g.log.length);
  $("ledger").innerHTML = s.log.length
    ? s.log
        .map(
          (r, i) =>
            `<li><strong>${String(i + 1).padStart(2, "0")}</strong> &nbsp; ${description(s, r)}</li>`,
        )
        .reverse()
        .join("")
    : "<li>Your first dispatch will appear here.</li>";
  $("ending").hidden = !over;
  $("ending").innerHTML = "";
  if (over) {
    const total = stages.reduce(
      (v, g) => v.map((n, i) => n + g.scores[i]),
      [0, 0],
    );
    const result = (v) =>
      v[0] === v[1] ? "Draw" : v[0] > v[1] ? "You win" : "Rival wins";
    $("ending").innerHTML =
      `<h3>${s.chapter === 2 ? (total[0] === total[1] ? "Tour drawn" : result(total) + " the tour") : result(s.scores) + " · Office closed"}</h3><p>Office ${s.scores.join(" – ")}. Tour total ${total.join(" – ")}. ${s.leaves.length ? "Shift limit reached." : "All terminals delivered."}</p>`;
    if (s.chapter < 2) {
      const b = document.createElement("button");
      b.textContent = "Open next office";
      b.onclick = () => {
        stages.push(Post.start(s.seed, s.chapter + 1));
        after("The next dispatch board is open.");
      };
      $("ending").append(b);
    }
  }
  $("archiveStatus").textContent =
    warning || `Edition ${s.seed} / Office ${s.chapter + 1} of 3`;
}
function after(message) {
  save();
  refresh();
  announce(message);
}
function run(a) {
  let s = Post.apply(current(), a);
  let msg = description(s, s.log.at(-1));
  if (!Post.ended(s) && Post.seat(s) === 1) {
    s = Post.apply(s, Post.choose(s));
    msg += " / " + description(s, s.log.at(-1));
  }
  stages[stages.length - 1] = s;
  after(msg);
}
$("route").onchange = (e) => {
  route = e.target.value;
  refresh();
};
document.querySelectorAll("input[name=mode]").forEach(
  (i) =>
    (i.onchange = () => {
      service = i.value;
      refresh();
    }),
);

function signed(value) {
  return value > 0 ? `+${value}` : String(value);
}
function forecastCell(state, entry) {
  if (!entry) return "<small>Office closed</small>";
  if (entry.action.mode === "pass") return "Pass · 0";
  const order = state.deck[entry.action.id - 1];
  return `<strong>+${entry.profit}</strong> · ${order.name} <small>#${order.id} → ${entry.code}</small>`;
}
$("compare").onclick = () => {
  const state = current();
  const [direct, branch] = Post.compareServices(state, orderId, route);
  if (!direct || !branch) return;
  const loss = direct.shifts[0].profit - branch.shifts[0].profit;
  const gain = branch.leadChange - direct.leadChange;
  const outcome =
    gain === 0
      ? "Both lines leave the same lead."
      : `${gain > 0 ? "Holding" : "Direct service"} improves the projected lead by ${Math.abs(gain)}.`;
  const rows = ["Your dispatch", rival(state), "Your return"]
    .map(
      (who, index) =>
        `<tr><th scope="row">${who}</th><td>${forecastCell(state, direct.shifts[index])}</td><td>${forecastCell(state, branch.shifts[index])}</td></tr>`,
    )
    .join("");
  const parcel = state.deck[orderId - 1];
  modal(
    "Return forecast",
    `<p class="eyebrow">Shift ${state.tick + 1} / ${parcel.name} #${orderId} / terminal ${route}</p><p>Holding costs ${loss} postage now and reserves <b>${route}1</b>. ${outcome}</p><table class="forecastTable"><thead><tr><th scope="col">Shift</th><th scope="col">Direct</th><th scope="col">Branch &amp; hold</th></tr></thead><tbody>${rows}<tr class="totals"><th scope="row">Lead change</th><td>${signed(direct.leadChange)}</td><td>${signed(branch.leadChange)}</td></tr></tbody></table><p>${rival(state)} uses the office policy. Your projected return takes the largest immediate fee after transmission costs. The comparison stops after three shifts or at office close.</p><div class="forecastActions"><button data-service="direct">Use direct</button><button data-service="branch">Use branch &amp; hold</button></div>`,
  );
  $("modalBody")
    .querySelectorAll("[data-service]")
    .forEach((button) => {
      button.onclick = () => {
        service = button.dataset.service;
        $("modal").close();
        refresh();
        $("send").focus();
      };
    });
};

$("send").onclick = () => run({ id: orderId, code: route, mode: service });
$("pass").onclick = () => run({ mode: "pass" });
$("undo").onclick = () => {
  const s = current(),
    leg = s.log.map((r) => r.action);
  do {
    leg.pop();
  } while (leg.length % 2);
  let restored = Post.start(s.seed, s.chapter);
  for (const a of leg) restored = Post.apply(restored, a);
  stages[stages.length - 1] = restored;
  after("Your last dispatch and any reply were withdrawn.");
};
$("new").onclick = () => {
  modal(
    "Start a new edition",
    `<p>Save your current edition first if you want to keep it. A new seed deals another three-office tour.</p><label for="seed">Edition seed</label><input id="seed" type="text" maxlength="64" value="BRACKEN-17"><p><button id="begin" class="primary">Start new edition</button></p>`,
  );
  $("begin").onclick = () => {
    const seed = $("seed").value.trim();
    if (!seed) {
      $("seed").focus();
      return;
    }
    stages = [Post.start(seed)];
    $("modal").close();
    service = "direct";
    after("A new tour is open. Select a dispatch.");
  };
};
$("export").onclick = () => {
  const objectURL = URL.createObjectURL(
    new Blob([JSON.stringify(Post.pack(stages), null, 2)], {
      type: "application/json",
    }),
  );
  const a = document.createElement("a");
  a.href = objectURL;
  a.download = "prefix-post-edition.json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(objectURL), 1000);
  announce("Edition exported with every recorded shift.");
};
$("import").onchange = async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  try {
    if (file.size > 100000) throw new Error("Edition exceeds 100 kB.");
    const next = Post.restore(JSON.parse(await file.text()));
    let s = next.at(-1);
    if (!Post.ended(s) && Post.seat(s) === 1) {
      s = Post.apply(s, Post.choose(s));
      next[next.length - 1] = s;
    }
    stages = next;
    after("Edition opened.");
  } catch (err) {
    announce("Could not open edition. " + err.message);
  }
  e.target.value = "";
};
$("review").onclick = () => {
  modal(
    "Turn replay",
    `<label for="leg">Office</label><select id="leg">${stages.map((g, i) => `<option value="${i}">${i + 1}. ${Post.OFFICES[i].name}</option>`).join("")}</select><p><label for="scrub">Recorded shift <strong id="frame"></strong></label><input id="scrub" type="range" min="0" step="1"></p><div id="replayMap"></div><p id="replayDesc"></p><p id="replayScore"></p>`,
  );
  $("leg").value = stages.length - 1;
  function frame() {
    const g = stages[+$("leg").value],
      n = +$("scrub").value;
    let s = Post.start(g.seed, g.chapter);
    for (const r of g.log.slice(0, n)) s = Post.apply(s, r.action);
    $("frame").textContent = `${n}/${g.log.length}`;
    $("replayMap").innerHTML = diagram(s, undefined, false);
    $("replayDesc").textContent = n
      ? description(s, s.log[n - 1])
      : "The office opens.";
    $("replayScore").textContent =
      `You ${s.scores[0]} · ${rival(s)} ${s.scores[1]}`;
  }
  function selectLeg() {
    const g = stages[+$("leg").value];
    $("scrub").max = g.log.length;
    $("scrub").value = 0;
    frame();
  }
  $("leg").onchange = selectLeg;
  $("scrub").oninput = frame;
  selectLeg();
};
const compactLayout = matchMedia("(max-width: 740px)");
function arrangeWorkbench() {
  const workbench = document.querySelector(".workbench");
  const first = workbench.querySelector(
    compactLayout.matches ? ".orders" : ".map",
  );
  if (workbench.firstElementChild !== first) workbench.prepend(first);
}
arrangeWorkbench();
compactLayout.addEventListener("change", () => {
  const focused = document.activeElement;
  const focusedRoute = focused.dataset.route;
  const focusedOrder = focused.dataset.order;
  arrangeWorkbench();
  refresh();
  const control = focusedRoute
    ? document.querySelector(`[data-route="${focusedRoute}"]`)
    : focusedOrder
      ? document.querySelector(`[data-order="${focusedOrder}"]`)
      : focused;
  if (control?.isConnected) control.focus({ preventScroll: true });
});
refresh();
announce(
  warning ||
    "Select a dispatch and a terminal. Keep the difference between the fee and its transmission cost.",
);

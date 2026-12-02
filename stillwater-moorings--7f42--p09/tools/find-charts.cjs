// Reproduce the search pool used for charts 2–6. The tutorial was hand-authored.
// These candidates precede the final coastline edits in levels.js.
const T = require("../engine.js");
let seed = 40983;
function random() {
  seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
  return seed / 4294967296;
}
function generate(i) {
  const width = 7,
    height = 5;
  const cells = Array.from({ length: width * height }, () =>
    random() < 0.36
      ? "#"
      : random() < 0.46
        ? "^>v<"[Math.floor(random() * 4)]
        : ".",
  );
  const water = cells.flatMap((tile, j) => (tile === "#" ? [] : [j]));
  for (let j = water.length - 1; j > 0; j--) {
    const k = Math.floor(random() * (j + 1));
    [water[k], water[j]] = [water[j], water[k]];
  }
  const markers = ["SD*M", "SD**M", "SD***M"][i % 3];
  if (water.length < markers.length) return null;
  [...markers].forEach((m, j) => (cells[water[j]] = m));
  return Array.from({ length: height }, (_, j) =>
    cells.slice(j * width, (j + 1) * width).join(""),
  );
}
const found = new Set();
for (let candidate = 0; candidate < 60000; candidate++) {
  const rows = generate(candidate);
  if (!rows) continue;
  const c = T.chart(rows),
    start = T.initial(c),
    route = T.search(c).route;
  if (!route || route.length < 7) continue;
  const noHold = T.search(c, start, { noWait: true }).route;
  const still = T.search(c, start, { still: true }).route;
  let s = start,
    pushes = 0,
    ebbPushes = 0;
  const holds = [],
    deliveryOrder = [];
  for (const a of route) {
    const next = T.step(c, s, a);
    if (next.pushed) {
      pushes++;
      if (s.tide) ebbPushes++;
    }
    if (a === "H") holds.push(c.cells[s.p]);
    if (s.mail !== next.mail) deliveryOrder.push(c.letters.indexOf(next.p));
    s = next;
  }
  if (pushes < 2) continue;
  const matches = [
    [
      2,
      c.letters.length === 1 &&
        route.length <= 9 &&
        ebbPushes >= 2 &&
        still &&
        still.length >= route.length + 2,
    ],
    [
      3,
      c.letters.length === 1 &&
        noHold === null &&
        holds.includes("S") &&
        route.length <= 10,
    ],
    [
      4,
      c.letters.length === 2 &&
        route.length >= 11 &&
        deliveryOrder[0] === 1 &&
        ebbPushes >= 2,
    ],
    [5, noHold === null && holds.includes("M") && route.length < 18],
    [
      6,
      c.letters.length === 3 &&
        route.length >= 14 &&
        route.length <= 19 &&
        ebbPushes >= 3 &&
        deliveryOrder[0] !== 0,
    ],
  ];
  for (const [chart, match] of matches) {
    if (match && !found.has(chart)) {
      found.add(chart);
      console.log(
        JSON.stringify({
          chart,
          candidate,
          rows,
          route,
          noHold,
          still,
          pushes,
          ebbPushes,
          deliveryOrder,
          holds,
        }),
      );
    }
  }
  if (found.size === 5) break;
}
if (found.size !== 5) throw Error("Candidate budget exhausted");

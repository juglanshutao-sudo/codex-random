export const DAYS = 12;
export const SITES = [
  {
    name: "Intake lagoon",
    short: "Intake",
    role: "Reserve basin",
    rate: 0.45,
    capacity: 55,
  },
  {
    name: "Concentrator",
    short: "Concentrator",
    role: "Evaporation basin",
    rate: 1.35,
    capacity: 30,
  },
  {
    name: "Crystal beds",
    short: "Crystal beds",
    role: "Harvest basin",
    rate: 2.5,
    capacity: 19,
  },
];
export const WEATHER = [
  { name: "Clear sky", icon: "sun", effect: 1.5 },
  { name: "Sea breeze", icon: "wind", effect: 2.1 },
  { name: "High cloud", icon: "cloud", effect: 0.8 },
  { name: "Rain shower", icon: "rain", effect: -2.5 },
];
export const CONTRACTS = [
  { name: "The fishmonger", kind: "Market order", due: 4, need: 2, price: 22 },
  { name: "Harbour stores", kind: "Coastal order", due: 8, need: 4, price: 46 },
  {
    name: "The merchant ship",
    kind: "Export order",
    due: 12,
    need: 6,
    price: 82,
  },
];
const RATIO = 0.36;
const EPS = 1e-8;
export function seedName(value) {
  return (
    String(value || "ALBA")
      .toUpperCase()
      .replace(/[^A-Z0-9-]/g, "")
      .slice(0, 18) || "ALBA"
  );
}
function random(seed) {
  let n = 2166136261;
  for (const c of seed) n = Math.imul(n ^ c.charCodeAt(0), 16777619);
  return () => {
    n = (Math.imul(1664525, n) + 1013904223) >>> 0;
    return n / 4294967296;
  };
}
export function start(seed = "ALBA") {
  const normalized = seedName(seed),
    rand = random(normalized);
  const weather = Array.from({ length: DAYS }, (_, i) => {
    if (i === 0) return 0;
    if (i === 3 || i === 7) return rand() < 0.52 ? 3 : 2;
    return Math.floor(rand() * 3);
  });
  return {
    seed: normalized,
    day: 1,
    weather,
    ponds: [
      { w: 43, d: 6, s: 0 },
      { w: 22, d: 7, s: 0 },
      { w: 8, d: 2.88, s: 2 },
    ],
    stock: 0,
    orders: [false, false, false],
    history: [],
    done: false,
  };
}
function balance(p) {
  const total = p.d + p.s;
  p.d = Math.min(total, p.w * RATIO);
  p.s = Math.max(0, total - p.d);
}
export const saturation = (p) =>
  p.w > EPS
    ? Math.min(100, Math.round((100 * p.d) / (p.w * RATIO)))
    : p.s > EPS
      ? 100
      : 0;
export function pumpSize(g, i, limit = 10) {
  if (i < 0 || i > 1) return 0;
  return Math.max(
    0,
    Math.min(limit, g.ponds[i].w, SITES[i + 1].capacity - g.ponds[i + 1].w),
  );
}
export const score = (g) =>
  g.orders.reduce((sum, v, i) => sum + (v ? CONTRACTS[i].price : 0), 0);
export const wins = (g) => g.orders.filter(Boolean).length >= 2;
export function mass(g) {
  return (
    g.stock +
    g.ponds.reduce((s, p) => s + p.d + p.s, 0) +
    g.orders.reduce((s, v, i) => s + (v ? CONTRACTS[i].need : 0), 0)
  );
}
export function possible(g, act) {
  if (g.done) return false;
  if (act === "rest") return true;
  if (act === "harvest") return Math.floor(g.ponds[2].s + EPS) > 0;
  if (/^pump[01]s?$/.test(act))
    return pumpSize(g, Number(act[4]), act.endsWith("s") ? 5 : 10) > EPS;
  if (/^ship[0-2]$/.test(act)) {
    const i = Number(act.at(-1)),
      o = CONTRACTS[i];
    return !g.orders[i] && g.day <= o.due && g.stock >= o.need;
  }
  return false;
}
export function advance(g, act) {
  if (!possible(g, act)) return null;
  const n = structuredClone(g),
    before = n.ponds[2].s;
  let result = "";
  if (act.startsWith("pump")) {
    const i = Number(act[4]),
      from = n.ponds[i],
      to = n.ponds[i + 1],
      w = pumpSize(n, i, act.endsWith("s") ? 5 : 10),
      d = (from.d * w) / from.w;
    from.w -= w;
    from.d -= d;
    to.w += w;
    to.d += d;
    balance(from);
    balance(to);
    result =
      "Pumped " +
      w.toFixed(1) +
      " L to " +
      SITES[i + 1].short +
      " with " +
      d.toFixed(1) +
      " kg of dissolved salt.";
  } else if (act === "harvest") {
    const amount = Math.floor(n.ponds[2].s + EPS);
    n.ponds[2].s -= amount;
    n.stock += amount;
    result = "Raked " + amount + " kg into the salt store.";
  } else if (act.startsWith("ship")) {
    const i = Number(act.at(-1)),
      o = CONTRACTS[i];
    n.stock -= o.need;
    n.orders[i] = true;
    result =
      "Delivered " +
      o.need +
      " kg to " +
      o.name.toLowerCase() +
      " for " +
      o.price +
      " coins.";
  } else result = "Let the basins settle for a day.";
  const postAction = n.ponds[2].s;
  const climate = WEATHER[n.weather[n.day - 1]];
  n.ponds.forEach((p, i) => {
    const delta =
      climate.effect < 0 ? climate.effect : climate.effect * SITES[i].rate;
    p.w = Math.max(0, Math.min(SITES[i].capacity, p.w - delta));
    balance(p);
  });
  n.history.push({
    day: n.day,
    act,
    result,
    weather: climate.name,
    change: n.ponds[2].s - postAction,
    bedBefore: before,
  });
  n.done = n.day >= DAYS || n.orders.every(Boolean);
  if (!n.done) n.day++;
  return n;
}
export function replay(seed, actions = []) {
  let g = start(seed);
  for (const a of actions) {
    g = advance(g, a);
    if (!g) throw Error("Invalid shift in replay");
  }
  return g;
}

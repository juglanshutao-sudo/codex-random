import { fromRows, analyze } from "./engine.js";
export const CHARTS = {
  shoal: {
    name: "Twin Shoals",
    note: "Broad centre · mirrored shores",
    rows: [
      "##...##",
      "#.....#",
      ".C....#",
      ".......",
      "#....T.",
      "#.....#",
      "##...##",
    ],
  },
  narrows: {
    name: "The Narrows",
    note: "Two basins · narrow crossing",
    rows: [
      "#...###",
      "..C.###",
      "....###",
      ".......",
      "###....",
      "###.T..",
      "###...#",
    ],
  },
  caldera: {
    name: "Salt Caldera",
    note: "Open rim · flooded centre",
    rows: [
      "#.....#",
      "..C....",
      "..###..",
      "..###..",
      "..###..",
      "....T..",
      "#.....#",
    ],
  },
};
export function seeded(seed) {
  if (!Number.isSafeInteger(seed) || seed < 0 || seed > 999999)
    throw Error("Seed must be between 0 and 999999");
  let v = seed + 1;
  const rand = () => {
    v = (Math.imul(1664525, v) + 1013904223) >>> 0;
    return v / 4294967296;
  };
  const chars = CHARTS.shoal.rows.join("").split("");
  const candidates = chars
    .map((c, i) => i)
    .filter((i) => i < 24 && chars[i] === "." && chars[48 - i] === ".");
  for (let k = candidates.length - 1; k > 0; k--) {
    const j = Math.floor(rand() * (k + 1));
    [candidates[k], candidates[j]] = [candidates[j], candidates[k]];
  }
  let dropped = 0;
  for (const i of candidates) {
    chars[i] = chars[48 - i] = "#";
    const rows = chars.join("").match(/.{7}/g);
    const a = analyze(fromRows(rows));
    if (a.islands.length === 1 && a.counts.shared >= 12) dropped++;
    else chars[i] = chars[48 - i] = ".";
    if (dropped === 4) break;
  }
  return {
    name: "Sounding " + String(seed).padStart(3, "0"),
    note: "Seeded chart · paired reefs",
    rows: chars.join("").match(/.{7}/g),
  };
}
export const STUDIES = {
  hinge: {
    name: "The Hinge",
    note: "Cut a shared crossing",
    hint: "E4 meets the tail of the island. Close the central crossing at D4.",
    rows: [
      "#######",
      "#######",
      "###T.C#",
      "##...##",
      "###.###",
      "###.###",
      "#######",
    ],
  },
  wake: {
    name: "In Your Wake",
    note: "Find the winning return seal",
    hint: "Slide one step west. The square you leave is a legal seal.",
    rows: [
      "#######",
      "###.###",
      "#..C.##",
      "##.T.##",
      "#######",
      "#######",
      "#######",
    ],
  },
  inlet: {
    name: "Long Inlet",
    note: "Find the distant seal",
    hint: "Step down-left to D3, then look past the nearest square along the inlet.",
    rows: [
      "#######",
      "###.C##",
      "###.T##",
      "###..##",
      "##..###",
      "#######",
      "#######",
    ],
  },
};
export function chartFor(id, seed = 1) {
  const chart =
    id === "seed"
      ? seeded(seed)
      : Object.hasOwn(CHARTS, id)
        ? CHARTS[id]
        : Object.hasOwn(STUDIES, id)
          ? STUDIES[id]
          : null;
  if (!chart) throw Error("Unknown chart");
  return chart;
}

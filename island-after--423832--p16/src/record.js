import { fromRows, play } from "./engine.js";
import { chartFor, STUDIES } from "./charts.js";
export function fresh(chart = "shoal", mode = "solo", seed = 1) {
  return { format: "island-after/1", chart, mode, seed, moves: [] };
}
export function readRecord(value) {
  if (
    typeof value !== "object" ||
    !value ||
    value.format !== "island-after/1" ||
    typeof value.chart !== "string" ||
    !["solo", "duet"].includes(value.mode) ||
    !Number.isInteger(value.seed) ||
    value.seed < 0 ||
    value.seed > 999999 ||
    !Array.isArray(value.moves) ||
    value.moves.length > 47
  )
    throw Error("Unrecognized game record");
  if (Object.hasOwn(STUDIES, value.chart) && value.mode !== "solo")
    throw Error("Studies use solo mode");
  const chart = chartFor(value.chart, value.seed);
  const states = [fromRows(chart.rows)];
  const record = fresh(value.chart, value.mode, value.seed);
  for (const [i, m] of value.moves.entries()) {
    try {
      states.push(play(states.at(-1), m));
      record.moves.push({ to: m.to, seal: m.seal });
    } catch {
      throw Error("Invalid move at turn " + (i + 1));
    }
  }
  return { record, states, chart };
}

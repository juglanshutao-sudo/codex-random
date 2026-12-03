/* Six single-direction rings. Each frame is one equally spaced motor tick. */
function compileStory(input) {
  const { rings, start, end, cues, tickMs, dwell } = input;
  if (!Array.isArray(rings) || rings.length !== 6 || [start, end, ...cues.map(c => c.word)].some(w => typeof w !== "string" || w.length !== 6))
    throw Error("Exactly six one-character columns are required.");
  if (!Number.isInteger(dwell) || dwell < 1 || !Number.isFinite(tickMs) || tickMs <= 0)
    throw Error("Dwell and tick duration must be positive.");
  if (rings.some(r => typeof r !== "string" || r.length < 2 || !/^[ A-Z]+$/.test(r) || new Set(r).size !== r.length))
    throw Error("A cassette needs unique uppercase ASCII letters or spaces.");
  const idx = (word) => rings.map((r, i) => r.indexOf(word[i]));
  const from = idx(start), to = idx(end);
  if ([...from, ...to].includes(-1)) throw Error("A station letter is missing from its cassette.");
  const distance = (a, b, i) => (b - a + rings[i].length) % rings[i].length;
  const offset = word => idx(word).map((p, i) => p < 0 ? Infinity : distance(from[i], p, i));
  const limit = offset(end);
  // Cues have an authored order. Keep a longest feasible subsequence inside
  // the six closed arcs, breaking equal-length ties by earlier cue order.
  const fits = (a, b) => a.every((v, i) => v <= b[i]);
  const nodes = cues.map((c, i) => ({ ...c, order: i, pos: offset(c.word) }))
    .filter(n => fits(n.pos, limit) && n.word !== start && n.word !== end);
  const paths = nodes.map(() => []);
  let best = [];
  for (let j = 0; j < nodes.length; j++) {
    let prior = [];
    for (let k = 0; k < j; k++) {
      if (nodes[k].word !== nodes[j].word && fits(nodes[k].pos, nodes[j].pos) && paths[k].length > prior.length)
        prior = paths[k];
    }
    paths[j] = [...prior, nodes[j]];
    if (paths[j].length > best.length) best = paths[j];
  }
  const selected = [{word:start, ...input.departure}, ...best, {word:end, ...input.arrival}];
  const frames = [], stops = [], pos = from.slice();
  function emit(stop, phase) {
    const word = pos.map((p, i) => rings[i][p]).join("");
    frames.push({ pos: pos.slice(), word, stop, phase });
  }
  function move(word, phase, onTick) {
    const target = idx(word);
    const travel = pos.map((p, i) => distance(p, target[i], i));
    const steps = Math.max(...travel);
    for (let step = 1; step <= steps; step++) {
      for (let i = 0; i < 6; i++) if (step <= travel[i]) pos[i] = (pos[i] + 1) % rings[i].length;
      onTick(step === steps, phase);
    }
    return travel;
  }
  for (let s = 0; s < selected.length; s++) {
    const cue = selected[s];
    const travel = move(cue.word, "out", last => emit(last ? s : null, "out"));
    if (s === 0 || !travel.some(Boolean)) emit(s, "out");
    const first = frames.length - 1;
    const duration = s === 0 ? 2 : dwell;
    for (let beat = 1; beat < duration; beat++) emit(s, "out");
    stops.push({ ...cue, first, last: frames.length - 1, travel });
  }
  const arrivalFrame = frames.length - 1;
  // The last physical step returns to frame zero (no jump at the seam).
  move(start, "return", last => { if (!last) emit(null, "return"); });
  return { frames, stops, limit, arrivalFrame, excluded: cues.filter((_, i) => !best.some(c => c.order === i)).map(c => c.word) };
}
if (typeof module !== "undefined") module.exports = compileStory;

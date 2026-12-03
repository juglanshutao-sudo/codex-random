/* Recompute a single dispatch interval with a delayed motor start. Stop
   at the original dispatch deadline, even when the new reading is missed. */
function runDelayTrial(input, score, stopIndex, wheel, lag) {
  const target = score.stops[stopIndex], previous = score.stops[stopIndex-1];
  if (!target || !previous || !Number.isInteger(wheel) || wheel < 0 || wheel >= input.rings.length)
    throw new RangeError("Choose an existing leg and wheel.");
  const origin = score.frames[previous.last].pos;
  const deadline = target.last - previous.last;
  if (!Number.isInteger(lag) || lag < 0 || lag > deadline)
    throw new RangeError("Delay must fit within the observed interval.");
  const frames = [];
  for (let tick=0; tick<=deadline; tick++) {
    const pos = origin.map((p, i) => {
      const elapsed = Math.max(0, tick-(i===wheel ? lag : 0));
      return (p + Math.min(target.travel[i],elapsed)) % input.rings[i].length;
    });
    const word = pos.map((v,i)=>input.rings[i][v]).join("");
    frames.push({pos, word, matches:word===target.word});
  }
  const first = frames.findIndex(f => f.matches);
  return {frames, deadline, first, count:frames.filter(f => f.matches).length};
}
if (typeof module !== "undefined") module.exports = runDelayTrial;

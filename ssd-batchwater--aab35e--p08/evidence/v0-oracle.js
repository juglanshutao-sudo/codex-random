// V0: independent integer dry-mass oracle for the two scheduled pours.
const samples = [
  {bin: "sand", minute: 480, pct: 4}, {bin: "sand", minute: 630, pct: 6},
  {bin: "stone", minute: 465, pct: 0.5}, {bin: "stone", minute: 660, pct: 3}
];
function trial(minute) {
  const details = [["sand", 500, 1], ["stone", 1000, 2]].map(([bin, od, absorption]) => {
    const chosen = samples.filter(s => s.bin === bin && s.minute <= minute)
      .sort((a, b) => b.minute - a.minute)[0];
    if (!chosen) throw Error("uncovered");
    return {bin, minute: chosen.minute, wet: od * (1 + chosen.pct / 100),
      free: od * ((chosen.pct - absorption) / 100)};
  });
  const water = 180 - details.reduce((sum, row) => sum + row.free, 0);
  return {minute, wet: details.map(x => Math.round(x.wet)), water,
    samples: details.map(x => x.minute), total: Math.round(water + details.reduce((s, x) => s + x.wet, 0))};
}
const trials = [trial(600), trial(630)];
if (JSON.stringify(trials.map(x => [...x.wet, x.water, x.total])) !==
    JSON.stringify([[520,1005,180,1705],[530,1005,170,1705]])) throw Error("oracle mismatch");
console.log(JSON.stringify(trials, null, 2));

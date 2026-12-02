// Integer-abundance profile for repeated equal-effort removals.
(function (root) {
  "use strict";
  const cutoff = 3.841458820694124;
  const maxCap = 50000;

  function fit(counts, cap) {
    if (!Array.isArray(counts) || counts.length < 2 || counts.length > 60 ||
        counts.some(c => !Number.isSafeInteger(c) || c < 0)) {
      throw new Error("Enter 2–60 whole, nonnegative catches in survey order.");
    }
    const total = counts.reduce((a, b) => a + b, 0);
    if (!Number.isSafeInteger(cap) || cap < total || cap > maxCap || cap < 0) {
      throw new Error("Use a whole search cap from the total catch through 50,000.");
    }
    const passes = counts.length;
    // At N = C the binomial coefficients telescope to C! / product(c!).
    const factorial = [0];
    for (let n = 1; n <= total; n++) factorial.push(factorial[n - 1] + Math.log(n));
    let logChoices = factorial[total] - counts.reduce((s, c) => s + factorial[c], 0);
    const initialFailures = counts.reduce((s, c, i) => s + i*c, 0);
    const profile = [];
    let peak = 0;
    for (let n = total; n <= cap; n++) {
      if (n > total) logChoices += Math.log1p(total / (n - total));
      const failures = initialFailures + passes * (n - total);
      const exposure = total + failures;
      const p = exposure === 0 ? null : total / exposure;
      const logLikelihood = logChoices +
        (total ? total * Math.log(p) : 0) +
        (failures ? failures * Math.log1p(-p) : 0);
      profile.push({n, p, logLikelihood});
      if (logLikelihood > profile[peak].logLikelihood) peak = profile.length - 1;
    }
    const best = profile[peak];
    let ranges = [];
    for (const point of profile) {
      point.deviance = 2 * (best.logLikelihood - point.logLikelihood);
      if (point.deviance <= cutoff) {
        const previous = ranges[ranges.length - 1];
        if (previous && previous[1] + 1 === point.n) previous[1] = point.n;
        else ranges.push([point.n, point.n]);
      }
    }
    const open = ranges[ranges.length - 1][1] === cap;
    const status = !total ? "unidentified" : best.n === cap ? "peak-at-cap" :
      open ? "support-at-cap" : "interior";
    return {counts, cap, total, profile, best: total ? best : null, ranges, open, status, cutoff};
  }

  if (typeof module !== "undefined" && module.exports) module.exports = {fit, cutoff, maxCap};
  else root.removal = {fit, cutoff, maxCap};
})(globalThis);

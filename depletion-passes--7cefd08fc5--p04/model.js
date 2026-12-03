// Integer-abundance profile for repeated equal-effort removals.
(function (root) {
  "use strict";
  const cutoff = 3.841458820694124;
  const maxCap = 50000;

  function tailBounds(total, passes, previousRemovals, logFactorialProduct, cap, scannedPeak) {
    if (total === 0) {
      return {status: "unidentified", logLimit: 0, unseenLogUpper: 0, devianceBounds: [0, 0]};
    }
    const logLimit = total * (Math.log(total / passes) - 1) - logFactorialProduct;
    const firstUnseen = cap + 1;
    // Exposure at n is k*n-D. Bound the O(1/n) remainder uniformly for n>=firstUnseen.
    // See stages/tail-derivation.md for the inequalities and the global-peak bracket.
    const exposurePerIndividual = passes - previousRemovals / firstUnseen;
    const failuresPerIndividual = passes - (previousRemovals + total) / firstUnseen;
    const coefficient = -total * (total - 1) / 2 +
      total * previousRemovals / exposurePerIndividual +
      total * total / (2 * failuresPerIndividual);
    const unseenLogUpper = logLimit + Math.max(0, coefficient / firstUnseen);
    const lower = 2 * Math.max(0, scannedPeak - logLimit);
    const upper = Math.max(lower, 2 * (unseenLogUpper - logLimit));
    // Keep near-equality inconclusive, including roundoff in accumulated log coefficients.
    const clearance = 1e-8 + 64 * Number.EPSILON * (cap + 1) * (1 + logFactorialProduct);
    const status = lower > cutoff + clearance ? "excluded" :
      upper < cutoff - clearance ? "supported" : "undetermined";
    return {status, logLimit, unseenLogUpper, devianceBounds: [lower, upper], clearance};
  }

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
    const logFactorialProduct = counts.reduce((s, c) => s + factorial[c], 0);
    let logChoices = factorial[total] - logFactorialProduct;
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
    const previousRemovals = (passes - 1) * total - initialFailures;
    const tail = tailBounds(total, passes, previousRemovals, logFactorialProduct, cap, best.logLikelihood);
    return {counts, cap, total, profile, tail, best: total ? best : null, ranges, open, status, cutoff};
  }

  if (typeof module !== "undefined" && module.exports) module.exports = {fit, cutoff, maxCap};
  else root.removal = {fit, cutoff, maxCap};
})(globalThis);

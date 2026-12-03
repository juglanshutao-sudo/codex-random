// Balanced two-way random-effects ANOVA for one observation per cell.
(function (scope) {
  "use strict";
  function parseMatrix(text) {
    if (!text.trim()) throw Error("Enter at least two subjects and two raters.");
    return text.replace(/^(?:\r?\n)+|(?:\r?\n)+$/g, "").split(/\r?\n/).map((line, i) => {
      // Empty CSV/TSV fields, including trailing fields, are missing observations.
      const fields = line.includes(",") ? line.split(",") :
        line.includes("\t") ? line.split("\t") : line.trim().split(/\s+/);
      return fields.map((field, j) => {
        if (!/^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(field.trim()))
          throw Error("Missing or invalid score at row " + (i+1) + ", column " + (j+1) + ".");
        return Number(field);
      });
    });
  }

  // A binary64 is an integer mantissa times a power of two. Align those units
  // once, so identical rows and tiny genuine contrasts survive ANOVA subtraction.
  const bits = new DataView(new ArrayBuffer(8));
  function dyadic(x) {
    if (x === 0) return [0n, 0];
    bits.setFloat64(0, x);
    const word = bits.getBigUint64(0);
    const field = Number((word >> 52n) & 2047n);
    const fraction = word & ((1n << 52n) - 1n);
    const mantissa = field ? fraction + (1n << 52n) : fraction;
    return [x < 0 ? -mantissa : mantissa, field ? field - 1075 : -1074];
  }

  function summarize(matrix) {
    const n = matrix.length, r = matrix[0]?.length;
    if (!Array.isArray(matrix) || n < 2 || !Number.isInteger(r) || r < 2)
      throw Error("Use at least two subjects and two raters.");
    if (n * r > 100000) throw Error("Use 100,000 scores or fewer.");
    let unit = Infinity, low = Infinity, high = -Infinity;
    const rows = matrix.map(row => {
      if (!Array.isArray(row) || row.length !== r) throw Error("Every subject must have the same number of scores.");
      return row.map(x => {
        if (!Number.isFinite(x) || Math.abs(x) > 1e100) throw Error("Use finite scores with magnitude at most 1e100.");
        low = Math.min(low,x); high = Math.max(high,x);
        const pair = dyadic(x);
        if (pair[0]) unit = Math.min(unit,pair[1]);
        return pair;
      });
    });
    if (high > low && high-low < 1e-100) throw Error("Rescale scores to a spread of at least 1e-100.");
    if (!Number.isFinite(unit)) unit = 0;
    const columnSums = Array(r).fill(0n);
    let rowSquareSum=0n, scoreSquareSum=0n, total=0n;
    for (const row of rows) {
      let rowSum=0n;
      row.forEach(([mantissa,exponent],j) => {
        const value = mantissa ? mantissa << BigInt(exponent-unit) : 0n;
        rowSum += value;
        columnSums[j] += value;
        scoreSquareSum += value*value;
      });
      rowSquareSum += rowSum*rowSum;
      total += rowSum;
    }
    const columnSquareSum = columnSums.reduce((sum,v) => sum+v*v,0n);
    return {n,r,unit,rowSquareSum,columnSquareSum,scoreSquareSum,total};
  }

  function fitSummary({n,r,unit,rowSquareSum,columnSquareSum,scoreSquareSum,total}) {
    const scale = BigInt(n*r);
    const correction = total*total;
    const subjectSS = BigInt(n)*rowSquareSum - correction;
    const raterSS = BigInt(r)*columnSquareSum - correction;
    const residualSS = scale*scoreSquareSum - correction - subjectSS - raterSS;
    // Only the final ratios return to binary64. Shift a large numerator before
    // conversion so wide exponent ranges cannot overflow an intermediate Number.
    function ratio(num, denominator) {
      if (!num) return 0;
      const sign = num < 0n ? -1 : 1;
      const magnitude = num < 0n ? -num : num;
      const shift = Math.max(0,magnitude.toString(2).length-62);
      const mantissa = Number(magnitude >> BigInt(shift))/Number(denominator);
      const normalizedExp = Math.floor(Math.log2(mantissa));
      const value = (mantissa / 2**normalizedExp) * 2**(2*unit+shift+normalizedExp);
      if (value === 0) throw Error("A nonzero variance is too small to report. Rescale scores.");
      return sign*value;
    }
    const df = {subject:n-1,rater:r-1,residual:(n-1)*(r-1)};
    const anova = {};
    for (const [key,num] of Object.entries({subject:subjectSS,rater:raterSS,residual:residualSS})) {
      anova[key] = {ss:ratio(num,scale),df:df[key],ms:ratio(num,scale*BigInt(df[key]))};
    }
    const denom = scale*BigInt(df.residual);
    const raw = {
      subject:ratio(subjectSS*BigInt(r-1)-residualSS,denom*BigInt(r)),
      rater:ratio(raterSS*BigInt(n-1)-residualSS,denom*BigInt(n)),
      residual:anova.residual.ms
    };
    const bounded = Object.fromEntries(Object.entries(raw).map(([key,value]) => [key,Math.max(0,value)]));
    return {subjects:n,raters:r,anova,raw,bounded,clipped:Object.keys(raw).filter(key => raw[key]<0)};
  }

  function estimate(matrix) { return fitSummary(summarize(matrix)); }
  function project(parts, k) {
    if (!Number.isSafeInteger(k) || k < 1) throw Error("Panel size must be a positive integer.");
    const relError = parts.residual / k;
    const absError = (parts.rater + parts.residual) / k;
    const coefficient = error => parts.subject + error === 0 ? null : parts.subject/(parts.subject+error);
    return {k,relError,absError,relative:coefficient(relError),absolute:coefficient(absError)};
  }

  function study(matrix, maxPanel=20, target=0.8) {
    if (!Number.isInteger(maxPanel) || maxPanel<1 || maxPanel>200)
      throw Error("Panel limit must be a whole number between 1 and 200.");
    if (!Number.isFinite(target) || target <= 0 || target >= 1) throw Error("Choose a target strictly between 0 and 1.");
    const fit = estimate(matrix);
    const curve = Array.from({length:maxPanel},(_,i) => project(fit.bounded,i+1));
    function crossing(key) {
      const hit = curve.find(row => row[key] !== null && row[key] >= target);
      if (hit) return {status:"reached", k:hit.k};
      if (curve[0][key] === null) return {status:"undefined",k:null};
      return {status:fit.bounded.subject === 0 ? "unreachable" : "above budget",k:null};
    }
    return {...fit, maxPanel,target,curve,crossings:{relative:crossing("relative"),absolute:crossing("absolute")}};
  }

  const api = {parseMatrix,estimate,project,study};
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else scope.RaterBudget = api;
})(globalThis);

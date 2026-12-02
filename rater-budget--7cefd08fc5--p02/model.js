// Balanced two-way random-effects ANOVA for one observation per cell.
(function (scope) {
  "use strict";
  const mean = values => values.reduce((sum, x) => sum + x, 0) / values.length;
  const squares = values => values.reduce((sum, x) => sum + x * x, 0);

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

  function estimate(matrix) {
    const n = matrix.length, r = matrix[0]?.length;
    if (!Array.isArray(matrix) || n < 2 || !Number.isInteger(r) || r < 2)
      throw Error("Use at least two subjects and two raters.");
    if (n * r > 100000) throw Error("Use 100,000 scores or fewer.");
    for (const row of matrix) {
      if (!Array.isArray(row) || row.length !== r) throw Error("Every subject must have the same number of scores.");
      if (!row.every(x => Number.isFinite(x) && Math.abs(x) <= 1e100))
        throw Error("Use finite scores with magnitude at most 1e100.");
    }
    const base = matrix[0][0];
    const data = matrix.map(row => row.map(x => x - base));
    const scale = data.reduce((largest, row) => row.reduce((a,x) => Math.max(a,Math.abs(x)), largest), 0);
    if (scale > 0 && scale < 1e-100) throw Error("Rescale scores to a spread of at least 1e-100.");
    const rows = data.map(mean);
    const cols = Array.from({length:r}, (_,j) => mean(data.map(row => row[j])));
    const grand = mean(rows);
    const ss = {
      subject: r * squares(rows.map(x => x - grand)),
      rater: n * squares(cols.map(x => x - grand)),
      residual: data.reduce((s, row, i) => s + squares(row.map((x,j) => (x - rows[i]) - (cols[j] - grand))), 0)
    };
    const df = {subject:n-1, rater:r-1, residual:(n-1)*(r-1)};
    const anova = Object.fromEntries(Object.keys(ss).map(key => [key,{ss:ss[key],df:df[key],ms:ss[key]/df[key]}]));
    const mse = anova.residual.ms;
    const raw = {subject:(anova.subject.ms-mse)/r, rater:(anova.rater.ms-mse)/n, residual:mse};
    const bounded = Object.fromEntries(Object.entries(raw).map(([key,value]) => [key, Math.max(0,value)]));
    return {subjects:n,raters:r,anova,raw,bounded,clipped:Object.keys(raw).filter(key => raw[key] < 0)};
  }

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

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
  const exactParts = Symbol("common-denominator variance numerators");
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

  class NumericRangeError extends RangeError {}
  function checkSpread(low,high) {
    if (high>low && high-low<1e-100)
      throw new NumericRangeError("Rescale scores to a spread of at least 1e-100.");
  }

  function summarize(matrix, keepOmissions = false) {
    const n = matrix.length, r = matrix[0]?.length;
    if (!Array.isArray(matrix) || n < 2 || !Number.isInteger(r) || r < 2)
      throw Error("Use at least two subjects and two raters.");
    if (n * r > 100000) throw Error("Use 100,000 scores or fewer.");
    let unit = Infinity, low = Infinity, high = -Infinity;
    const minima = keepOmissions ? Array(r).fill(Infinity) : null;
    const maxima = keepOmissions ? Array(r).fill(-Infinity) : null;
    const rows = matrix.map(row => {
      if (!Array.isArray(row) || row.length !== r) throw Error("Every subject must have the same number of scores.");
      return row.map((x,j) => {
        if (!Number.isFinite(x) || Math.abs(x) > 1e100) throw Error("Use finite scores with magnitude at most 1e100.");
        low = Math.min(low,x); high = Math.max(high,x);
        if (keepOmissions) {
          minima[j]=Math.min(minima[j],x);
          maxima[j]=Math.max(maxima[j],x);
        }
        const pair = dyadic(x);
        if (pair[0]) unit = Math.min(unit,pair[1]);
        return pair;
      });
    });
    checkSpread(low,high);
    if (!Number.isFinite(unit)) unit = 0;
    const columnSums = Array(r).fill(0n);
    const columnSquares = keepOmissions ? Array(r).fill(0n) : null;
    const rowProducts = keepOmissions ? Array(r).fill(0n) : null;
    let rowSquareSum=0n, scoreSquareSum=0n, total=0n;
    for (const row of rows) {
      let rowSum=0n;
      const aligned = row.map(([mantissa,exponent],j) => {
        const value = mantissa ? mantissa << BigInt(exponent-unit) : 0n;
        rowSum += value;
        columnSums[j] += value;
        const square = value*value;
        scoreSquareSum += square;
        if (keepOmissions) columnSquares[j] += square;
        return value;
      });
      if (keepOmissions) aligned.forEach((value,j) => { rowProducts[j] += rowSum*value; });
      rowSquareSum += rowSum*rowSum;
      total += rowSum;
    }
    const columnSquareSum = columnSums.reduce((sum,v) => sum+v*v,0n);
    return {n,r,unit,rowSquareSum,columnSquareSum,scoreSquareSum,total,columnSums,columnSquares,rowProducts,minima,maxima};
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
      if (value === 0) throw new NumericRangeError("A nonzero variance is too small to report. Rescale scores.");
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
    const exact = [BigInt(n)*(subjectSS*BigInt(r-1)-residualSS),
                   BigInt(r)*(raterSS*BigInt(n-1)-residualSS), scale*residualSS].map(v=>v<0n ? 0n : v);
    Object.defineProperty(bounded,exactParts,{value:exact});
    return {subjects:n,raters:r,anova,raw,bounded,clipped:Object.keys(raw).filter(key => raw[key]<0)};
  }

  function estimate(matrix) { return fitSummary(summarize(matrix)); }
  function project(parts, k) {
    if (!Number.isSafeInteger(k) || k < 1) throw Error("Panel size must be a positive integer.");
    const relError = parts.residual / k;
    const absError = (parts.rater + parts.residual) / k;
    const coefficient = error => parts.subject + error === 0 ? null : parts.subject/(parts.subject+error);
    if (parts[exactParts]) {
      const [p,r,e]=parts[exactParts];
      const signal=p*BigInt(k);
      function exactCoefficient(error) {
        const total=signal+error;
        if (!total) return null;
        if (!signal) return 0;
        // Long division rounded at the scale of this ratio, including subunit values.
        const shift=Math.max(0,total.toString(2).length-signal.toString(2).length)+56;
        const q=(signal << BigInt(shift))/total;
        return Number(q)*2**(-Math.min(shift,1022))*2**(-Math.max(0,shift-1022));
      }
      return {k,relError,absError,relative:exactCoefficient(e),absolute:exactCoefficient(r+e)};
    }
    return {k,relError,absError,relative:coefficient(relError),absolute:coefficient(absError)};
  }

  function checkDesign(maxPanel,target) {
    if (!Number.isInteger(maxPanel) || maxPanel<1 || maxPanel>200)
      throw Error("Panel limit must be a whole number between 1 and 200.");
    const text=String(target).trim();
    if (text.length>256) throw Error("Use a decimal target of at most 256 characters.");
    const match=/^\+?(\d*\.?\d+|\d+\.)(?:e([+-]?\d+))?$/i.exec(text);
    if (!match) throw Error("Choose a decimal target strictly between 0 and 1.");
    const exponent=Number(match[2] || 0);
    if (Math.abs(exponent)>400) throw Error("Use a target exponent between -400 and 400.");
    const [integer,fraction=""]=match[1].split(".");
    const digits=(integer+fraction).replace(/^0+/,"");
    const places=fraction.length-exponent;
    if (!digits || places<digits.length) throw Error("Choose a target strictly between 0 and 1.");
    const canonical="0."+digits.padStart(places,"0").replace(/0+$/,"");
    // The input text has already passed both length and exponent validation.
    // If expansion is too long, retaining that text guarantees a parseable export,
    // including exponents that would exceed 400 after scientific normalization.
    const exportText=canonical.length<=256 ? canonical : text;
    return {text:exportText,approx:Number(text),a:BigInt(digits),b:10n**BigInt(places)};
  }

  function crossings(parts, limit, target) {
    const [p,r,e]=parts[exactParts];
    const {a,b}=target;
    function first(error) {
      if (p===0n) return {status:error===0n ? "undefined" : "unreachable",k:null};
      const numerator=a*error, denominator=(b-a)*p;
      const count=(numerator+denominator-1n)/denominator;
      return count>BigInt(limit) ? {status:"above budget",k:null} : {status:"reached",k:Math.max(1,Number(count))};
    }
    return {relative:first(e),absolute:first(e+r)};
  }

  function study(matrix, maxPanel=20, target=0.8) {
    const decimal=checkDesign(maxPanel,target);
    const fit = estimate(matrix);
    const curve = Array.from({length:maxPanel},(_,i) => project(fit.bounded,i+1));
    return {...fit,maxPanel,target:decimal.approx,targetDecimal:decimal.text,curve,crossings:crossings(fit.bounded,maxPanel,decimal)};
  }

  function sensitivity(matrix,maxPanel=20,target=0.8) {
    const decimal=checkDesign(maxPanel,target);
    const s = summarize(matrix,true);
    function describe(scenario,subjects,raters,fit,status="too few levels",reason) {
      const unavailable = {status,k:null};
      const decisions = fit ? crossings(fit.bounded,maxPanel,decimal) : {relative:unavailable,absolute:unavailable};
      return {scenario,subjects,raters,...decisions,raw:fit?.raw || null,...(reason ? {reason} : {})};
    }
    const rows=[describe("Full sample",s.n,s.r,fitSummary(s))];
    function subsetScenario(label,n,r,refit) {
      if (n<2 || r<2) return describe(label,n,r,null);
      try {
        return describe(label,n,r,refit());
      } catch (error) {
        if (!(error instanceof NumericRangeError)) throw error;
        return describe(label,n,r,null,"outside numeric range",error.message);
      }
    }
    // The most extreme remaining column is either the first or the second
    // extremum. Retain ties, so deleting one of two tied columns stays valid.
    const columnOrder = Array.from({length:s.r},(_,j)=>j);
    const lowOrder=[...columnOrder].sort((a,b)=>s.minima[a]-s.minima[b]);
    const highOrder=[...columnOrder].sort((a,b)=>s.maxima[b]-s.maxima[a]);
    for (const j of columnOrder) {
      rows.push(subsetScenario("Omit rater "+(j+1),s.n,s.r-1,()=>{
        const lo=lowOrder[0]===j ? lowOrder[1] : lowOrder[0];
        const hi=highOrder[0]===j ? highOrder[1] : highOrder[0];
        checkSpread(s.minima[lo],s.maxima[hi]);
        const sum=s.columnSums[j], squares=s.columnSquares[j];
        return fitSummary({...s,r:s.r-1,total:s.total-sum,scoreSquareSum:s.scoreSquareSum-squares,
          columnSquareSum:s.columnSquareSum-sum*sum,rowSquareSum:s.rowSquareSum-2n*s.rowProducts[j]+squares});
      }));
    }
    for (let parity=0;parity<=1;parity++) {
      const subset=matrix.filter((_,i)=>i%2===parity);
      rows.push(subsetScenario(parity===0 ? "Odd subject rows" : "Even subject rows",
        subset.length,s.r,()=>estimate(subset)));
    }
    return {maxPanel,target:decimal.approx,targetDecimal:decimal.text,rows};
  }

  function sensitivityCSV(result) {
    const lines=[["scenario","subjects","observed_raters","panel_limit","target","G_status","G_min_panel",
      "Phi_status","Phi_min_panel","raw_subject","raw_rater","raw_residual"]];
    for (const row of result.rows)
      lines.push([row.scenario,row.subjects,row.raters,result.maxPanel,result.targetDecimal,row.relative.status,row.relative.k,
        row.absolute.status,row.absolute.k,row.raw?.subject,row.raw?.rater,row.raw?.residual]);
    if (result.rows.some(row => row.reason)) {
      lines[0].push("reason");
      result.rows.forEach((row,i) => lines[i+1].push(row.reason || ""));
    }
    return lines.map(line=>line.join(",")).join("\n")+"\n";
  }
  const api = {parseMatrix,estimate,project,study,sensitivity,sensitivityCSV};
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else scope.RaterBudget = api;
})(globalThis);

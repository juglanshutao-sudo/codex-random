// All balance and percentile-branch comparisons use exact millionth-unit integers.
const Sieve = (() => {
  const scale = 1000000n;
  function read(value, name, maximum = 1000000) {
    if (!["string", "number"].includes(typeof value)) throw Error(name + "需填写数值。");
    const raw = String(value).trim();
    if (!/^\d+(?:\.\d{1,6})?$/.test(raw) || !Number.isFinite(Number(raw)) || Number(raw) > maximum) {
      throw Error(name + "需为 0 至 " + maximum + " 的数值，最多六位小数。");
    }
    const [integer, fraction = ""] = raw.split(".");
    return BigInt(integer) * scale + BigInt(fraction.padEnd(6, "0"));
  }
  function units(n) { return Number(n) / Number(scale); }
  function invert(points, total, requested) {
    const target = read(requested, "目标分位", 100);
    if (target === 0n || target === 100n * scale) throw Error("目标分位需在 0 与 100 之间。");
    const percent = units(target);
    const compare = p => 100n * scale * p.finer - target * total;
    const bracket = pts => pts.map(p => ({mm:p.mm, passing_pct:p.passing_pct}));
    const exact = points.filter(p => compare(p) === 0n);
    if (exact.length) {
      const first = exact[0], last = exact.at(-1);
      return first === last
        ? {percent, kind:"measured", mm:first.mm, points:bracket([first])}
        : {percent, kind:"plateau", lower_mm:first.mm, upper_mm:last.mm, points:bracket([first,last])};
    }
    if (compare(points[0]) > 0n) {
      return {percent, kind:"below", upper_mm:points[0].mm, points:bracket([points[0]])};
    }
    if (compare(points.at(-1)) < 0n) {
      return {percent, kind:"above", lower_mm:points.at(-1).mm, points:bracket([points.at(-1)])};
    }
    const i = points.findIndex(p => compare(p) > 0n);
    const lo = points[i-1], hi = points[i];
    const weight = Number(-compare(lo)) / Number(100n * scale * (hi.finer - lo.finer));
    const mm = Math.exp(Math.log(lo.mm) + weight * (Math.log(hi.mm) - Math.log(lo.mm)));
    return {percent, kind:"interpolated", mm, points:bracket([lo, hi])};
  }
  function analyze(s) {
    if (!s || typeof s.name !== "string" || !s.name.trim() || s.name.length > 160) throw Error("请输入样品编号（1–160 字符）。");
    const initial = read(s.initial_g, "筛前干样质量");
    if (!initial) throw Error("筛前干样质量需大于零。");
    const tol = read(s.tolerance_pct, "闭合容差", 100);
    const pan = read(s.pan_g, "底盘净质量");
    if (!Array.isArray(s.sieves) || !s.sieves.length || s.sieves.length > 128) throw Error("需录入 1–128 层筛。");
    let previous = null, total = pan;
    const stack = s.sieves.map((row, i) => {
      if (!row || typeof row !== "object") throw Error("筛层格式错误。");
      const aperture = read(row.mm, "第 " + (i+1) + " 层孔径");
      const mass = read(row.retained_g, "第 " + (i+1) + " 层留存");
      if (!aperture || (previous !== null && aperture >= previous)) throw Error("第 " + (i+1) + " 层孔径须大于零且由粗至细严格递减。");
      previous = aperture;
      total += mass;
      return {mm:units(aperture), mass};
    });
    if (!total) throw Error("各筛与底盘的实收质量总和需大于零。");
    const delta = total - initial;
    const abs = delta < 0n ? -delta : delta;
    const within = abs * 100n * scale <= tol * initial;
    let cumulative = 0n;
    const points = stack.map(({mm, mass}) => {
      cumulative += mass;
      const finer = total - cumulative;
      return {mm, retained_g:units(mass), cumulative_retained_g:units(cumulative), finer,
        passing_pct:100 * Number(finer) / Number(total)};
    });
    const ascending = [...points].reverse();
    const custom = units(read(s.target_pct, "目标分位", 100));
    if (!(custom > 0 && custom < 100)) throw Error("目标分位需在 0 与 100 之间。");
    const targets = [...new Set([10, 30, 50, 60, 90, custom])].sort((a,b) => a-b);
    return {basis:"recovered_mass", initial_g:units(initial), recovered_g:units(total), pan_g:units(pan),
      delta_g:units(delta), delta_pct:100 * Number(delta)/Number(initial), tolerance_pct:units(tol),
      status:within ? "within_tolerance" : "review_required",
      rows:points.map(({finer, ...row}) => row),
      percentiles:targets.map(percent => within ? invert(ascending,total,percent) : {percent,kind:"withheld",points:[]})};
  }
  function report(input) {
    return {format:"sieve-passport/1", input:structuredClone(input), result:analyze(input)};
  }
  function readReport(doc) {
    if (doc?.format !== "sieve-passport/1") throw Error("记录格式须为 sieve-passport/1。");
    analyze(doc.input);
    return structuredClone(doc.input);
  }
  return {analyze,report,readReport};
})();
if (typeof module !== "undefined" && module.exports) module.exports = Sieve;

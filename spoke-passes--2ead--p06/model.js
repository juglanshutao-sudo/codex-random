(function (root) {
  "use strict";
  const sides = ["L", "R"];
  const validNumber = x => typeof x === "number" && Number.isFinite(x);
  const field = x => typeof x === "string" && x.trim().length > 0;
  function requireValue(test, message) { if (!test) throw new Error(message); }
  function calibration(c) {
    requireValue(c && ["id","instrument","material","diameter","source","version"].every(k => field(c[k])), "标定表须有编号、仪器、材料、线径、来源和版本");
    requireValue(Array.isArray(c.points) && c.points.length >= 2, "标定表至少需要两个点");
    let last = null, sign = 0;
    for (const p of c.points) {
      requireValue(Array.isArray(p) && p.length === 2 && p.every(validNumber) && p[1] > 0, "标定点须为读数与正张力 kgf");
      if (last) {
        const d = Math.sign(p[1] - last[1]);
        requireValue(p[0] > last[0] && d !== 0 && (!sign || sign === d), "标定点按读数递增排列，张力须严格单调");
        sign = d;
      }
      last = p;
    }
  }
  function convert(raw, table) {
    const pts = table.points;
    if (raw < pts[0][0] || raw > pts.at(-1)[0]) return null;
    const i = pts.findIndex(p => p[0] >= raw);
    if (pts[i][0] === raw) return pts[i][1];
    const [a, b] = pts[i-1], [c, d] = pts[i];
    return b + (raw-a)*(d-b)/(c-a);
  }
  function validate(w) {
    requireValue(w && w.format === "spoke-passes/1" && field(w.name), "工单版本或名称无效");
    requireValue(Array.isArray(w.tables) && w.tables.length > 0, "缺少标定表");
    const ids = new Set();
    w.tables.forEach(c => { calibration(c); requireValue(!ids.has(c.id), "标定编号重复"); ids.add(c.id); });
    requireValue(Array.isArray(w.passes) && w.passes.length > 0, "至少需要一轮测量");
    const names = new Set();
    for (const p of w.passes) {
      requireValue(p && field(p.name) && !names.has(p.name), "轮次名称缺失或重复"); names.add(p.name);
      const b = p.basis;
      requireValue(b && ["wheel","origin","view","direction"].every(k=>field(b[k])) && typeof b.sides === "string" && /^[LR]{4,72}$/.test(b.sides) && sides.every(s=>b.sides.includes(s)), "清点基准需要轮组、起始孔、观察面、方向与 4–72 孔左右序列");
      for (const s of sides) {
        const t = p.setup?.[s];
        requireValue(t && ["table","instrument","material","diameter"].every(k=>field(t[k])), "两侧均需仪器与辐条规格");
      }
      requireValue(Array.isArray(p.readings) && p.readings.every(r => r && Number.isInteger(r.pos) && r.pos>=1 && r.pos<=b.sides.length && (r.raw === null || validNumber(r.raw))), "读数须为轮圈范围内的整数孔位与有限数字，或留空");
    }
    requireValue(validNumber(w.band) && w.band >= 0 && w.band <= 100, "允差须在 0–100% 内");
    for (const s of sides) requireValue(w.targets && (w.targets[s] === null || validNumber(w.targets[s]) && w.targets[s] > 0), "侧目标须为正数或留空");
    return w;
  }
  function compatible(a,b) { return ["wheel","origin","view","direction","sides"].every(k=>a[k] === b[k]); }
  function inspect(w, p) {
    const rows = Array.from(p.basis.sides, (side, i) => {
      const pos = i+1, obs = p.readings.filter(r=>r.pos === pos), cfg = p.setup[side];
      const table = w.tables.find(t=>t.id===cfg.table);
      const match = table && ["instrument","material","diameter"].every(k=>table[k]===cfg[k]);
      let status = "有效", raw = obs.length===1 ? obs[0].raw : null, kgf = null;
      if (obs.length > 1) status = "重号";
      else if (raw === null) status = "缺读";
      else if (!match) status = "标定不匹配";
      else { kgf = convert(raw, table); if (kgf === null) status = "超量程"; }
      return {pos,side,raw,kgf,status};
    });
    const stats = {};
    for (const s of sides) {
      const all = rows.filter(r=>r.side===s), vals=all.filter(r=>r.kgf!==null);
      const mean = vals.length ? vals.reduce((acc,r)=>acc+r.kgf,0)/vals.length : null;
      stats[s] = {count:vals.length,total:all.length,mean,complete:all.length===vals.length};
      for (const r of all) {
        r.sidePct = r.kgf === null ? null : 100*(r.kgf/mean-1);
        r.targetPct = r.kgf === null || w.targets[s] === null ? null : 100*(r.kgf/w.targets[s]-1);
      }
    }
    return {rows,stats};
  }
  function compare(w, i, j) {
    const before = w.passes[i], after = w.passes[j], a=inspect(w,before), b=inspect(w,after);
    const aligned = compatible(before.basis, after.basis);
    const rows = b.rows.map((r,k)=>{
      const prev=a.rows[k];
      const why = !aligned ? "清点基准不同" : i===j ? "同一轮次" : prev.status!=="有效" ? "前轮"+prev.status : r.status!=="有效" ? "本轮"+r.status : "";
      return {...r, previous:aligned ? prev.kgf : null,delta:why ? null : r.kgf-prev.kgf,why};
    });
    const paired = {};
    for (const side of sides) {
      const common = rows.filter(row => row.side === side && row.delta !== null);
      const count = common.length;
      const average = key => count ? common.reduce((sum, row) => sum + row[key], 0) / count : null;
      paired[side] = {
        count, total: b.stats[side].total, beforeCount: a.stats[side].count, afterCount: b.stats[side].count,
        beforeMean: average("previous"), afterMean: average("kgf"), meanDelta: average("delta"),
        reason: !aligned ? "清点基准不同" : i === j ? "同一轮次" : !count ? "无共同有效孔位" : ""
      };
    }
    return {rows,stats:b.stats,priorStats:a.stats,aligned,paired};
  }
  function bandMark(row, mode, band) {
    if (row.status !== "有效") return {mark:"!", label:row.status, className:"invalid"};
    if (mode === "position") return {mark:"",label:"",className:"neutral"};
    const deviation = mode === "side" ? row.sidePct : row.targetPct;
    if (deviation === null) return {mark:"–", label:"未设目标", className:"unset"};
    if (deviation > band + 1e-9) return {mark:"↑",label:"高于参考带",className:"outside"};
    if (deviation < -band - 1e-9) return {mark:"↓",label:"低于参考带",className:"outside"};
    return {mark:"",label:"带内",className:"inside"};
  }
  function csv(text) {
    const lines=text.replace(/^\uFEFF/,"").trim().split(/\r?\n/);
    requireValue(/^pos,raw$/i.test(lines.shift().trim()), "首行应为 pos,raw");
    return lines.filter(l=>l.trim()).map((line,i)=>{
      const parts=line.split(",").map(s=>s.trim());
      requireValue(parts.length===2 && /^\d+$/.test(parts[0]) && (parts[1]==="" || /^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(parts[1]) && Number.isFinite(Number(parts[1]))), "CSV 第 "+(i+2)+" 行格式有误");
      return {pos:Number(parts[0]),raw:parts[1]==="" ? null : Number(parts[1])};
    });
  }
  const api={calibration,convert,validate,inspect,compare,bandMark,csv};
  if (typeof module !== "undefined" && module.exports) module.exports=api;
  else root.Spoke=api;
})(globalThis);

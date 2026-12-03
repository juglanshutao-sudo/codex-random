/* Shared, dependency-free regression and exchange format. */
(function (root) {
  "use strict";
  const factors = Object.freeze({"L/s": 1, "m3/h": 1 / 3.6, cfm: 0.4719474432});
  function fail(message) { throw new Error(message); }
  function finite(n, name) {
    if (typeof n !== "number" || !Number.isFinite(n)) fail(name + "必须是有限数值");
    return n;
  }
  function positive(n, name) {
    if (finite(n, name) <= 0) fail(name + "必须大于零");
    return n;
  }
  function numberCell(s, name) {
    if (!/^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i.test(s.trim())) fail(name + "需要十进制数");
    return finite(Number(s), name);
  }
  function readCsv(text) {
    const lines = text.replace(/^\uFEFF/, "").trim().split(/\r?\n/);
    if (lines.shift()?.trim() !== "pressure_pa,flow") fail("CSV 表头须为 pressure_pa,flow");
    return lines.map((line, i) => {
      const cells = line.split(",");
      if (cells.length !== 2) fail("CSV 第 " + (i+2) + " 行需要两列");
      return {pressure: numberCell(cells[0], "第 " + (i+1) + " 点压力"), flow: numberCell(cells[1], "第 " + (i+1) + " 点风量")};
    });
  }
  function writeCsv(rows) { return "pressure_pa,flow\n" + rows.map(r => r.pressure + "," + r.flow).join("\n") + "\n"; }
  function regression(rows) {
    const logs = rows.map(p => [Math.log(p.p), Math.log(p.q)]);
    let x = 0, y = 0;
    for (const [a,b] of logs) { x += a; y += b; }
    x /= logs.length; y /= logs.length;
    let xx=0, xy=0, yy=0;
    for (const [a,b] of logs) { xx += (a-x)**2; xy += (a-x)*(b-y); yy += (b-y)**2; }
    if (xx <= Number.EPSILON**2 * Math.max(1,x*x) * logs.length) fail("需要至少两个可区分的压力级");
    const n=xy/xx, intercept=y-n*x, c=Math.exp(intercept);
    positive(c,"回归系数");
    return {n,c,r2: logs.every(row => row[1] === logs[0][1]) ? null : Math.min(1,Math.max(0,(xy/Math.sqrt(xx*yy))**2)),
      predict: p => positive(Math.exp(y+n*(Math.log(p)-x)), "预测风量")};
  }
  function fit(run, referencePa=50) {
    positive(referencePa,"参考压力");
    for (const k of ["name","building","preparation","source"]) {
      if (typeof run[k] !== "string" || !run[k].trim()) fail("缺少场次信息 " + k);
    }
    positive(run.volumeM3,"建筑体积");
    if (!["original","before","after"].includes(run.stage)) fail("场次阶段无效");
    if (!["negative","positive"].includes(run.direction)) fail("试验方向无效");
    if (!["raw","corrected"].includes(run.pressureMode)) fail("压力须注明原始或已扣基线");
    if (run.flowKind !== "envelope") fail("请使用包络条件风量 Qenv；风机原始风量 Vr 需先换算");
    if (!Object.hasOwn(factors,run.flowUnit)) fail("风量单位需要 L/s、m3/h 或 cfm");
    if (!Array.isArray(run.readings) || run.readings.length<2 || run.readings.length>500) fail("每场需要 2–500 个读数");
    let baseline = 0;
    for (const [value, label] of [[run.baselinePrePa,"试前基线"],[run.baselinePostPa,"试后基线"]]) {
      if (run.pressureMode === "raw" || value != null) finite(value,label);
    }
    if (run.pressureMode === "raw") baseline = run.baselinePrePa / 2 + run.baselinePostPa / 2;
    const sign = run.direction === "negative" ? -1 : 1;
    const rows = run.readings.map((r,i) => {
      const label="第 " + (i+1) + " 点";
      const corrected=finite(finite(r.pressure,label+"压差")-baseline,label+"修正压力");
      if (corrected*sign<=0) fail(label+"修正后压差方向与场次不符或为零");
      const q=positive(positive(r.flow,label+"风量")*factors[run.flowUnit],label+"包络风量");
      return {id:i+1,raw:r.pressure,corrected,p:Math.abs(corrected),q};
    });
    const model=regression(rows), qRef=model.predict(referencePa);
    for (const r of rows) {
      r.pred=model.predict(r.p);
      r.residual=finite(r.q-r.pred,"残差");
      r.residPct=finite(100*(r.residual/r.pred),"相对残差");
      r.dropPct=null;
      if (rows.length>2) {
        try {
          const reduced=regression(rows.filter(p => p !== r));
          r.dropPct = finite(100*(reduced.predict(referencePa)/qRef-1),"单点影响");
        } catch { /* Reduced model may have no remaining pressure span. */ }
      }
    }
    const low=Math.min(...rows.map(r=>r.p)), high=Math.max(...rows.map(r=>r.p));
    const extrapolated=referencePa<low || referencePa>high;
    const warnings=[];
    if (extrapolated) warnings.push("参考压力在实测区间外，结果依赖幂律外推。");
    if (model.n<0.5 || model.n>1) warnings.push("指数超出常见建筑漏风区间 0.5–1，复核仪器、方向和读数。");
    if (rows.length<3) warnings.push("仅有两点，无法独立检验残差或计算逐点剔除影响。");
    if (run.pressureMode==="raw" && Math.abs(run.baselinePostPa-run.baselinePrePa)>low/2) warnings.push("前后基线漂移超过最低净压差的一半，低压点可能受扰。");
    return {referencePa,baseline,low,high,extrapolated,c:model.c,n:model.n,r2:model.r2,qRef,
      ach:positive(qRef*3.6/run.volumeM3,"换气次数"),warnings,rows};
  }
  function compare(runs,referencePa) {
    const before=runs.filter(r=>r.stage==="before"), after=runs.filter(r=>r.stage==="after");
    if (!before.length && !after.length) return {note:"设置同一建筑、同一封堵状态的一场改造前和一场改造后试验即可比较。"};
    if (before.length!==1 || after.length!==1) return {note:"对比需要恰好一场改造前和一场改造后试验。"};
    const a=before[0],b=after[0];
    for (const [key,title] of [["building","建筑"],["preparation","封堵状态"],["direction","压力方向"],["volumeM3","建筑体积"]]) {
      if (a[key]!==b[key]) return {note:title+"不一致，需分场复核。"};
    }
    try {
      const f=fit(a,referencePa),g=fit(b,referencePa);
      if (f.extrapolated || g.extrapolated) return {note:"至少一场需要外推，暂不归算前后差。"};
      if (f.warnings.length || g.warnings.length) return {note:"存在拟合警示，暂不归算前后差。"};
      return {before:a.name,after:b.name,differenceLS:g.qRef-f.qRef,percent:finite(100*(g.qRef/f.qRef-1),"对比差"),differenceACH:g.ach-f.ach};
    } catch(e) { return {note:e.message}; }
  }
  function validate(work) {
    if (!work || work.format!=="pressure-fit/1" || !Array.isArray(work.runs) || !work.runs.length || work.runs.length>50) fail("需要 pressure-fit/1 格式，含 1–50 场试验");
    work.runs.forEach(r => fit(r, work.referencePa));
    positive(work.referencePa,"参考压力");
    return work;
  }
  function residualCsv(f) {
    const keys=["id","raw","corrected","p","q","pred","residual","residPct","dropPct"];
    return "point,input_pressure_pa,net_signed_pa,abs_net_pa,measured_Ls,fitted_Ls,residual_Ls,residual_pct_of_fit,drop_point_change_qref_pct\n"+
      f.rows.map(r=>keys.map(k=>r[k]??"").join(",")).join("\n")+"\n";
  }
  function sensitivity(run, referencePa, options) {
    const full=fit(run,referencePa);
    const {minNetPa,pressureStepPa,flowStep}=options;
    for (const [value,label] of [[minNetPa,"最低净压"],[pressureStepPa,"压力舍入步长"],[flowStep,"风量舍入步长"]]) {
      if (finite(value,label)<0) fail(label+"应为非负数");
    }
    const points=full.rows.filter(row=>row.p>=minNetPa);
    if (points.length<2) fail("所选区间至少需要两个不同压力级的测点");
    const halfQ=flowStep*factors[run.flowUnit]/2, halfP=pressureStepPa/2;
    if (points.some(row=>row.q<=halfQ || row.p<=halfP)) fail("舍入边界触及零，请减小步长或提高最低净压");
    const xRef=Math.log(referencePa);
    function trial(point,shift) {
      const coords=points.map(row=>Math.log(row.p+(row.id===point?shift:0)));
      const center=coords.reduce((s,v)=>s+v,0)/coords.length;
      const span=coords.reduce((s,v)=>s+(v-center)**2,0);
      if (span<=Number.EPSILON**2*Math.max(1,center**2)*coords.length) fail("舍入情景内压力级重合，拟合无定义");
      let mid=0, lower=0, upper=0;
      // OLS fitted log-flow is a linear combination of the observed log-flows.
      for (let i=0;i<points.length;i++) {
        const w=1/points.length+(xRef-center)*(coords[i]-center)/span;
        const q=points[i].q;
        mid+=w*Math.log(q);
        lower+=w*Math.log(w>=0?q-halfQ:q+halfQ);
        upper+=w*Math.log(w>=0?q+halfQ:q-halfQ);
      }
      return {point,netShiftPa:shift,qRef:positive(Math.exp(mid),"情景风量"),
        flowLower:positive(Math.exp(lower),"低端风量"),flowUpper:positive(Math.exp(upper),"高端风量")};
    }
    const model=regression(points), base=trial(null,0), trials=[base];
    if (halfP>0) for (const row of points) {
      trials.push(trial(row.id,-halfP),trial(row.id,halfP));
    }
    const low=Math.min(...points.map(row=>row.p)),high=Math.max(...points.map(row=>row.p));
    return {referencePa,minNetPa,pressureStepPa,flowStep,flowUnit:run.flowUnit,
      pointIds:points.map(row=>row.id),low,high,n:model.n,extrapolated:referencePa<low||referencePa>high,
      fullQ:full.qRef,qRef:base.qRef,relativeToFullPct:points.length===full.rows.length ? 0 : finite(100*(base.qRef/full.qRef-1),"相对全场差值"),
      fixedPressureFlowBand:[base.flowLower,base.flowUpper],
      singlePointPressureResults:[Math.min(...trials.map(t=>t.qRef)),Math.max(...trials.map(t=>t.qRef))],
      combinedScenarioResults:[Math.min(...trials.map(t=>t.flowLower)),Math.max(...trials.map(t=>t.flowUpper))],trials};
  }
  const api={fit,compare,validate,readCsv,writeCsv,residualCsv,factors,sensitivity};
  if (typeof module==="object" && module.exports) module.exports=api;
  else root.PressureFit=api;
})(globalThis);

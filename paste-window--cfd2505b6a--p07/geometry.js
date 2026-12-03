"use strict";
const PasteWindow = (() => {
  const MAX_FLASHES = 3000;
  const DEFAULTS = {thicknesses: [0.08, 0.10, 0.12], area: 0.66, aspect: 1.5, web: 0.12};
  const decimal = /^(?:\d+(?:\.\d*)?|\.\d+)$/;

  function parseGerber(source) {
    let fmt, unit, selected, x, y, layer = "", component = "", ended = false;
    const apertures = new Map(), flashes = [];
    let line = 1, offset = 0, currentLine = 1, currentCommand = "";
    function fail(message) {
      throw new Error("第 " + currentLine + " 行 · " + message + (currentCommand ? " [" + currentCommand.slice(0, 85) + "]" : ""));
    }
    function advance(end) {
      for (; offset < end; offset++) if (source[offset] === "\n") line++;
    }
    function axis(raw, old, digits) {
      if (raw === undefined) {
        if (old === undefined) fail("首次定位须给出 X 和 Y");
        return old;
      }
      const n = raw.replace(/^[+-]/, ""), width = digits[0]+digits[1];
      if (n.length > width) fail("坐标超过 FS 声明位数");
      const padded = fmt.zero === "T" ? n.padEnd(width, "0") : n;
      return (raw[0] === "-" ? -1 : 1) * Number(padded) * unit / 10 ** digits[1];
    }
    function attribute(cmd) {
      const [key, value, side] = cmd.split(",");
      if (key === "TF.FileFunction") {
        if (value !== "Paste" || !["Top","Bot"].includes(side)) fail("仅支持 Paste,Top 或 Paste,Bot 焊膏层");
        layer = value + "," + side;
      } else if (key === "TF.FilePolarity" && value !== "Positive") fail("仅支持正极性文件");
      else if (key === "TO.C") component = value || "";
      else if (key === "TD" || key === "TD.C") component = "";
    }
    function extended(cmd) {
      let m;
      if ((m = /^FS([LT])AX([1-6])([1-6])Y([1-6])([1-6])$/.exec(cmd))) {
        if (fmt) fail("重复坐标格式");
        fmt = {zero:m[1], x:[+m[2],+m[3]], y:[+m[4],+m[5]]};
      } else if ((m = /^MO(MM|IN)$/.exec(cmd))) {
        if (unit) fail("重复单位");
        unit = m[1] === "MM" ? 1 : 25.4;
      } else if ((m = /^ADD([1-9]\d*)([CRO]),(.+)$/.exec(cmd))) {
        if (!unit) fail("定义孔径前须声明 MO");
        const [id, shape, dims] = [+m[1],m[2],m[3].split("X")];
        if (!Number.isSafeInteger(id) || id < 10 || apertures.has(id)) fail("孔径编号无效或重复");
        if (dims.length !== (shape === "C" ? 1 : 2)) fail("孔径含内孔或尺寸数量错误");
        if (dims.some(s => !decimal.test(s) || !(Number(s)*unit >= 0.000001 && Number(s)*unit <= 10000))) fail("孔径尺寸超出 0.000001–10000 mm");
        const w = Number(dims[0])*unit, h = Number(dims[1] || dims[0])*unit;
        const r = shape === "R" ? 0 : Math.min(w,h)/2;
        const area = w*h - (4-Math.PI)*r*r;
        const perimeter = 2*(w+h) - (8-2*Math.PI)*r;
        apertures.set(id, {id, shape, w, h, r, area, perimeter});
      } else if (/^(TF|TA|TO|TD)(?:[.,]|$)/.test(cmd)) attribute(cmd);
      else if (cmd !== "LPD" && cmd !== "LMN" && !/^LR[+]?0(?:\.0*)?$/.test(cmd) && !/^LS[+]?1(?:\.0*)?$/.test(cmd)) fail("不支持该扩展指令、孔径或变换");
    }
    function ordinary(cmd) {
      let m;
      if (/^G0?4(?:\s|$)/.test(cmd)) {
        const attr = /^G0?4\s*#@!\s*(.*)$/.exec(cmd);
        if (attr) attribute(attr[1]);
      } else if (cmd === "M02") ended = true;
      else if (/^G0?1$/.test(cmd)) return;
      else if ((m = /^(?:G54)?D([1-9]\d+)$/.exec(cmd))) {
        selected = apertures.get(+m[1]);
        if (!selected) fail("选择了未定义的孔径");
      } else if ((m = /^(?:X([+-]?\d+))?(?:Y([+-]?\d+))?D0?([23])$/.exec(cmd))) {
        if (!fmt || !unit) fail("操作前须声明 FS 和 MO");
        x = axis(m[1],x,fmt.x);
        y = axis(m[2],y,fmt.y);
        if (m[3] === "2") return;
        if (!selected) fail("闪绘前须选择孔径");
        if (flashes.length >= MAX_FLASHES) fail("超出单层 3000 开口上限");
        flashes.push({...selected, n:flashes.length+1, x,y,line:currentLine,component});
      } else fail("不支持该操作（仅 D02 移动、D03 闪绘）");
    }
    if (source.length > 4*1024*1024) fail("超出 4 MiB 文本上限");
    while (offset < source.length) {
      if (/\s/.test(source[offset])) { advance(offset+1); continue; }
      currentLine = line;
      const ext = source[offset] === "%";
      const end = source.indexOf(ext ? "%" : "*", offset + 1);
      if (end < 0) { currentCommand = source.slice(offset,offset+65); fail("指令未闭合"); }
      let cmd = source.slice(offset + (ext ? 1 : 0),end).trim();
      currentCommand = cmd;
      if (ended) fail("M02 后仍有数据");
      if (ext) {
        if (!cmd.endsWith("*")) fail("扩展指令缺少 *");
        cmd = cmd.slice(0,-1).trim();
        if (cmd.includes("*")) fail("不支持宏或组合扩展指令");
        extended(cmd);
      } else ordinary(cmd);
      advance(end+1);
    }
    currentCommand = ""; currentLine = line;
    if (!ended) fail("缺少 M02 文件结束符");
    if (!flashes.length) fail("图层没有可检查的 D03 开口");
    return {unit:unit === 1 ? "mm" : "in", layer:layer || "未声明（由用户选层）", flashes};
  }

  // Every supported contour is an axis-aligned rectangle dilated by a disk.
  function clearance(a,b) {
    const r = a.r+b.r;
    const dx = Math.max(0,Math.abs(a.x-b.x)-(a.w+b.w)/2+r);
    const dy = Math.max(0,Math.abs(a.y-b.y)-(a.h+b.h)/2+r);
    return Math.max(0,Math.hypot(dx,dy)-r);
  }
  function below(value,limit) {
    return value < limit - 1e-10*Math.max(1,Math.abs(limit));
  }
  // Theoretical equalities are inclusive. Only merge numerical ties at machine precision.
  function sameLimit(a, b) {
    return a === b || (Number.isFinite(a) && Number.isFinite(b) &&
      Math.abs(a - b) <= 16 * Number.EPSILON * Math.max(Math.abs(a), Math.abs(b)));
  }
  function inverseRelease(flashes, neighbors, {area, aspect, thicknesses}) {
    const contactIds = [];
    const byFlash = flashes.map(f => {
      const result = {n:f.n, line:f.line, areaMaxMm:null, aspectMaxMm:null, maxMm:null, criteria:[]};
      if (neighbors[f.n-1].some(pair => pair.kind === "contact")) {
        contactIds.push(f.n);
        return result;
      }
      const areaMax = area === 0 ? Infinity : f.area / f.perimeter / area;
      const aspectMax = aspect === 0 ? Infinity : Math.min(f.w, f.h) / aspect;
      const maxMm = Math.min(areaMax, aspectMax);
      if (Number.isFinite(areaMax)) result.areaMaxMm = areaMax;
      if (Number.isFinite(aspectMax)) result.aspectMaxMm = aspectMax;
      if (Number.isFinite(maxMm)) {
        result.maxMm = maxMm;
        if (sameLimit(maxMm, areaMax)) result.criteria.push("area");
        if (sameLimit(maxMm, aspectMax)) result.criteria.push("aspect");
      }
      return result;
    });
    if (contactIds.length) {
      return {state:"indeterminate", maxMm:null, limiting:[], contactIds, thickestCandidateMm:null, byFlash};
    }
    const bound = Math.min(...byFlash.map(f => f.maxMm ?? Infinity));
    const limiting = byFlash.filter(f => f.maxMm !== null && sameLimit(f.maxMm, bound));
    const candidates = thicknesses.filter(t => t <= bound || sameLimit(t, bound));
    return {
      state:Number.isFinite(bound) ? "bounded" : area || aspect ? "beyond_numeric_range" : "unbounded",
      maxMm:Number.isFinite(bound) ? bound : null, limiting, contactIds,
      thickestCandidateMm:candidates.length ? Math.max(...candidates) : null, byFlash
    };
  }
  function inspect(layer, options = DEFAULTS) {
    const {thicknesses,area,aspect,web} = options;
    if (!Array.isArray(thicknesses) || !thicknesses.length || thicknesses.length > 12 || new Set(thicknesses).size !== thicknesses.length || thicknesses.some(t=>!Number.isFinite(t) || t<0.001 || t>10)) throw new Error("请给出 1–12 个不重复的正厚度（0.001–10 mm）");
    if (![area,aspect,web].every(v=>Number.isFinite(v) && v>=0 && v<=10000)) throw new Error("门槛须在 0–10000 之间");
    const sorted = [...layer.flashes].sort((a,b)=>(a.x-a.w/2)-(b.x-b.w/2));
    const neighbors = layer.flashes.map(()=>[]);
    const pairs = [];
    for (let i=0; i<sorted.length; i++) {
      const a=sorted[i];
      for (let j=i+1; j<sorted.length; j++) {
        const b=sorted[j];
        if (b.x-b.w/2 > a.x+a.w/2+web+1e-10) break;
        const gap=clearance(a,b);
        if (gap<=1e-10 || below(gap,web)) {
          if (pairs.length >= 10000) throw new Error("疑似薄桥对超过 10000，无法完整输出；请分区导出");
          const pair={a:a.n,b:b.n,gap,kind:gap<=1e-10 ? "contact" : "thin"};
          pairs.push(pair);
          neighbors[a.n-1].push({n:b.n,gap,kind:pair.kind});
          neighbors[b.n-1].push({n:a.n,gap,kind:pair.kind});
        }
      }
    }
    const releaseLimit = inverseRelease(layer.flashes, neighbors, options);
    const scenarios=thicknesses.map(t=>{
      const rows=layer.flashes.map(f=>{
        const neighbor=neighbors[f.n-1];
        const composite=neighbor.some(p=>p.kind==="contact");
        const ar=composite ? null : f.area/(f.perimeter*t), wr=composite ? null : Math.min(f.w,f.h)/t;
        const reasons=[];
        if (composite) reasons.push("接触/重叠");
        if (ar!==null && below(ar,area)) reasons.push("面积比");
        if (wr!==null && below(wr,aspect)) reasons.push("宽厚比");
        if (neighbor.some(p=>p.kind==="thin")) reasons.push("薄桥");
        return {n:f.n,ar,wr,reasons};
      });
      const releaseFailures = rows.filter(r=>r.reasons.includes("面积比") || r.reasons.includes("宽厚比")).length;
      return {t, count:rows.filter(r=>r.reasons.length).length, releaseFailures, rows};
    });
    return {unit:layer.unit,layer:layer.layer,thresholds:{area,aspect,web},flashes:layer.flashes,pairs,scenarios,releaseLimit};
  }
  return {parseGerber,clearance,inspect,DEFAULTS};
})();
if (typeof module !== "undefined") module.exports = PasteWindow;

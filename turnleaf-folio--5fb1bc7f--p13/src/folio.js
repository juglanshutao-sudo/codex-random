(function (root, factory) {
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Folio = api;
})(globalThis, function () {
  "use strict";
  const wings = ["L", "R"];
  function check(ok, message) { if (!ok) throw new Error(message); }
  const bounded = (v, low, high) => Number.isInteger(v) && v >= low && v <= high;
  function validText(value, max) {
    return typeof value === "string" && value.trim() === value && value.length > 0 &&
      [...value].length <= max && !/[\u0000-\u001f\u007f-\u009f\u2028\u2029\u202a-\u202e\u2066-\u2069]/u.test(value) && !/\s{2,}/.test(value);
  }
  function validate(p) {
    check(p && p.format === "turnleaf/1", "配方版本应为 turnleaf/1");
    check(validText(p.title, 24) && validText(p.author, 30), "作品名限 1–24 字，作者限 1–30 字");
    check(bounded(p.rows,1,5) && bounded(p.cols,2,4), "纸格须为 1–5 行、2–4 列");
    check(p.windows && typeof p.windows === "object", "缺少左右翼开窗清单");
    for (const wing of wings) {
      const holes = p.windows[wing];
      check(Array.isArray(holes), wing + " 翼开窗清单须为数组");
      const seen = new Set();
      for (const pos of holes) {
        check(Array.isArray(pos) && pos.length === 2 && bounded(pos[0],1,p.rows) && bounded(pos[1],1,p.cols), wing + " 翼开窗坐标越界");
        const key = pos.join(",");
        check(!seen.has(key), wing + " 翼开窗重复：" + key);
        seen.add(key);
      }
    }
    check(Array.isArray(p.states) && bounded(p.states.length,1,20), "需要 1–20 个读态");
    const names = new Set();
    for (const s of p.states) {
      check(s && validText(s.name,20) && !names.has(s.name), "读态名须唯一且在 1–20 字之间");
      names.add(s.name);
      check(Array.isArray(s.folds) && s.folds.every(w=>wings.includes(w)) && new Set(s.folds).size === s.folds.length, s.name+"：折序只允许 L、R 每翼各一次");
      check(Array.isArray(s.lines) && s.lines.length === p.rows && s.lines.every(row=>Array.isArray(row) && row.length === p.cols && row.every(w=>validText(w,4) && !/\s/.test(w))), s.name+"：每行须填满字格，每格 1–4 个非空白字符");
    }
    return p;
  }
  function project(p, state, row, col) {
    const sourceCol = p.cols + 1 - col;
    const layers = [];
    for (const wing of [...state.folds].reverse()) {
      const cut = p.windows[wing].some(([r,c])=>r===row && c===sourceCol);
      layers.push({wing, row, col:sourceCol, cut});
      if (!cut) return {id:wing+"-B-"+row+"."+sourceCol, wing, layers};
    }
    layers.push({wing:"C",row,col,cut:false});
    return {id:"C-F-"+row+"."+col,wing:"C",layers};
  }
  function solve(p) {
    validate(p);
    const demands = new Map(), projections = [];
    for (const [i,s] of p.states.entries()) {
      const grid = s.lines.map((line,r)=>line.map((word,c)=>{
        const pane = project(p,s,r+1,c+1);
        const req = {i, state:s.name, row:r+1, col:c+1, word};
        if (!demands.has(pane.id)) demands.set(pane.id,[]);
        demands.get(pane.id).push(req);
        return pane;
      }));
      projections.push(grid);
    }
    const ink = {}, conflicts = [];
    for (const [id,requests] of demands) {
      const witness = requests.find(x=>x.word !== requests[0].word);
      if (witness) conflicts.push({id, a:requests[0], b:witness, requests});
      else ink[id] = requests[0].word;
    }
    return {ink, projections, conflicts, demands};
  }
  return {validate,project,solve};
});

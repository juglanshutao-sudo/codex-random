/* Register-transfer model. All operands carry source coordinates. */
"use strict";
const SkewScope = (() => {
  function matrix(data, name) {
    if (!Array.isArray(data) || data.length < 1 || data.length > 6 ||
        !Array.isArray(data[0]) || data[0].length < 1 || data[0].length > 6) {
      throw Error(name + " 的行数、列数须在 1—6 之间");
    }
    return data.map(row => {
      if (!Array.isArray(row) || row.length !== data[0].length ||
          !row.every(x => Number.isInteger(x) && Math.abs(x) <= 999)) {
        throw Error(name + " 须为矩形；元素须为 −999 至 999 的整数");
      }
      return row.slice();
    });
  }
  function offsets(values, count, name) {
    if (values === undefined) return Array(count).fill(0);
    if (!Array.isArray(values) || values.length !== count ||
        !values.every(x => Number.isInteger(x) && Math.abs(x) <= 4)) {
      throw Error(name + " 须包含 " + count + " 个 −4 至 4 的整数");
    }
    return values.slice();
  }
  function normalize(data) {
    if (!data || typeof data !== "object") throw Error("请输入带 A、B 的 JSON 对象");
    const A = matrix(data.A, "A"), B = matrix(data.B, "B");
    if (A[0].length !== B.length) throw Error("A 的列数须等于 B 的行数");
    return {A, B, rowOffsets: offsets(data.rowOffsets, A.length, "rowOffsets"),
      colOffsets: offsets(data.colOffsets, B[0].length, "colOffsets")};
  }
  function simulate(data) {
    const config = normalize(data);
    const {A,B,rowOffsets,colOffsets} = config;
    const m = A.length, n = B[0].length, inner = B.length;
    const grid = fn => Array.from({length:m}, (_,i) => Array.from({length:n}, (_,j) => fn(i,j)));
    const rowStart = rowOffsets.map((d,i) => i+d), colStart = colOffsets.map((d,j) => j+d);
    const start = Math.min(0, ...rowStart, ...colStart);
    const end = Math.max(m+n+inner-3, Math.max(...rowStart)+inner+n-2,
      Math.max(...colStart)+inner+m-2);
    const expected = grid((i,j) => A[i].reduce((s,v,k) => s+v*B[k][j],0));
    const seen = grid(() => new Set()), sums = grid(() => 0);
    const bad = grid(() => false);
    const frames = [];
    let previous = grid(() => ({a:null,b:null})), firstDeviation = null, firstCross = null;
    for (let t=start; t<=end; t++) {
      const cells = grid((i,j) => {
        const ka = t-rowStart[i], kb = t-colStart[j];
        const a = j ? previous[i][j-1].a :
          (ka>=0 && ka<inner ? {i,k:ka,value:A[i][ka]} : null);
        const b = i ? previous[i-1][j].b :
          (kb>=0 && kb<inner ? {k:kb,j,value:B[kb][j]} : null);
        const ideal = t-i-j;
        const expectedK = ideal>=0 && ideal<inner ? ideal : null;
        const before = sums[i][j];
        let kind, product = null;
        if (a && b) {
          product = a.value*b.value;
          sums[i][j] += product;
          if (a.k === b.k) {
            seen[i][j].add(a.k);
            kind = a.k === expectedK ? "matched" : "shifted";
          } else {
            kind = "cross";
          }
        } else if (a || b) {
          kind = "single";
        } else {
          kind = expectedK === null ? "idle" : "gap";
        }
        if (kind !== "matched" && kind !== "idle") {
          const loc = {t,i,j,kind};
          if (!firstDeviation) firstDeviation = loc;
          if (kind === "cross" && !firstCross) firstCross = loc;
          if (kind === "cross" || kind === "single") bad[i][j] = true;
        }
        return {a,b,expectedK,kind,product,before,acc:sums[i][j]};
      });
      frames.push({t,cells});
      previous = cells;
    }
    const missing = grid((i,j) => Array.from({length:inner},(_,k)=>k).filter(k=>!seen[i][j].has(k)));
    const masked = grid((i,j) => (bad[i][j] || missing[i][j].length>0) && sums[i][j]===expected[i][j]);
    return {config,start,end,frames,expected,actual:sums,missing,masked,firstDeviation,firstCross};
  }
  return {normalize,simulate};
})();
if (typeof module !== "undefined" && module.exports) module.exports = SkewScope;

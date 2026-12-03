"use strict";

/* The paper score stores every operation, including visits and repeated pins. */
const PaperScore = (() => {
  function encode(events) {
    const tokens = events.map(([op, a, b, book, step]) => {
      switch (op) {
        case "station": return "S" + (a + 1);
        case "book": return "B" + (a + 1);
        case "whole": return "W" + a;
        case "line": return "L" + (a + 1) + "," + b;
        case "pin": return "P" + (a + 1) + "," + (b + 1);
        case "take": return "T" + (a+1) + "," + (b+1) + "," + (book+1) + "," + step;
        default: throw Error("未知的谱面符号");
      }
    });
    return [events.some(e => e[0] === "take") ? "NS2" : "NS1", ...tokens].join(".");
  }

  function decode(text) {
    if (typeof text !== "string" || text.length > 100000) throw Error("纸谱过长");
    const [version, ...tokens] = text.replace(/\s/g, "").toUpperCase().split(".");
    if (!["NS1","NS2"].includes(version) || tokens.length > 4096) throw Error("纸谱版本或长度有误");
    const events = tokens.map(token => {
      let m = /^([SB])([1-3])$/.exec(token);
      if (m) return [m[1] === "S" ? "station" : "book", Number(m[2]) - 1];
      m = /^W(-?\d{1,2})$/.exec(token);
      if (m) return ["whole", Number(m[1])];
      m = /^L([1-9]),(-?\d{1,2})$/.exec(token);
      if (m) return ["line", Number(m[1]) - 1, Number(m[2])];
      m = /^P([1-9]),([1-9])$/.exec(token);
      if (m) return ["pin", Number(m[1]) - 1, Number(m[2]) - 1];
      m = /^T([1-9]),([1-9]),([1-3]),(-?\d{1,3})$/.exec(token);
      if (m && version === "NS2" && Math.abs(Number(m[4])) <= 198) return ["take",Number(m[1])-1,Number(m[2])-1,Number(m[3])-1,Number(m[4])];
      throw Error("纸谱里有无法辨认的符号：" + token.slice(0, 15));
    });
    if (version === "NS2" && !events.some(e => e[0] === "take")) throw Error("纸谱版本与词位不符");
    return {format: version === "NS2" ? "night-dictionary/2" : "night-dictionary/1", events};
  }
  return {encode, decode};
})();
if (typeof module !== "undefined") module.exports = PaperScore;

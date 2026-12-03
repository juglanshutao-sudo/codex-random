/* A six-leaf address is written with digits 1…4. Ordinals are one-based. */
const Slipway = (() => {
  const valid = code => typeof code === "string" && /^[1-4]{6}$/u.test(code);
  function requireCode(code) {
    if (!valid(code)) throw new RangeError("页码须为六位，每位为 1 至 4。");
  }
  function index(code) {
    requireCode(code);
    return [...code].reduce((rank, d) => rank * 4 + Number(d) - 1, 0) + 1;
  }
  function address(ordinal) {
    if (!Number.isInteger(ordinal) || ordinal < 1 || ordinal > 4096) throw new RangeError("序号超出范围");
    return (ordinal - 1).toString(4).padStart(6, "0").replace(/./gu, d => String(Number(d) + 1));
  }
  function turn(code, row, step) {
    requireCode(code);
    if (!Number.isInteger(row) || row < 0 || row > 5 || ![-1,1].includes(step)) throw new RangeError("翻条位置无效");
    const digits = [...code];
    digits[row] = String((Number(digits[row]) - 1 + step + 4) % 4 + 1);
    return digits.join("");
  }
  function poem(corpus, code) {
    requireCode(code);
    return [...code].map((d, i) => corpus.leaves[Number(d) - 1].lines[i]);
  }
  return {valid, index, address, turn, poem};
})();
if (typeof module !== "undefined") module.exports = Slipway;

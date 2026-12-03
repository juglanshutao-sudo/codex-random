'use strict';
const Cycle = (() => {
  const LIMIT = 240;
  const integer = (v, a, b) => Number.isSafeInteger(v) && v >= a && v <= b;
  const mod = (v, n) => ((v % n) + n) % n;
  function gcd(a, b) { while (b) [a, b] = [b, a % b]; return a; }
  function bandPeriod(b) {
    const n = b.end - b.start + 1;
    return b.step % n === 0 ? 1 : b.hold * n / gcd(n, b.step);
  }
  function period(p) {
    return p.bands.reduce((a, b) => a / gcd(a, bandPeriod(b)) * bandPeriod(b), 1);
  }
  function indices(p, frame) {
    const map = p.palette.map((_, i) => i);
    for (const b of p.bands) {
      const n = b.end - b.start + 1;
      const shift = b.phase + b.dir * b.step * Math.floor(frame / b.hold);
      for (let i = 0; i < n; i++) map[b.start+i] = b.start + mod(i + shift, n);
    }
    return map;
  }
  function validate(p) {
    if (!p || p.format !== 'cycle-plates/1' || typeof p.title !== 'string' ||
        !p.title.trim() || p.title.length > 80 || !integer(p.width,1,160) ||
        !integer(p.height,1,96) || !integer(p.frameMs,25,1000)) throw Error('工程格式、名称、尺寸或帧时长无效');
    if (!Array.isArray(p.palette) || !integer(p.palette.length,2,32) ||
        !p.palette.every(c=>typeof c==='string' && /^#[\da-f]{6}$/i.test(c))) throw Error('调色板需有 2 至 32 个 RGB 索引');
    if (!Array.isArray(p.pixels) || p.pixels.length!==p.width*p.height ||
        !p.pixels.every(i=>integer(i,0,p.palette.length-1))) throw Error('像素数据大小或索引无效');
    const used = new Set();
    if (!Array.isArray(p.bands)) throw Error('色带列表无效');
    for (const b of p.bands) {
      if (!b || typeof b.name!=='string' || !b.name.trim() || b.name.length>32 ||
          !integer(b.start,0,p.palette.length-2) || !integer(b.end,b.start+1,p.palette.length-1) ||
          !integer(b.step,0,32) || !integer(b.hold,1,24) ||
          ![-1,1].includes(b.dir) || !integer(b.phase,0,31)) throw Error('色带范围或时间参数无效');
      for (let i=b.start;i<=b.end;i++) {
        if (used.has(i)) throw Error('两条色带不能占用同一索引');
        used.add(i);
      }
    }
    return p;
  }
  function rgba(p, frame) {
    const lut = indices(p,frame).map(i => parseInt(p.palette[i].slice(1),16));
    const out = new Uint8ClampedArray(p.pixels.length*4);
    for (let i=0; i<p.pixels.length; i++) {
      const c=lut[p.pixels[i]], k=i*4;
      out[k]=c>>>16; out[k+1]=(c>>>8)&255; out[k+2]=c&255; out[k+3]=255;
    }
    return out;
  }
  return {LIMIT, bandPeriod, period, indices, rgba, validate};
})();
if (typeof module !== 'undefined') module.exports = Cycle;

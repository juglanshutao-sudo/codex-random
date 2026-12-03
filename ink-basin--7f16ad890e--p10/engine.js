// Logical paper coordinates are the same for the preview and every export.
(function (scope) {
  "use strict";
  const WIDTH = 900, HEIGHT = 600;
  const PAPER = "#f2e5c8";
  const PALETTE = [
    ["靛青", "#203c4b"], ["松石", "#3b837a"], ["雾绿", "#a9c7ad"],
    ["朱砂", "#cf663f"], ["赭金", "#d99b56"], ["米白", PAPER]
  ];
  const validNumber = (v, low, high) => Number.isFinite(v) && v >= low && v <= high;
  const isColor = v => typeof v === "string" && /^#[0-9a-fA-F]{6}$/.test(v);
  function parseRecipe(data) {
    if (!data || data.format !== "ink-basin" || data.version !== 1) throw Error("无法识别工序格式或版本");
    if (typeof data.title !== "string" || !data.title.trim() || data.title.length > 60) throw Error("版样名称应为 1 至 60 字符");
    if (!Array.isArray(data.steps) || data.steps.length > 120) throw Error("每张版样最多容纳 120 道工序");
    const steps = data.steps.map((s, i) => {
      const bad = () => { throw Error("第 " + (i + 1) + " 道工序参数无效"); };
      if (!s || !validNumber(s.x, 0, WIDTH) || !validNumber(s.y, 0, HEIGHT)) bad();
      if (s.type === "drop" && validNumber(s.radius, 6, 230) && isColor(s.color))
        return {type: "drop", x: s.x, y: s.y, radius: s.radius, color: s.color.toLowerCase()};
      if (s.type === "comb" && validNumber(s.endX, 0, WIDTH) && validNumber(s.endY, 0, HEIGHT) &&
          Math.hypot(s.endX - s.x, s.endY - s.y) >= 4 &&
          validNumber(s.pitch, 16, 150) && [1,3,5,7,9].includes(s.teeth))
        return {type: "comb", x:s.x, y:s.y, endX:s.endX, endY:s.endY, teeth:s.teeth, pitch:s.pitch};
      return bad();
    });
    return {format:"ink-basin", version:1, title:data.title.trim(), steps};
  }
  function prepare(step) {
    if (step.type === "drop")
      return {...step, squared:step.radius ** 2, rgb:parseInt(step.color.slice(1),16)};
    const dx = step.endX - step.x, dy = step.endY - step.y;
    const length = Math.hypot(dx,dy);
    return {...step, ux:dx/length, uy:dy/length, pull:Math.min(250,length)*0.86, reach:step.pitch*0.58};
  }
  // A shear parallel to the stroke leaves its perpendicular coordinate fixed.
  // Each tine has compact support. The closest tine controls ink in its lane.
  function rakeShift(s, normal) {
    const half = (s.teeth-1)/2;
    const lane = Math.max(-half, Math.min(half, Math.round(normal / s.pitch)));
    const t = Math.abs(normal-lane*s.pitch) / s.reach;
    if (t >= 1) return 0;
    const w = 1-t;
    return s.pull * w*w*(1+2*t);
  }
  function pigment(ops, x, y) {
    for (let i=ops.length-1; i>=0; i--) {
      const s = ops[i], dx = x-s.x, dy = y-s.y;
      if (s.type === "drop") {
        const d2 = dx*dx + dy*dy;
        if (d2 <= s.squared) return s.rgb;
        const k = Math.sqrt(1-s.squared/d2);
        x = s.x + dx*k;
        y = s.y + dy*k;
      } else {
        const shift = rakeShift(s, -dx*s.uy + dy*s.ux);
        x -= s.ux*shift;
        y -= s.uy*shift;
      }
    }
    return 0xf2e5c8;
  }
  // Paper tooth sits on the sheet. A fixed coordinate hash avoids temporal noise.
  function grainAt(x, y) {
    let bits = Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263);
    bits = Math.imul(bits ^ (bits >>> 13), 1274126177);
    return ((bits >>> 24) - 128) * 0.048;
  }
  function renderRows(ops, width, height, pixels, from, to) {
    const sx = WIDTH/width, sy = HEIGHT/height;
    for (let row=from; row<to; row++) {
      const y=(row+0.5)*sy;
      for (let col=0; col<width; col++) {
        const x=(col+0.5)*sx, rgb=pigment(ops,x,y), grain=grainAt(x*2,y*2);
        const i=4*(row*width+col);
        pixels[i]=(rgb>>>16)+grain;
        pixels[i+1]=((rgb>>>8)&255)+grain;
        pixels[i+2]=(rgb&255)+grain;
        pixels[i+3]=255;
      }
    }
  }
  const api={WIDTH,HEIGHT,PAPER,PALETTE,parseRecipe,prepare,rakeShift,pigment,renderRows};
  if (typeof module !== "undefined" && module.exports) module.exports=api;
  else scope.Ink=api;
})(globalThis);

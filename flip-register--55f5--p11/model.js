"use strict";
const Flip = (() => {
  const W = 40, H = 32, LIMIT = 32;
  const inks = ["#FFFFFF","#26243C","#633D59","#C75B46","#EF914F","#FFD281","#F8EBD0","#8094C3","#BFD6DE"];
  const names = ["Transparent","Midnight","Mulberry","Sienna","Tangerine","Honey","Parchment","Periwinkle","Mist"];
  const blank = (ms = 120) => ({ms, pixels: Array(W * H).fill(0)});
  const make = (name, frames) => ({format:"flip-register/1", name, width:W, height:H, palette:[...inks], frames});

  function validate(p) {
    if (p?.format !== "flip-register/1" || p.width !== W || p.height !== H ||
        typeof p.name !== "string" || !p.name.trim() || p.name.length > 70 ||
        !Array.isArray(p.palette) || p.palette.length !== inks.length ||
        !p.palette.every(c => typeof c === "string" && /^#[0-9a-f]{6}$/i.test(c)) ||
        !Array.isArray(p.frames) || p.frames.length < 1 || p.frames.length > LIMIT) {
      throw new Error("Choose a 40 × 32 Flip Register project with 1–32 frames.");
    }
    for (const f of p.frames) {
      if (!Number.isInteger(f?.ms) || f.ms < 20 || f.ms > 5000 ||
          !Array.isArray(f.pixels) || f.pixels.length !== W * H ||
          !f.pixels.every(v => Number.isInteger(v) && v >= 0 && v < inks.length)) {
        throw new Error("This project contains an invalid frame or exposure.");
      }
    }
    return {...make(p.name.trim(), p.frames.map(f => ({ms:f.ms, pixels:[...f.pixels]}))), palette:[...p.palette]};
  }
  // Return the exact cell at the pointer, including on a non-integer CSS scale.
  function cell(x,y,r) {
    if (x < r.left || y < r.top || x >= r.left+r.width || y >= r.top+r.height) return null;
    return [Math.floor((x-r.left)*W/r.width), Math.floor((y-r.top)*H/r.height)];
  }
  function line(a,b,paint) {
    let [x,y] = a;
    const dx=Math.abs(b[0]-x), dy=-Math.abs(b[1]-y);
    const sx=x<b[0]?1:-1, sy=y<b[1]?1:-1;
    let err=dx+dy;
    while (true) {
      paint(x,y);
      if (x===b[0] && y===b[1]) break;
      const e=2*err;
      if (e>=dy) {err+=dy; x+=sx}
      if (e<=dx) {err+=dx; y+=sy}
    }
  }
  function timing(p) {
    let total=0;
    const frames=p.frames.map((f,i) => {
      const spec={index:i,x:i*W,y:0,w:W,h:H,start_ms:total,duration_ms:f.ms};
      total+=f.ms;
      return spec;
    });
    return {format:"flip-register-atlas/1",image:"atlas.png",name:p.name,loop:true,width:W*frames.length,height:H,duration_ms:total,frames};
  }
  function frameAt(t,map) {
    t=((t%map.duration_ms)+map.duration_ms)%map.duration_ms;
    return map.frames.findIndex(f => t < f.start_ms+f.duration_ms);
  }
  return {W,H,LIMIT,inks,names,blank,make,cell,line,timing,frameAt,validate};
})();
if (typeof module !== "undefined") module.exports = Flip;

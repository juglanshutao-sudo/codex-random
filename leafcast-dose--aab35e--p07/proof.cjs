"use strict";
const {deflateSync} = require("node:zlib");
const {planes,describeIssue} = require("./layout.cjs");

const colors=["ffffff","a8c8c2","ebd6a2","bbd0e3","d1bedc","bdd3a8","22332f","e57231","a72159"];
const table=Uint32Array.from({length:256},(_,i)=>{
  let n=i;
  for (let j=0;j<8;j++) n=(n>>>1)^((n&1)?0xedb88320:0);
  return n>>>0;
});
function chunk(name,data) {
  const type=Buffer.from(name), out=Buffer.alloc(data.length+12);
  out.writeUInt32BE(data.length); type.copy(out,4); data.copy(out,8);
  let crc=0xffffffff;
  for (const byte of out.subarray(4,-4)) crc=(crc>>>8)^table[(crc^byte)&255];
  out.writeUInt32BE((crc^0xffffffff)>>>0,out.length-4);
  return out;
}
function pixels(bits,visit) {
  if (!bits) return;
  for (let byte=0;byte<bits.length;byte++) {
    let v=bits[byte];
    while (v) {
      const lowest=v&-v;
      visit(byte*8+31-Math.clz32(lowest)); v^=lowest;
    }
  }
}
function vatPNG(leaves,w,h) {
  const picture=Buffer.alloc(w*h);
  for (const [i,leaf] of leaves.entries())
    pixels(leaf.shape,k=>{ picture[k]=picture[k] ? 7 : 1+i%5; });
  const seenLoss=Buffer.alloc(Math.ceil(w*h/8));
  for (const leaf of leaves) pixels(leaf.loss,k=>{
    const bit=1<<(k&7), slot=k>>>3;
    if (seenLoss[slot]&bit) picture[k]=8;
    else if (picture[k]!==7) picture[k]=6;
    seenLoss[slot]|=bit;
  });
  const scan=Buffer.alloc((w+1)*h);
  for (let y=0;y<h;y++) picture.copy(scan,y*(w+1)+1,y*w,(y+1)*w);
  const head=Buffer.alloc(13);
  head.writeUInt32BE(w); head.writeUInt32BE(h,4); head[8]=8; head[9]=3;
  return Buffer.concat([Buffer.from("89504e470d0a1a0a","hex"),chunk("IHDR",head),
    chunk("PLTE",Buffer.from(colors.join(""),"hex")),chunk("IDAT",deflateSync(scan)),chunk("IEND",Buffer.alloc(0))]);
}
function esc(text) {
  return String(text).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
}
function proof(r) {
  const f=r.frame,w=f.width_cm*10,h=f.height_cm*10;
  const caption=n=>Number(n.toPrecision(8));
  const pageW=Math.max(160,w+20), margin=10, top=16;
  const notes=["槽窗 "+caption(w)+" × "+caption(h)+" mm   ·   左上原点 (0,0)；X 向右、Y 向下。",
    "彩色为各叶预定轮廓；深色为缺损，橙色为轮廓相交，紫红为缺损重复。",
    "按实际尺寸 / 100% 输出，关闭适合纸张；用实尺沿横纵两向核对标尺。"];
  for (const [i,p] of r.registration.placements.entries()) {
    const leaf=r.leaves[i];
    notes.push((i+1)+". "+p.id+"   dx "+p.dx_px+" px，dy "+p.dy_px+" px   ·   缺损 "+caption(leaf.loss_cm2)+" cm²   ·   "+caption(leaf.stock_ml)+" mL");
  }
  if (r.capacity.over) notes.push("超框 "+caption(r.capacity.used_cm2)+" / "+caption(r.capacity.frame_cm2)+" cm²；暂缓签发。");
  for (const issue of r.registration.issues) notes.push(describeIssue(issue));
  notes.push("网格实测面积 __________ cm²    整槽实称投干 __________ g",
    "实测人 __________________   实测日期 __________________",
    "预计投干 "+caption(r.total.charged_g)+" g    原浆 "+caption(r.total.stock_ml)+" mL    签发 "+(r.issued_by || "草稿"));
  const wrapped=[];
  for (const line of notes) {
    let row="", extent=0;
    for (const ch of line) {
      const advance=ch.charCodeAt(0)<128 ? 2.05 : 3.3;
      if (extent+advance>pageW-2*margin-6 && row) {
        wrapped.push(row); row=""; extent=0;
      }
      row+=ch; extent+=advance;
    }
    if (row) wrapped.push(row);
  }
  const legendY=top+h+23, pageH=legendY+wrapped.length*5+6;
  const lines=['<?xml version="1.0" encoding="UTF-8"?>',
    '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="'+pageW+'mm" height="'+pageH+'mm" viewBox="0 0 '+pageW+' '+pageH+'">',
    '<title>'+esc(r.vat)+' · 槽窗实尺样张</title>',
    '<defs><pattern id="measure-grid" patternUnits="userSpaceOnUse" width="10" height="10" x="'+margin+'" y="'+top+'"><path d="M0,10 V0 H10" fill="none" stroke="#555" stroke-width=".25" stroke-dasharray=".4,1"/></pattern></defs>',
    '<rect width="100%" height="100%" fill="white"/>',
    '<g font-family="sans-serif" fill="#20332d" font-size="3.2">',
    '<text x="'+margin+'" y="8" font-size="4">'+esc(r.vat)+' · '+(r.status==="issued"?"签发":"草稿")+' · 槽窗 1:1</text>',
    '<image x="'+margin+'" y="'+top+'" width="'+w+'" height="'+h+'" preserveAspectRatio="none" image-rendering="pixelated" xlink:href="data:image/png;base64,'+vatPNG(r.registration[planes],f.w,f.h).toString("base64")+'"/>',
    '<rect id="vat-frame" x="'+margin+'" y="'+top+'" width="'+w+'" height="'+h+'" fill="url(#measure-grid)" stroke="#20332d" stroke-width=".2"/>',
    '<g transform="translate('+margin+' '+(top+h+15)+')" fill="none" stroke="#20332d" stroke-width=".25">',
    '<path d="M0,-10 V0 H10 M-1,-10 H1 M10,-1 V1"/></g>',
    '<text x="'+(margin+14)+'" y="'+(top+h+14)+'">X / Y 各 10 mm</text>'];
  wrapped.forEach((line,i)=>{
    const match=/^(\d+)\. /.exec(line), y=legendY+i*5;
    if (match) lines.push('<rect x="'+margin+'" y="'+(y-2.5)+'" width="3" height="3" fill="#'+colors[1+(Number(match[1])-1)%5]+'" stroke="#495650" stroke-width=".15"/>');
    lines.push('<text x="'+(margin+(match?5:0))+'" y="'+y+'">'+esc(line)+'</text>');
  });
  return lines.concat('</g></svg>','').join('\n');
}
module.exports={proof};

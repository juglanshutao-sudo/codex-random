"use strict";
const ClothArt=(()=>{
  function esc(s){return String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&apos;"}[c]));}
  function textile(id,colors) {
    return colors.map((color,i)=>`<pattern id="${id}${i}" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="8" fill="${color}"/><path d="M2 0V8M6 0V8" stroke="#111" stroke-opacity=".23" stroke-width="1.45"/><path d="M0 2H8M0 6H8" stroke="#000" stroke-opacity=".18" stroke-width="1.5"/><path d="M.3 1.3h3.1m.9 4h3.1M5.3.3v3.1m-4 .9v3.1" stroke="#fff" stroke-opacity=".35" stroke-width="1" stroke-linecap="round"/></pattern>`).join("");
  }
  function face(doc,side,id,{marks=true}={}) {
    const back=side==="back", rows=back?Weave.backOf(doc.front):doc.front;
    const dark=rows.flatMap((row,y)=>Array.from(row,(c,x)=>c==="1"?`M${x*16},${y*16}h16v16h-16z`:"")).join("");
    const cells=`<rect width="192" height="192" fill="url(#${id}0)"/><path d="${dark}" fill="url(#${id}1)"/>`;
    const pins=back && marks?doc.wishes.map((r,y)=>Array.from(r,(v,x)=>v==="."?"":rows[y][x]===v?
      `<circle cx="${x*16+8}" cy="${y*16+8}" r="2.6" stroke="#202327" stroke-width="1" fill="#fff"/>`:
      `<g transform="translate(${x*16},${y*16})"><rect x="1" y="1" width="14" height="14" fill="white" fill-opacity=".82"/><path d="m4 4 8 8m0-8-8 8" stroke="#9f3019" stroke-width="2"/></g>`).join("")).join(""):"";
    return `<defs>${textile(id,doc.colors)}</defs>${cells}${pins}`;
  }
  function titleLines(title) {
    const maxWidth=532, ctx=document.createElement("canvas").getContext("2d");
    const font='"Noto Serif CJK SC",serif';
    ctx.font="25px "+font;
    const measure=s=>ctx.measureText(s).width;
    const short=measure(title)<=maxWidth;
    const size=short?25:18;
    ctx.font=size+"px "+font;
    let lines=[title];
    if(!short){
      const letters=typeof Intl.Segmenter==="function"?
        Array.from(new Intl.Segmenter(undefined,{granularity:"grapheme"}).segment(title),g=>g.segment):Array.from(title);
      let cost=Infinity;
      for(let i=1;i<letters.length;i++){
        const pair=[letters.slice(0,i).join(""),letters.slice(i).join("")];
        const score=Math.max(...pair.map(measure));
        if(score<cost){cost=score;lines=pair;}
      }
    }
    return lines.map((line,i)=>{
      const width=Math.max(.1,Math.min(maxWidth,measure(line))).toFixed(2);
      return `<text x="32" y="${short?36:24+26*i}" font-family="Noto Serif CJK SC,serif" font-size="${size}" xml:space="preserve" textLength="${width}" lengthAdjust="spacingAndGlyphs">${esc(line)}</text>`;
    }).join("");
  }
  function sheet(doc) {
    return `<svg xmlns="http://www.w3.org/2000/svg" width="200mm" height="133mm" viewBox="0 0 600 399"><title>${esc(doc.title)} · 双面织样</title><rect width="600" height="399" fill="#f7f2e7"/><g fill="#20374b" font-family="serif">${titleLines(doc.title)}<text x="32" y="68" font-family="sans-serif" font-size="12">双层平纹织样 / DOUBLEWEAVE STUDY</text><path d="M32 82H568M32 346H568" stroke="#8f9286"/><g transform="translate(49 112) scale(1.05)">${face(doc,"front","f",{marks:false})}</g><g transform="translate(350 112) scale(1.05)">${face(doc,"back","b",{marks:false})}</g><text x="49" y="334" font-size="14">正面 / RECTO</text><text x="350" y="334" font-size="14">反面 / VERSO</text><path d="M300 120V302" stroke="#a34e32" stroke-dasharray="3 4"/><text x="32" y="370" font-size="12">沿竖直边翻面 · 图行 01 在底边 · 48 经 × 48 纬</text><text x="32" y="389" font-family="monospace" font-size="10">A ${doc.colors[0]}   B ${doc.colors[1]}   /   DIGITAL DRAWDOWN</text></g></svg>`;
  }
  return {esc,face,sheet};
})();
if(typeof module!=="undefined") module.exports=ClothArt;

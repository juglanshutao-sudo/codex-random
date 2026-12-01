"use strict";
const ThreadChart = (() => {
  const presets = [
    {name:"阶菱",rows:"00110011001100110",cols:"001100110011001100110",pitch:5},
    {name:"窗格",rows:"0000000000000",cols:"00000000000000000",pitch:4},
    {name:"潮线",rows:"00100110100110110",cols:"011001010011001011010",pitch:5}
  ];

  function validate(input) {
    if (!input || typeof input.name !== "string" || !input.name.trim() || Array.from(input.name).length > 40)
      throw Error("图样名称需为 1 至 40 字。");
    for (const key of ["rows","cols"]) {
      if (typeof input[key] !== "string" || !/^[01]{2,25}$/.test(input[key]))
        throw Error("横行、纵列各需 2 至 25 个 0 或 1。");
    }
    if (!Number.isFinite(input.pitch) || input.pitch < 2 || input.pitch > 7 ||
        Math.abs(10 * input.pitch - Math.round(10 * input.pitch)) > 1e-8)
      throw Error("针距需在 2 至 7 mm 之间，最多一位小数。");
    if (Array.from(input.name).some(c=>{
      const n=c.codePointAt(0);
      return n<32 || (n>=0xD800 && n<=0xDFFF) || n===0xFFFE || n===0xFFFF;
    })) throw Error("图样名称含有无效的控制字符。");
    return {name:input.name.trim(),rows:input.rows,cols:input.cols,pitch:input.pitch};
  }

  function analyze(input) {
    const p = validate(input);
    const w = p.cols.length - 1, h = p.rows.length - 1;
    const stitches = [], passes = [], closed = [], labels = Array(w*h).fill(-1);
    const horizontal = (x,y) => x % 2 === Number(p.rows[y]);
    const vertical = (x,y) => y % 2 === Number(p.cols[x]);
    for (const [axis, bits, count] of [["H",p.rows,w],["V",p.cols,h]]) {
      for (let line=0; line<bits.length; line++) {
        const spans=[];
        for (let start=Number(bits[line]); start<count; start+=2) {
          spans.push(start);
          stitches.push(axis === "H" ? [start,line,start+1,line] : [line,start,line,start+1]);
        }
        passes.push({axis,line,spans,count});
      }
    }
    for (let cell=0; cell<w*h; cell++) {
      if (labels[cell] !== -1) continue;
      const group=[cell];
      let open=false;
      labels[cell]=-2;
      for (let i=0; i<group.length; i++) {
        const x=group[i]%w, y=Math.floor(group[i]/w);
        const neighbors=[
          [x,y-1,horizontal(x,y)], [x,y+1,horizontal(x,y+1)],
          [x-1,y,vertical(x,y)], [x+1,y,vertical(x+1,y)]
        ];
        for (const [nx,ny,wall] of neighbors) {
          if (wall) continue;
          if (nx<0 || nx>=w || ny<0 || ny>=h) {open=true;continue;}
          const n=ny*w+nx;
          if (labels[n]===-1) {labels[n]=-2;group.push(n);}
        }
      }
      const id=open ? 0 : closed.length+1;
      for (const n of group) labels[n]=id;
      if (!open) closed.push({id,area:group.length});
    }
    return {p,w,h,stitches,passes,closed,labels};
  }

  function escaped(s) {
    return s.replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  }

  // Every pair is ordered as the needle actually passes through the cloth.
  function instruction(pass, route="forward") {
    if (route!=="forward" && route!=="alternate") throw Error("未知的施工路线。");
    const reverse=route==="alternate" && pass.line%2===1;
    const pairs=pass.spans.map(v=>reverse ? [v+1,v] : [v,v+1]);
    if(reverse) pairs.reverse();
    const direction=pass.axis==="H" ? (reverse?"从右向左":"从左向右") : (reverse?"从下向上":"从上向下");
    return {pairs,direction,reverse};
  }
  function schedule(model,route="forward") {
    const {p,w,h,passes}=model;
    const heading=route==="alternate"
      ? "各轴按孔号递增施工，偶数道正向、奇数道反向。H 偶数行左向右，V 偶数列上向下。"
      : "H 行左向右；V 列上向下。";
    return [p.name+" · 走针格谱",`针距 ${p.pitch} mm · ${w} × ${h} 格`,
      "从左上角 0,0 起数。"+heading+"每对孔号 a-b 表示从 a 出针、b 入针，间隔在布背行针。道与道之间另行起收或自行安排背面衔接。",
      ...passes.map(pass=>{
        const {pairs}=instruction(pass,route);
        return pass.axis+String(pass.line).padStart(2,"0")+" | "+(pairs.map(([a,b])=>a+"-"+b).join(" ")||"无正面针");
      }),""].join("\n");
  }

  function paper(model) {
    const {p,w,h,stitches}=model, s=p.pitch, x0=(210-w*s)/2, y0=51;
    const title=escaped(p.name), titleSize=Math.min(6,180/(Array.from(p.name).length+8));
    const grid=[], numbers=[];
    for (let y=0;y<=h;y++) {
      for(let x=0;x<=w;x++) grid.push(`<circle cx="${x*s}" cy="${y*s}" r=".34"/>`);
      numbers.push(`<text x="-3" y="${y*s+0.8}" text-anchor="end">${y}</text>`);
    }
    for(let x=0;x<=w;x++) numbers.push(`<text transform="translate(${x*s} -3) rotate(-90)">${x}</text>`);
    const lines=stitches.map(([x,y,xx,yy])=>`<line x1="${x*s}" y1="${y*s}" x2="${xx*s}" y2="${yy*s}"/>`);
    return `<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" font-family="sans-serif"><title>${title} · 实尺寸印版</title><rect width="210" height="297" fill="white"/><text x="14" y="20" font-size="${titleSize}">走针格谱 / ${title}</text><text x="14" y="30" font-size="3.6">${w} × ${h} 格 · 针距 ${s} mm · 图样 ${+(w*s).toFixed(1)} × ${+(h*s).toFixed(1)} mm</text><g transform="translate(${x0} ${y0})"><g font-size="2.3" fill="#383838">${numbers.join("")}</g><g fill="#888">${grid.join("")}</g><g id="stitches" stroke="#151515" stroke-width=".45">${lines.join("")}</g></g><path d="M14 248v3m0-1.5h50m0-1.5v3" fill="none" stroke="black" stroke-width=".35"/><text x="14" y="257" font-size="3.5">校准线 50 mm · 打印 A4，选择实际大小 / 100%</text><text x="14" y="267" font-size="3.3">H：${p.rows}　 V：${p.cols}</text><text x="14" y="276" font-size="3.3">孔号从 0 开始。先横后纵，实线为正面针，空档从背面过线。</text></svg>`;
  }
  return {presets,validate,analyze,escaped,instruction,schedule,paper};
})();
if (typeof module !== "undefined") module.exports=ThreadChart;

/* Full glyph bands, not single-baseline intersections, determine the line capacity. */
(function (scope) {
  const close = new Set(Array.from('，。！？、；：）》」』】〉〕…,.!?;:%”’'));
  const open = new Set(Array.from('（(《「『【〈〔“‘'));
  const splitter = new Intl.Segmenter('zh', {granularity: 'grapheme'});
  const units = text => Array.from(splitter.segment(text), x => x.segment);
  const cross = (a,b,c) => (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);
  function intersects(a,b,c,d) {
    return Math.max(a[0],b[0])>=Math.min(c[0],d[0]) && Math.max(c[0],d[0])>=Math.min(a[0],b[0])
      && Math.max(a[1],b[1])>=Math.min(c[1],d[1]) && Math.max(c[1],d[1])>=Math.min(a[1],b[1])
      && cross(a,b,c)*cross(a,b,d)<=0 && cross(c,d,a)*cross(c,d,b)<=0;
  }
  const edges = poly => poly.map((a,i)=>[a,poly[(i+1)%poly.length]]);
  function inside(point,poly) {
    const [x,y]=point;
    return edges(poly).filter(([[ax,ay],[bx,by]]) => (ay>y)!==(by>y) && ax+(y-ay)*(bx-ax)/(by-ay)>x).length%2===1;
  }
  function validateShapes(polys) {
    if (!Array.isArray(polys)||polys.length<1||polys.length>13) throw Error('需有一个外轮廓，最多十二个孔。');
    for (let k=0;k<polys.length;k++) {
      const p=polys[k];
      if (!Array.isArray(p)||p.length<3||p.length>96||p.some(v=>!Array.isArray(v)||v.length!==2||!v.every(Number.isFinite)||v[0]<0||v[0]>480||v[1]<0||v[1]>360)) throw Error('轮廓需要 3 至 96 个画布内顶点。');
      const lines=edges(p);
      if(Math.abs(lines.reduce((s,[a,b])=>s+a[0]*b[1]-a[1]*b[0],0))<4) throw Error('轮廓面积太小。');
      for(let i=0;i<p.length;i++) {
        const [a,b]=lines[i], c=p[(i+2)%p.length];
        if(a[0]===b[0]&&a[1]===b[1]||cross(a,b,c)===0 && (a[0]-b[0])*(c[0]-b[0])+(a[1]-b[1])*(c[1]-b[1])>0) throw Error('顶点重叠或边折返。');
        for(let j=i+2;j<p.length;j++) if(!(i===0&&j===p.length-1)&&intersects(a,b,...lines[j])) throw Error('轮廓线不能交叉。');
      }
      if(k>0&&!inside(p[0],polys[0])) throw Error('孔洞须位于外轮廓内。');
      for(let j=0;j<k;j++) {
        if(lines.some(e=>edges(polys[j]).some(f=>intersects(...e,...f))) || j>0&&(inside(p[0],polys[j])||inside(polys[j][0],p))) throw Error('孔洞的边界须互相分离且避开外缘。');
      }
    }
  }
  function spans(polys,top,bottom) {
    // Remove the x-projection of every boundary contact across the closed glyph band.
    // Each remaining open slab is entirely inside or entirely outside the polygons.
    const cuts=[0,480], blocks=[];
    for (const p of polys) for (const [a,b] of edges(p)) {
      const low=Math.max(top,Math.min(a[1],b[1])), high=Math.min(bottom,Math.max(a[1],b[1]));
      if(low>high) continue;
      const at=y=>a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1]);
      const xs=(a[1]===b[1]?[a[0],b[0]]:[at(low),at(high)]).sort((x,y)=>x-y);
      cuts.push(...xs); blocks.push(xs);
    }
    const sorted=[...new Set(cuts)].sort((a,b)=>a-b), out=[];
    for(let i=1;i<sorted.length;i++){
      const l=sorted[i-1],r=sorted[i], x=(l+r)/2;
      if(!blocks.some(([a,b])=>a<x&&x<b)&&polys.reduce((par,p)=>par^Number(inside([x,(top+bottom)/2],p)),0)) out.push([l,r]);
    }
    return out;
  }
  const isBreak = s=>s==='\n'||s==='\r\n'||s==='\r';
  function layout(p) {
    const chars=units(p.text), runs=[], consumed=[], size=p.size;
    let i=0, relaxed=0;
    for(let top=3;top+size<=360 && i<chars.length;top+=size+p.leading) {
      let bands=spans(p.polys,top,top+size).map(([l,r])=>[l+1.2,r-1.2]).filter(([l,r])=>r-l>=size);
      if(p.order==='right') bands.reverse();
      for(const [l,r] of bands) {
        if(isBreak(chars[i])) {consumed.push(chars[i++]);break;}
        const first=i,cap=Math.floor((r-l)/size);
        while(i<chars.length && !isBreak(chars[i]) && i-first<cap) i++;
        if (i===first) break;
        const natural=i;
        if(i<chars.length && !isBreak(chars[i])) {
          while(i>first&&(open.has(chars[i-1])||close.has(chars[i]))) i--;
          if(i===first){i=natural;relaxed++;}
        }
        const part=chars.slice(first,i);
        runs.push({top,x:l+(r-l-part.length*size)/2,part,first});
        consumed.push(...part);
        if(i<chars.length && isBreak(chars[i])) {consumed.push(chars[i++]);break;}
        if(i===chars.length) break;
      }
    }
    return {runs,placed:i,total:chars.length,relaxed,prefix:consumed.join(''),overflow:chars.slice(i).join('')};
  }
  function validate(p) {
    if(!p||p.format!=='vessel-poem/1'||typeof p.text!=='string'||p.text.length>16000||typeof p.title!=='string'||!p.title.trim()||p.title.length>40||typeof p.subtitle!=='string'||p.subtitle.length>80) throw Error('工程格式、标题或原文长度无效。');
    if(!Number.isInteger(p.size)||p.size<6||p.size>26||!Number.isInteger(p.leading)||p.leading<0||p.leading>14||!['left','right'].includes(p.order)) throw Error('排字参数超出可用范围。');
    if(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ufffe\uffff]|[\ud800-\udfff]/u.test(p.text+p.title+p.subtitle)) throw Error('文本含不可导出的控制符。');
    validateShapes(p.polys);
    return {format:p.format,title:p.title,subtitle:p.subtitle,text:p.text,polys:structuredClone(p.polys),size:p.size,leading:p.leading,order:p.order};
  }
  const api={units,inside,validateShapes,spans,layout,validate};
  if(typeof module!=='undefined') module.exports=api; else scope.Typesetter=api;
})(globalThis);

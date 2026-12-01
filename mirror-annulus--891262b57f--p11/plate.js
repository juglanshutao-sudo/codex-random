'use strict';
const Plate = (() => {
  const O=typeof module==='object'?require('./optics.js'):Optics;
  const colors=['#fffdf6','#193f44','#ec593c','#dfb754','#608e83'];
  const limits={radius:[12,35],height:[15,100],distance:[100,500],eye:[50,320]};
  const base={radius:22,height:52,distance:230,eye:170};
  const html=s=>s.replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]));
  function sample(mode) {
    const p=Array(2400).fill(0);
    const rect=(x,y,w,h,c)=>{for(let j=y;j<y+h;j++) for(let i=x;i<x+w;i++) p[j*60+i]=c;};
    function poly(points,color) {
      for(let j=0;j<40;j++) for(let i=0;i<60;i++) {
        let inside=false;
        for(let a=0,b=points.length-1;a<points.length;b=a++) {
          const [x,y]=points[a],[u,v]=points[b];
          if((y>j+.5)!==(v>j+.5) && i+.5<(u-x)*(j+.5-y)/(v-y)+x) inside=!inside;
        }
        if(inside) p[j*60+i]=color;
      }
    }
    if(mode==='bird') {
      for(let y=0;y<40;y++) for(let x=0;x<60;x++)
        if((x-40.5)**2+(y-13)**2<68) p[y*60+x]=2;
      // A migrating tern: long folded wing, forked tail, warm breast and coastal ripples.
      poly([[6,31],[16,22],[13,22],[18,19],[12,5],[19,9],[29,15],[34,16],[40,13],[44,14],[50,15],[44,17],[40,20],[34,23],[23,26],[14,31],[17,26]],1);
      poly([[14,7],[27,16],[35,18],[28,20],[22,18]],4);
      poly([[17,10],[28,17],[24,17]],0);
      poly([[21,22],[30,23],[40,18],[35,24],[25,26]],3);
      rect(41,14,1,1,0);
      for(const [x,y,w] of [[4,34,11],[18,34,5],[28,33,14],[44,33,8],[13,36,11],[37,36,6],[48,35,8]]) rect(x,y,w,1,4);
    }
    if(mode==='calibration') {
      rect(12,12,3,17,1); rect(15,12,10,3,1); rect(15,19,7,2,1);
      rect(31,20,10,2,2); poly([[40,16],[47,21],[40,26]],2);
      for(const y of [6,20,34]) for(const x of [7,30,53]) rect(x-1,y-1,2,2,3);
    }
    return {version:1,title:mode==='bird'?'过海 / Sea passage':mode==='calibration'?'方向与九点 / Registration':'无题 / Untitled',signature:'',geometry:{...base},pixels:p};
  }
  function validate(d) {
    if(!d || d.version!==1 || typeof d.title!=='string' || typeof d.signature!=='string' ||
      d.title.length>48 || d.signature.length>36 || !d.geometry || !Array.isArray(d.pixels) ||
      d.pixels.length!==2400 || !d.pixels.every(v=>Number.isInteger(v)&&v>=0&&v<colors.length))
      throw Error('文件格式、署名或墨色数据有误。');
    for(const [key,[min,max]] of Object.entries(limits)) {
      const n=d.geometry[key];
      if(!Number.isFinite(n)||n<min||n>max) throw Error('镜筒或眼位超出允许范围。');
    }
    return {version:1,title:d.title,signature:d.signature,geometry:Object.fromEntries(Object.keys(limits).map(k=>[k,d.geometry[k]])),pixels:[...d.pixels]};
  }
  function stats(doc,mesh) {
    let ink=0,printed=0; const causes={};
    mesh.forEach((q,k)=>{if(q.status!=='ok') causes[q.status]=(causes[q.status]||0)+1;
      if(doc.pixels[k]) { ink++; if(q.status==='ok') printed++; }
    });
    return {ink,printed,causes};
  }
  function proof(doc,mesh) {
    const pixels=Array(2400).fill(0);
    mesh.forEach((q,k)=>{
      if(!doc.pixels[k]||q.status!=='ok') return;
      const p=q.corners.reduce((s,c)=>[s[0]+c[0]/4,s[1]+c[1]/4],[0,0]);
      const ray=O.forward(p,doc.geometry);
      if(!ray) return;
      const [i,j]=O.pixel(...ray,doc.geometry).map(Math.floor);
      if(i>=0&&i<60&&j>=0&&j<40) pixels[j*60+i]=doc.pixels[k];
    });
    return pixels;
  }
  const f=v=>Number(v.toFixed(4));
  function svg(doc,mesh) {
    const g=doc.geometry;
    const groups=colors.map(()=>[]);
    mesh.forEach((q,k)=>{
      const color=doc.pixels[k];
      if(!color||q.status!=='ok') return;
      const xy=q.corners.map(([x,y])=>f(O.cx+x)+' '+f(O.cy-y));
      groups[color].push('M'+xy.join('L')+'Z');
    });
    const art=groups.map((segments,i)=>segments.length?`<path fill="${colors[i]}" d="${segments.join('')}"/>`:'').join('');
    const scaleTicks=Array.from({length:11},(_,i)=>`M${15+i*5} 272v${i%2?2:3.5}`).join('');
    return `<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" role="img" aria-label="A4 cylinder mirror print">
<rect width="210" height="297" fill="#fffdf6"/>
<g fill="#193f44" font-family="Noto Sans CJK SC,sans-serif"><text x="12" y="14" font-size="3.2" letter-spacing="1">MIRROR POST  /  CYLINDRICAL PRINT</text>
<text x="12" y="25" font-size="5.3" font-weight="bold" ${Array.from(doc.title).reduce((n,c)=>n+(c.charCodeAt(0)>255?5.3:3.3),0)>182?'textLength="182" lengthAdjust="spacingAndGlyphs"':''}>${html(doc.title)}</text><path d="M12 31H198" fill="none" stroke="#193f44" stroke-width=".3"/>
<circle cx="105" cy="109" r="${g.radius}" fill="none" stroke="#81948a" stroke-width=".32" stroke-dasharray="1.4 1"/>
<path d="M102 109h6m-3 -3v6" fill="none" stroke="#81948a" stroke-width=".3"/>
<text x="105" y="102" text-anchor="middle" font-size="3">放置镜筒</text>
<g id="paper-ink">${art}</g>
<path d="M105 247v9m-2-6 2-3 2 3" fill="none" stroke="#193f44" stroke-width=".55"/>
<text x="105" y="261" text-anchor="middle" font-size="3.2">从此侧看  /  VIEW FROM THIS EDGE</text>
<path d="M12 266H198" fill="none" stroke="#193f44" stroke-width=".3"/>
<line id="scale-50mm" x1="15" x2="65" y1="272" y2="272" stroke="#193f44" stroke-width=".4"/>
<path d="${scaleTicks}" stroke="#193f44" stroke-width=".3"/><text x="15" y="280" font-size="3">50 mm  ·  按 100% 打印</text>
<text x="84" y="273" font-size="3">筒径 Ø${f(2*g.radius)}  ×  高 ${g.height} mm</text>
<text x="84" y="280" font-size="3">眼距 ${g.distance} mm  /  眼高 ${g.eye} mm</text>
<text x="15" y="290" font-size="2.8">署名  /  ${html(doc.signature||'—')}</text></g></svg>`;
  }
  return {sample,validate,svg,proof,stats,colors,limits};
})();
if(typeof module==='object') module.exports=Plate;

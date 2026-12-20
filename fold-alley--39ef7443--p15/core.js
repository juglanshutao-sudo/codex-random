'use strict';
// Plain script for file:// operation, also importable from Node.
const Alley = (() => {
  const sheet = { width: 297, height: 210, spine: 105, margin: 8, web: 3 };
  const types = { arcade: 'Arcade', atelier: 'Atelier', conservatory: 'Conservatory', warehouse: 'Warehouse', townhouse: 'Townhouse' };
  const sample = { version: 1, title: 'Mercer Lane', angle: 90, buildings: [
    { id:'arcade', name:'Exchange arcade', type:'arcade', x:18, w:54, h:38, d:28 },
    { id:'atelier', name:'Clockmaker’s atelier', type:'atelier', x:78, w:38, h:68, d:19 },
    { id:'glass', name:'Winter garden', type:'conservatory', x:124, w:48, h:47, d:33 },
    { id:'store', name:'Canal warehouse', type:'warehouse', x:178, w:41, h:55, d:24 },
    { id:'home', name:'Printer’s house', type:'townhouse', x:226, w:34, h:42, d:16 }
  ]};
  function labelOK(s) { return typeof s === 'string' && s.trim().length > 0 && s.length <= 64 && !/[\x00-\x1f\x7f]/.test(s); }
  function validate(s) {
    if (!s || s.version !== 1 || !labelOK(s.title)) throw Error('Use a version 1 street with a title of 1–64 characters.');
    if (!Number.isInteger(s.angle) || s.angle < 0 || s.angle > 180) throw Error('Opening angle must be a whole degree from 0 to 180.');
    if (!Array.isArray(s.buildings) || s.buildings.length > 20) throw Error('A street can contain up to 20 buildings.');
    const ids = new Set();
    for (const b of s.buildings) {
      if (!b || typeof b.id !== 'string' || !/^[a-zA-Z][a-zA-Z0-9_-]{0,29}$/.test(b.id) || ids.has(b.id)) throw Error('Each building needs a unique identifier.');
      ids.add(b.id);
      if (!labelOK(b.name) || typeof b.type !== 'string' || !Object.hasOwn(types,b.type)) throw Error('Choose a façade and give it a name of 1–64 characters.');
      if (!['x','w','h','d'].every(k => Number.isInteger(b[k]))) throw Error('Enter whole millimetres for each dimension.');
      if (b.w < 14 || b.h < 12 || b.d < 6) throw Error('Minimum dimensions are 14 mm wide, 12 mm high and 6 mm deep.');
      if (b.x < sheet.margin || b.x+b.w > sheet.width-sheet.margin) throw Error('Leave an 8 mm margin on both ends of the street.');
      if (b.h+b.d > sheet.spine-sheet.margin) throw Error('Height + depth must be 97 mm or less to fit the closed card.');
    }
    const sorted = [...s.buildings].sort((a,b) => a.x-b.x);
    for (let i=1; i<sorted.length; i++) if (sorted[i].x < sorted[i-1].x + sorted[i-1].w + sheet.web)
      throw Error('Leave 3 mm of paper between '+sorted[i-1].name+' and '+sorted[i].name+'.');
    return s;
  }
  function pose(b, angle) {
    const a = angle * Math.PI / 180;
    const uy = angle === 90 ? 0 : Math.cos(a), uz = angle % 180 === 0 ? 0 : Math.sin(a);
    return { back:[b.h*uy,b.h*uz], ridge:[b.h*uy+b.d,b.h*uz], foot:[b.d,0], uy,uz };
  }
  function gapFor(s) {
    const gaps = []; let start = sheet.margin;
    for (const b of [...s.buildings].sort((a,b)=>a.x-b.x)) {
      gaps.push([start,b.x-sheet.web-start]); start=b.x+b.w+sheet.web;
    }
    gaps.push([start,sheet.width-sheet.margin-start]);
    const gap = gaps.sort((a,b)=>b[1]-a[1])[0];
    return gap[1]>=14 ? {x:gap[0],w:Math.min(42,gap[1])} : null;
  }
  // Ink strokes use local façade coordinates (x across, z upwards from the foot).
  function engraving(b) {
    const lines=[], w=b.w,h=b.h;
    function line(x,z,X,Z){ lines.push([[x,z],[X,Z]]); }
    function rect(x,z,W,H){ lines.push([[x,z],[x+W,z],[x+W,z+H],[x,z+H],[x,z]]); }
    function arch(x,z,W,H){
      const r=Math.min(W/2,H/2), top=z+H-r, pts=[[x,z],[x,top]];
      for(let j=0;j<=12;j++){const t=Math.PI-j*Math.PI/12;pts.push([x+W/2+W/2*Math.cos(t),top+r*Math.sin(t)]);}
      pts.push([x+W,z]);lines.push(pts);
    }
    line(1.2,2,w-1.2,2); line(1.2,h-2,w-1.2,h-2);
    const cols=Math.max(2,Math.floor((w-4)/9)), pitch=(w-4)/cols;
    if(b.type==='arcade'){
      line(1.5,h*.73,w-1.5,h*.73); line(1.5,h*.79,w-1.5,h*.79);
      for(let i=0;i<cols;i++){const x=2+i*pitch+0.8,W=pitch-1.6;arch(x,2,W,h*.61);line(x, h*.36,x+W,h*.36);line(x+W*.5,2,x+W*.5,h*.36);rect(x,h*.83,W,h*.08);}
    }else if(b.type==='conservatory'){
      const lo=h*.16,hi=h*.84;rect(2,lo,w-4,hi-lo);
      for(let i=1;i<cols*2;i++){const x=2+i*pitch/2;line(x,lo,x,hi);}
      for(const f of [.36,.58])line(2,h*f,w-2,h*f);
      for(let i=0;i<cols;i++){const x=2+i*pitch;lines.push([[x,hi],[x+pitch*.5,h*.94],[x+pitch,hi]]);}
    }else if(b.type==='warehouse'){
      for(const f of [.3,.58,.85]){line(1.5,h*f-1,w-1.5,h*f-1);for(let i=0;i<cols;i++){const x=2+i*pitch+1,W=pitch-2;rect(x,h*f,W,h*.095);line(x+W/2,h*f,x+W/2,h*(f+.095));}}
      rect(w*.37,2,w*.26,h*.19);
    }else{
      const rows=b.type==='atelier'?3:2;
      for(let j=0;j<rows;j++)for(let i=0;i<cols;i++){
        const x=2+i*pitch+1,z=h*(.35+j*(.53/rows)),W=pitch-2,H=h*.12;
        rect(x,z,W,H);line(x+W/2,z,x+W/2,z+H);line(x,z+H*.58,x+W,z+H*.58);
      }
      const door=w*.24; arch(w*.5-door*.5,2,door,h*.23);
      if(b.type==='atelier'){
        const r=Math.min(w*.13,h*.077),cx=w*.5,cz=h*.87,pts=[];
        for(let i=0;i<=24;i++)pts.push([cx+r*Math.cos(i*Math.PI/12),cz+r*Math.sin(i*Math.PI/12)]);
        lines.push(pts);lines.push([[cx,cz+r*.74],[cx,cz],[cx+r*.56,cz-r*.18]]);
      }else line(1.5,h*.83,w-1.5,h*.83);
    }
    return lines;
  }
  function pattern(s) {
    validate(s); const lines=[]; let end=0;
    const add=(kind,points,id='')=>lines.push({kind,points,id});
    for(const b of [...s.buildings].sort((a,b)=>a.x-b.x)){
      const x=b.x,X=x+b.w,back=sheet.spine-b.h,foot=sheet.spine+b.d,ridge=back+b.d;
      add('valley',[[end,sheet.spine],[x,sheet.spine]]);
      add('cut',[[x,back],[x,foot]],b.id);add('cut',[[X,back],[X,foot]],b.id);
      for(const [y,kind] of [[back,'valley'],[ridge,'mountain'],[foot,'valley']])add(kind,[[x,y],[X,y]],b.id);
      for(let k=2;k<b.d;k+=4)add('ink',[[x,back+k],[X,back+k]],b.id);
      for(const p of engraving(b))add('ink',p.map(([u,z])=>[x+u,foot-z]),b.id);
      end=X;
    }
    add('valley',[[end,sheet.spine],[sheet.width,sheet.spine]]);
    for(const [kind,x] of [['cut',76],['valley',119],['mountain',168],['ink',227]])add('sample-'+kind,[[x,194],[x+12,194]]);
    add('gauge',[[12,200],[62,200]]);add('gauge',[[12,198],[12,202]]);add('gauge',[[62,198],[62,202]]);
    return lines;
  }
  const styles={cut:{color:'#983d27',width:.45},valley:{color:'#33576c',width:.32,dash:[2,1.25]},mountain:{color:'#33576c',width:.32,dash:[4,1,.6,1]},ink:{color:'#8c887e',width:.19},gauge:{color:'#282e28',width:.3}};
  const lineStyle=kind=>styles[kind.replace(/^sample-/,'')];
  function captions(s){return [
    [8,8.5,3.6,s.title], [12,195,2.8,'FOLD ALLEY / A4'],
    [90,195,2.8,'Side cut'],[133,195,2.8,'Valley fold'],[182,195,2.8,'Mountain fold'],[241,195,2.8,'Ink only'],
    [76,200.5,2.8,'Printed face up. 1  Cut solid side lines.  2  Score valley and mountain folds as marked.'],
    [76,205.2,2.8,'3  Close with print inside. Push strips inward at the middle creases. Open to 90 degrees.'],
    [12,205.2,2.8,'50 mm   /   Print at 100%']
  ];}
  const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]));
  const fmt=n=>Number(n.toFixed(4));
  function svg(s, { standalone = true } = {}){
    const lines=pattern(s).map(l=>{const st=lineStyle(l.kind);return '<polyline data-kind="'+l.kind+'" data-id="'+l.id+'" points="'+l.points.map(p=>p.map(fmt).join(',')).join(' ')+'" fill="none" stroke="'+st.color+'" stroke-width="'+st.width+'"'+(st.dash?' stroke-dasharray="'+st.dash.join(' ')+'"':'')+'/>';});
    const labels=captions(s).map(([x,y,z,t])=>'<text x="'+x+'" y="'+y+'" font-family="sans-serif" font-size="'+z+'">'+esc(t)+'</text>');
    const printPage = standalone ? '<style>@page { size: A4 landscape; margin: 0; }</style>' : '';
    return '<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210"><title>'+esc(s.title)+'</title>'+printPage+'<rect width="297" height="210" fill="white"/>'+lines.join('')+labels.join('')+'</svg>';
  }
  const utf16Hex=s=>'FEFF'+s.split('').map(c=>c.charCodeAt(0).toString(16).padStart(4,'0')).join('');
  function titleBitmap(title) {
    // The browser's text shaping and font fallback retain non-Latin street names.
    const pixelsPerMM=12, canvas=document.createElement('canvas');
    canvas.width=281*pixelsPerMM;canvas.height=6*pixelsPerMM;
    const ctx=canvas.getContext('2d',{willReadFrequently:true});
    ctx.fillStyle='white';ctx.fillRect(0,0,canvas.width,canvas.height);
    ctx.fillStyle='black';ctx.font='43px sans-serif';ctx.fillText(title,0,52,canvas.width);
    const width=Math.min(canvas.width,Math.ceil(ctx.measureText(title).width)+4);
    const pixels=ctx.getImageData(0,0,width,canvas.height).data;
    let hex='';
    for(let row=0;row<canvas.height;row++)for(let col=0;col<width;col+=8){
      let byte=0;
      for(let bit=0;bit<8;bit++)if(col+bit>=width||pixels[4*(row*width+col+bit)]>=160)byte|=1<<(7-bit);
      hex+=byte.toString(16).padStart(2,'0');
    }
    return {width,height:canvas.height,hex:hex+'>',pixelsPerMM};
  }
  function pdf(s){
    const pt=72/25.4, W=fmt(sheet.width*pt),H=fmt(sheet.height*pt);
    const xy=([x,y])=>fmt(x*pt)+' '+fmt((sheet.height-y)*pt);
    const stream=pattern(s).map(l=>{
      const st=lineStyle(l.kind), rgb=st.color.slice(1).match(/../g).map(h=>fmt(parseInt(h,16)/255)).join(' ');
      return rgb+' RG '+fmt(st.width*pt)+' w ['+(st.dash||[]).map(v=>fmt(pt*v)).join(' ')+'] 0 d '+l.points.map((p,i)=>xy(p)+(i?' l':' m')).join(' ')+' S';
    });
    const titleNeedsShaping=/[^\x20-\x7e]/.test(s.title);
    let bitmap;
    for(const [i,[x,y,size,t]] of captions(s).entries()){
      if(i===0&&titleNeedsShaping&&typeof document!=='undefined'){
        bitmap=titleBitmap(t);
        const w=bitmap.width/bitmap.pixelsPerMM,h=bitmap.height/bitmap.pixelsPerMM;
        stream.push('q '+fmt(w*pt)+' 0 0 '+fmt(h*pt)+' '+xy([x,y-52/bitmap.pixelsPerMM+h])+' cm /StreetName Do Q');
      }else if(i===0&&titleNeedsShaping){
        stream.push('0 g BT /F2 '+fmt(size*pt)+' Tf '+xy([x,y])+' Td <'+utf16Hex(t).slice(4)+'> Tj ET');
      }else{
        stream.push('0 g BT /F1 '+fmt(size*pt)+' Tf '+xy([x,y])+' Td ('+t.replace(/[()\\]/g,'\\$&')+') Tj ET');
      }
    }
    const data=stream.join('\n')+'\n',font=titleNeedsShaping&&!bitmap?' /F2 7 0 R':'';
    const image=bitmap?' /XObject << /StreetName 7 0 R >>':'';
    const parts=['<< /Type /Catalog /Pages 2 0 R >>','<< /Type /Pages /Kids [3 0 R] /Count 1 >>','<< /Type /Page /Parent 2 0 R /MediaBox [0 0 '+W+' '+H+'] /Resources << /Font << /F1 4 0 R'+font+' >>'+image+' >> /Contents 5 0 R >>','<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>','<< /Length '+data.length+' >>\nstream\n'+data+'endstream','<< /Title <'+utf16Hex(s.title)+'> >>'];
    if(bitmap)parts.push('<< /Type /XObject /Subtype /Image /Width '+bitmap.width+' /Height '+bitmap.height+' /ColorSpace /DeviceGray /BitsPerComponent 1 /Filter /ASCIIHexDecode /Length '+bitmap.hex.length+' >>\nstream\n'+bitmap.hex+'\nendstream');
    else if(titleNeedsShaping)parts.push('<< /Type /Font /Subtype /Type0 /BaseFont /STSong-Light /Encoding /UniGB-UTF16-H /DescendantFonts [8 0 R] >>','<< /Type /Font /Subtype /CIDFontType0 /BaseFont /STSong-Light /CIDSystemInfo << /Registry (Adobe) /Ordering (GB1) /Supplement 4 >> >>');
    let out='%PDF-1.4\n',offsets=[0];
    parts.forEach((obj,i)=>{offsets.push(out.length);out+=(i+1)+' 0 obj\n'+obj+'\nendobj\n';});
    const xref=out.length,n=parts.length+1;
    return out+'xref\n0 '+n+'\n0000000000 65535 f \n'+offsets.slice(1).map(v=>String(v).padStart(10,'0')+' 00000 n \n').join('')+'trailer\n<< /Size '+n+' /Root 1 0 R /Info 6 0 R >>\nstartxref\n'+xref+'\n%%EOF\n';
  }
  return {sheet,types,sample,validate,pose,gapFor,engraving,pattern,svg,pdf,esc,fmt};
})();
if(typeof module !== 'undefined')module.exports=Alley;

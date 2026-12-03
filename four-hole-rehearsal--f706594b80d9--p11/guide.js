/* Entire file is ASCII, including the embedded CJK outline font and its Unicode map. */
(function(root){
  const mm=72/25.4;
  const pt=n=>(n*mm).toFixed(5);
  const hex=n=>n.toString(16).padStart(2,'0');
  function guide(p) {
    const engine=typeof module!=='undefined'?require('./model.js'):root.Bindery;
    const glyphs=typeof module!=='undefined'?require('./fonts/punch-glyphs.js'):root.PunchGlyphs;
    const b=engine.make(p), ops=[], used=new Map();
    const x0=(210-p.width)/2, y0=23+(245-p.height)/2;
    const esc=s=>s.replace(/[()\\]/g,'\\$&');
    function line(x,y,x1,y1,weight=.2) {
      ops.push(pt(weight)+' w '+pt(x)+' '+pt(297-y)+' m '+pt(x1)+' '+pt(297-y1)+' l S');
    }
    function label(x,y,s,size=8,vertical=false) {
      ops.push('BT '+(vertical?'0 1 -1 0':'1 0 0 1')+' '+pt(x)+' '+pt(297-y)+' Tm');
      for(const word of s.match(/[^\x00-\x7f]+|[\x00-\x7f]+/g)||[]){
        if(word.charCodeAt(0)<128)ops.push('/F1 '+size+' Tf ('+esc(word)+') Tj');
        else{
          const codes=[...word].map(ch=>{
            if(!glyphs[ch])throw Error('Missing PDF glyph '+ch);
            if(!used.has(ch))used.set(ch,used.size+1);
            return hex(used.get(ch));
          });
          ops.push('/FC '+size+' Tf <'+codes.join('')+'> Tj');
        }
      }
      ops.push('ET');
    }
    label(10,11,'四眼穿书  /  打孔纸样',15);
    label(128,11,'正面 / '+(p.side==='right'?'右':'左')+'侧书脊',10);
    label(10,17,'初次打印选择 A4 / 100% 实际大小, 关闭适应页面',9);
    ops.push('0.45 G');
    line(x0,y0,x0+p.width,y0); line(x0,y0+p.height,x0+p.width,y0+p.height);
    line(x0,y0,x0,y0+p.height); line(x0+p.width,y0,x0+p.width,y0+p.height);
    ops.push('0 G');
    const spineX=p.side==='right'?x0+p.width:x0;
    line(spineX,y0,spineX,y0+p.height,.55);
    for(let i=1;i<=4;i++){
      const a=b.hole(i,'front'),x=x0+a.x,y=y0+a.y;
      line(x-1.8,y,x+1.8,y,.22);line(x,y-1.8,x,y+1.8,.22);
      label(x+(p.side==='right'?-8:4),y+1,String(i));
    }
    label(x0,y0-1.4,'天头',7);
    label(10,275,'书宽 '+p.width+' / 书高 '+p.height+' / 脊边 '+p.spine+' / 天地留边 '+p.end+' mm',8);
    label(10,280,'孔距 '+Number(b.pitch.toFixed(3))+' mm   厚度 '+p.thickness+' mm   建议线长 '+b.cut+' cm',8);
    label(10,286,'先量横纵两条 50 mm 标尺, 均合格后沿外框裁切, 将粗边对齐书脊.',9);
    line(145,279,195,279,.3);
    for(let j=0;j<=5;j++)line(145+j*10,277.5,145+j*10,280.5);
    label(145,275,'横向 50 mm',9);
    // Place the longitudinal rule in the wider clear strip beside the row of holes.
    const hx=b.hole(1,'front').x;
    const x=x0+(hx>=p.width/2?hx/2:(hx+p.width)/2), y=y0+(p.height-50)/2;
    line(x,y,x,y+50,.3);
    for(let j=0;j<=5;j++)line(x-1.5,y+j*10,x+1.5,y+j*10);
    label(x-2.8,y+36,'纵向 50 mm',9,true);
    const objects=[];
    const add=s=>{objects.push(s);return objects.length};
    const stream=s=>'<< /Length '+(s.length+1)+' >>\nstream\n'+s+'\nendstream';
    add('<< /Type /Catalog /Pages 2 0 R >>');add('<< /Type /Pages /Kids [3 0 R] /Count 1 >>');
    add('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 '+pt(210)+' '+pt(297)+'] /Resources << /Font << /F1 4 0 R /FC 6 0 R >> >> /Contents 5 0 R >>');
    add('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>');add(stream(ops.join('\n')));add('');
    const refs=[];
    for(const [ch,code] of used)refs.push('/g'+code+' '+add(stream('1000 0 d0\n'+glyphs[ch]))+' 0 R');
    const names=[...used.values()].map(i=>'/g'+i).join(' ');
    const mappings=[...used].map(([ch,code])=>'<'+hex(code)+'> <'+ch.charCodeAt(0).toString(16)+'>').join('\n');
    const cmap=add(stream('/CIDInit /ProcSet findresource begin\n12 dict begin\nbegincmap\n/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def\n/CMapName /PunchMap def\n/CMapType 2 def\n1 begincodespacerange\n<00> <ff>\nendcodespacerange\n'+used.size+' beginbfchar\n'+mappings+'\nendbfchar\nendcmap\nCMapName currentdict /CMap defineresource pop\nend\nend'));
    objects[5]='<< /Type /Font /Subtype /Type3 /Name /PunchCJK /FontBBox [-1000 -1100 3000 3000] /FontMatrix [.001 0 0 .001 0 0] /CharProcs << '+refs.join(' ')+' >> /Encoding << /Type /Encoding /Differences [1 '+names+'] >> /FirstChar 1 /LastChar '+used.size+' /Widths ['+'1000 '.repeat(used.size)+'] /Resources << >> /ToUnicode '+cmap+' 0 R >>';
    let pdf='%PDF-1.4\n'+root.PunchFontLicense.replace(/[^\x20-\x7e\n]/g,' ').split('\n').map(s=>'% '+s+'\n').join(''),offsets=[0];
    objects.forEach((obj,i)=>{offsets.push(pdf.length);pdf+=(i+1)+' 0 obj\n'+obj+'\nendobj\n';});
    const start=pdf.length;
    pdf+='xref\n0 '+offsets.length+'\n0000000000 65535 f \n';
    offsets.slice(1).forEach(n=>{pdf+=String(n).padStart(10,'0')+' 00000 n \n';});
    return pdf+'trailer\n<< /Size '+offsets.length+' /Root 1 0 R >>\nstartxref\n'+start+'\n%%EOF\n';
  }
  root.punchGuide=guide;
  if(typeof module!=='undefined')module.exports=guide;
})(typeof globalThis!=='undefined'?globalThis:this);

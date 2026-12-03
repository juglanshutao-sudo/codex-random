'use strict';
// Emit ASCII PDF content streams. Physical geometry remains vector-based and uses mm from the page's upper left.
function makePDF(p){
  const report=inspect(p);
  if(report.errors.length)throw Error(report.errors.join(' '));
  const [W,H]=PAPER[p.paper],k=72/25.4,f=n=>(n*k).toFixed(5),parts=pagePlan(p);
  const start=p.origin==='head'?'HEAD':'TAIL',finish=p.origin==='head'?'TAIL':'HEAD';
  const coords=report.positions.map(o=>fromOrigin(p,o.x)).sort((a,b)=>a-b);
  function sheet(part,i){
    const cmd=[],{lo,hi}=part,span=mm(hi-lo),X=16,px=t=>X+t-lo;
    const line=(x,y,z,h,w=.17,g=.15)=>cmd.push(g+' G '+f(w)+' w '+f(x)+' '+f(H-y)+' m '+f(z)+' '+f(H-h)+' l S');
    const label=(x,y,t,size=9)=>cmd.push('0.1 g BT /F '+size+' Tf '+f(x)+' '+f(H-y)+' Td ('+t.replace(/[\\()]/g,'\\$&')+') Tj ET');
    function chinese(x,y,phrase,size=3){
      const scale=(size*k/1000).toFixed(8);
      for(const char of phrase){
        const glyph=PRINT_GLYPHS[char];
        if(glyph)cmd.push('q 0.1 g '+scale+' 0 0 '+scale+' '+f(x)+' '+f(H-y)+' cm '+glyph+' f Q');
        x+=size;
      }
    }
    function endMark(x,y,head){
      if(head){
        cmd.push('0.1 g '+f(x)+' '+f(H-y)+' m '+f(x+2)+' '+f(H-y+3)+' l '+f(x+4)+' '+f(H-y)+' l h f');
      }else{
        line(x,y-2.5,x+4,y-2.5,.4);line(x,y-1,x+4,y-1,.4);
      }
    }
    const center=63;
    label(X,17,'SEWING STATIONS',18);chinese(X+68,17,'实寸刺孔样板',4.8);
    label(X,25,p.paper+' landscape  /  Actual size 100%  /  Page '+(i+1)+' of '+parts.length+'  /  '+lo+' to '+hi+' mm from '+start);
    chinese(X,31,parts.length===1?'沿外框裁下  按虚线对折  同一端对齐逐帖转印':'拼接  将相邻纸条的上下两个十字重合再固定  按虚线对折');
    label(X,37,parts.length===1?'Cut the solid outline. Fold on centre line. Align '+start+' to the same end of each gathering.':'Cut the outline. Overlap matching register marks on adjacent strips, tape, then fold on centre line.');
    for(const y of [46,80])line(X,y,X+span,y);
    for(const x of [X,X+span])line(x,46,x,80);
    for(let t=Math.floor(lo/4)*4;t<hi;t+=4){
      const a=Math.max(t,lo),b=Math.min(t+2.2,hi);if(b>a)line(px(a),center,px(b),center,.12,.48);
    }
    if(i===0){
      endMark(X+1,51,start==='HEAD');
      chinese(X+6,51,start==='HEAD'?'书头':'书尾',2.7);
      label(X+1,55,start,6);
    }
    if(i===parts.length-1){
      const right=X+span-12;
      endMark(right,76,finish==='HEAD');
      chinese(right+5,76,finish==='HEAD'?'书头':'书尾',2.7);
      label(right,79,finish,6);
    }
    for(const s of p.stations){
      if(s.kind==='band'){
        const c=fromOrigin(p,s.c),a=Math.max(lo,c-s.w/2),b=Math.min(hi,c+s.w/2);
        if(b>a)cmd.push('0.88 g '+f(px(a))+' '+f(H-center+3)+' '+f(b-a)+' '+f(3)+' re f');
      }
      for(const v of holes(s).map(x=>fromOrigin(p,x))){
        if(v<lo||v>hi)continue;
        line(px(v),center-2.5,px(v),center+2.5,.22);
        line(Math.max(X,px(v)-1.3),center,Math.min(X+span,px(v)+1.3),center,.22);
      }
    }
    if(parts.length>1){
      const joins=[];
      if(i>0)joins.push([i,mm((lo+parts[i-1].hi)/2)]);
      if(i+1<parts.length)joins.push([i+1,mm((hi+parts[i+1].lo)/2)]);
      for(const [j,t] of joins){
        for(const y of [51,75]){
          line(px(t)-1.5,y,px(t)+1.5,y,.22);line(px(t),y-2,px(t),y+2,.22);
        }
        label(px(t)-2,56.4,'J'+j,7);
      }
      label(X,92,'Overlap = 12 mm. Match BOTH crosses for the same J number. Do not pierce registration marks.',8);
    }
    label(X,96,'CALIBRATION   /   Measure between end ticks before piercing.',10);
    line(X,101,X+100,101,.22);line(X,99,X,103);line(X+100,99,X+100,103);label(X+44,107,'100 mm');
    const here=coords.filter(x=>x>=lo&&x<=hi);
    chinese(X,114,'校准  用直尺量取两端刻度间距应为');label(X+51,114,'100 mm',8);
    label(X,121,'HOLE CENTRES FROM '+start+'  /  '+here.length+' holes on this strip   /   Spine '+p.length+' mm',10);
    for(let n=0;n<here.length;n+=12)label(X,130+Math.floor(n/12)*6,here.slice(n,n+12).join('    '),8);
    label(X,H-16,'If the 100 mm line measures short or long, disable Fit / Shrink and print Actual size again.',8);
    return cmd.join('\n')+'\n';
  }
  const objs=['<< /Type /Catalog /Pages 2 0 R >>','<< /Type /Pages /Kids ['+parts.map((a,i)=>(4+i*2)+' 0 R').join(' ')+'] /Count '+parts.length+' >>','<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>'];
  parts.forEach((part,i)=>{
    const content=sheet(part,i);
    objs.push('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 '+f(W)+' '+f(H)+'] /Resources << /Font << /F 3 0 R >> >> /Contents '+(5+i*2)+' 0 R >>','<< /Length '+content.length+' >>\nstream\n'+content+'endstream');
  });
  let data='%PDF-1.4\n';const offsets=['0000000000 65535 f '];
  objs.forEach((o,i)=>{offsets.push(String(data.length).padStart(10,'0')+' 00000 n ');data+=(i+1)+' 0 obj\n'+o+'\nendobj\n';});
  const startxref=data.length;
  return data+'xref\n0 '+offsets.length+'\n'+offsets.join('\n')+'\ntrailer\n<< /Size '+offsets.length+' /Root 1 0 R >>\nstartxref\n'+startxref+'\n%%EOF\n';
}

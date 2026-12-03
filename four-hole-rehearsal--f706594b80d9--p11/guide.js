/* A vector PDF with an exact ISO A4 media box. All drawing coordinates are mm. */
(function(root){
  const mm=72/25.4;
  const pt=n=>(n*mm).toFixed(5);
  function guide(p) {
    const engine=typeof module!=='undefined'?require('./model.js'):root.Bindery;
    const b=engine.make(p), out=[];
    const x0=(210-p.width)/2, y0=23+(245-p.height)/2;
    const esc=s=>s.replace(/[()\\]/g,'\\$&');
    function line(x,y,x1,y1,weight=.2) {
      out.push(pt(weight)+' w '+pt(x)+' '+pt(297-y)+' m '+pt(x1)+' '+pt(297-y1)+' l S');
    }
    function label(x,y,s,size=8) {
      out.push('BT /F1 '+size+' Tf '+pt(x)+' '+pt(297-y)+' Td ('+esc(s)+') Tj ET');
    }
    label(10,12,'FOUR-HOLE REHEARSAL    /    PUNCH TEMPLATE',13);
    label(10,18,'FRONT FACE   /   '+p.side.toUpperCase()+' SPINE   /   A4   /   100% ACTUAL SIZE');
    out.push('0.45 G');
    line(x0,y0,x0+p.width,y0); line(x0,y0+p.height,x0+p.width,y0+p.height);
    line(x0,y0,x0,y0+p.height); line(x0+p.width,y0,x0+p.width,y0+p.height);
    out.push('0 G');
    const spineX=p.side==='right'?x0+p.width:x0;
    line(spineX,y0,spineX,y0+p.height,.55);
    for(let i=1;i<=4;i++){
      const a=b.hole(i,'front'),x=x0+a.x,y=y0+a.y;
      line(x-1.8,y,x+1.8,y,.22);line(x,y-1.8,x,y+1.8,.22);
      label(x+(p.side==='right'?-8:4),y+1,String(i));
    }
    label(x0,y0-1.8,'HEAD',6);
    label(10,276,'Cover '+p.width+' x '+p.height+' mm    |    Spine inset '+p.spine+' mm    |    End inset '+p.end+' mm');
    label(10,282,'Pitch '+Number(b.pitch.toFixed(3))+' mm    |    Stack '+p.thickness+' mm    |    Suggested cut '+b.cut+' cm');
    line(145,279,195,279,.3);
    for(let j=0;j<=5;j++)line(145+j*10,277,145+j*10,280);
    label(145,285,'Measure this bar: 50 mm');
    label(10,289,'Trim on outline. Align bold edge with spine. Check scale before punching.');
    const content=out.join('\n')+'\n';
    const objs=['<< /Type /Catalog /Pages 2 0 R >>','<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
      '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 '+pt(210)+' '+pt(297)+'] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
      '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
      '<< /Length '+content.length+' >>\nstream\n'+content+'endstream'];
    let pdf='%PDF-1.4\n',offsets=[0];
    objs.forEach((obj,i)=>{offsets.push(pdf.length);pdf+=(i+1)+' 0 obj\n'+obj+'\nendobj\n';});
    const start=pdf.length;
    pdf+='xref\n0 6\n0000000000 65535 f \n';
    offsets.slice(1).forEach(n=>{pdf+=String(n).padStart(10,'0')+' 00000 n \n';});
    return pdf+'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n'+start+'\n%%EOF\n';
  }
  root.punchGuide=guide;
  if(typeof module!=='undefined')module.exports=guide;
})(typeof globalThis!=='undefined'?globalThis:this);

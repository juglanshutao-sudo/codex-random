'use strict';
// Native PDF geometry is emitted in PostScript points. Coordinates provided to drawing helpers are mm from the top left.
function makePDF(p) {
  const report=inspect(p);
  if(report.errors.length)throw Error(report.errors.join(' '));
  const [W,H]=PAPER[p.paper], k=72/25.4, f=n=>(n*k).toFixed(5), cmd=[];
  const line=(x,y,X,Y,width=0.17,gray=0.15)=>cmd.push(gray+' G '+f(width)+' w '+f(x)+' '+f(H-y)+' m '+f(X)+' '+f(H-Y)+' l S');
  const label=(x,y,t,size=9)=>cmd.push('0.1 g BT /F '+size+' Tf '+f(x)+' '+f(H-y)+' Td ('+t.replace(/[\\()]/g,'\\$&')+') Tj ET');
  const X=16, L=p.length, start=p.origin==='head'?'HEAD':'TAIL',finish=p.origin==='head'?'TAIL':'HEAD';
  label(X,17,'SEWING STATIONS',18);label(X,25,p.paper+' landscape  /  Actual size 100%  /  All dimensions in mm');
  label(X,36,'Cut the solid outline. Fold lengthwise on the centre line. Align '+start+' with the same end on each gathering.');
  const top=46,mid=63,bottom=80;
  for(const y of [top,bottom])line(X,y,X+L,y);
  for(const x of [X,X+L])line(x,top,x,bottom);
  for(let t=0;t<L;t+=4)line(X+t,mid,X+Math.min(L,t+2.2),mid,0.12,0.48);
  label(X+1,top+4,start,7);label(X+Math.max(0,L-9),bottom-2,finish,7);
  for(const s of p.stations){
    const loc=fromOrigin(p,s.c);
    if(s.kind==='band'){
      const x=X+loc-s.w/2;
      cmd.push('0.91 g '+f(x)+' '+f(H-mid+3)+' '+f(s.w)+' '+f(3)+' re f');
    }
    for(const x of holes(s).map(x=>X+fromOrigin(p,x))){
      line(x,mid-2.5,x,mid+2.5,0.22);line(x-1.3,mid,x+1.3,mid,0.22);
    }
  }
  label(X,93,'CALIBRATION   /   Measure between end ticks before piercing.',10);
  line(X,101,X+100,101,0.22);line(X,99,X,103);line(X+100,99,X+100,103);label(X+44,107,'100 mm');
  const coords=report.positions.map(o=>fromOrigin(p,o.x)).sort((a,b)=>a-b);
  label(X,121,'HOLE CENTRES FROM '+start+'  /  '+coords.length+' holes   /   Spine '+L+' mm',10);
  for(let i=0;i<coords.length;i+=12)label(X,130+Math.floor(i/12)*6,coords.slice(i,i+12).join('    '),8);
  label(X,H-16,'If the 100 mm line measures short or long, disable Fit / Shrink and print Actual size again.',8);
  const stream=cmd.join('\n')+'\n';
  const objs=['<< /Type /Catalog /Pages 2 0 R >>','<< /Type /Pages /Kids [3 0 R] /Count 1 >>','<< /Type /Page /Parent 2 0 R /MediaBox [0 0 '+f(W)+' '+f(H)+'] /Resources << /Font << /F 4 0 R >> >> /Contents 5 0 R >>','<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>','<< /Length '+stream.length+' >>\nstream\n'+stream+'endstream'];
  let data='%PDF-1.4\n',offsets=['0000000000 65535 f '];
  objs.forEach((o,i)=>{offsets.push(String(data.length).padStart(10,'0')+' 00000 n ');data+=(i+1)+' 0 obj\n'+o+'\nendobj\n';});
  const startxref=data.length;
  return data+'xref\n0 6\n'+offsets.join('\n')+'\ntrailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n'+startxref+'\n%%EOF\n';
}

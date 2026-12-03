import {compile,surfaceLength,mm,TAU,camera,visible} from './model.mjs';
const PT=72/25.4, W=210,H=297;
const F=n=>(n*PT).toFixed(4);
const pagePt=(x,y)=>F(x)+' '+F(H-y);
const rgb=c=>[1,3,5].map(i=>(parseInt(c.slice(i,i+2),16)/255).toFixed(4)).join(' ');
const literal=t=>t.replace(/[()\\]/g,s=>'\\'+s);
// Stamp the device's rendered glyphs once so the printed pages can travel without its CJK fonts.
function titleStamp(name) {
  if(typeof document==='undefined')return null;
  const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d');
  const font='64px "Noto Sans CJK SC", "PingFang SC", "Microsoft YaHei", sans-serif';
  ctx.font=font;const metrics=ctx.measureText(name);
  const left=Math.max(0,Math.ceil(metrics.actualBoundingBoxLeft));
  const width=canvas.width=Math.max(1,Math.ceil(Math.max(metrics.width,metrics.actualBoundingBoxRight))+left+4);
  const ascent=Math.ceil(metrics.actualBoundingBoxAscent),descent=Math.ceil(metrics.actualBoundingBoxDescent);
  const height=canvas.height=Math.max(1,ascent+descent+4);
  ctx.font=font;ctx.fillText(name,left+2,ascent+2);
  const pixels=ctx.getImageData(0,0,width,height).data,bytesPerRow=Math.ceil(width/8);
  const bits=new Uint8Array(bytesPerRow*height);
  for(let y=0;y<height;y++)for(let x=0;x<width;x++){
    if(pixels[4*(y*width+x)+3]>=96)bits[y*bytesPerRow+(x>>3)]|=128>>(x&7);
  }
  return {width,height,hex:Array.from(bits,b=>b.toString(16).padStart(2,'0')).join('')+'>'};
}
function printName(sheet,name,stamp,x,y,available) {
  const utf16=name.split('').map(c=>c.charCodeAt(0).toString(16).padStart(4,'0')).join('');
  const size=Math.min(10,available*PT/Math.max(1,[...name].length));
  // The Unicode text layer remains searchable. The image mask supplies identical visible glyphs on every sheet.
  sheet.ops.push('BT /CJK '+size.toFixed(3)+' Tf '+(stamp?'3':'0')+' Tr '+pagePt(x,y)+' Td <'+utf16+'> Tj 0 Tr ET');
  if(!stamp)return;
  const scale=Math.min(10/(PT*64),available/stamp.width);
  const w=stamp.width*scale,h=stamp.height*scale;
  sheet.ops.push('q '+rgb('#233d32')+' rg '+F(w)+' 0 0 '+F(h)+' '+pagePt(x,y+.45)+' cm /Name Do Q');
}
class Sheet {
  constructor(){this.ops=['1 J 1 j'];}
  line(x,y,X,Y,color='#243d35',width=.25){
    this.ops.push(rgb(color)+' RG '+F(width)+' w '+pagePt(x,y)+' m '+pagePt(X,Y)+' l S');
  }
  text(x,y,t,size=10,color='#233d32'){
    this.ops.push('BT /F1 '+size+' Tf '+rgb(color)+' rg '+pagePt(x,y)+' Td ('+literal(String(t))+') Tj ET');
  }
  path(points,color,width){
    if(points.length<2)return;
    this.ops.push(rgb(color)+' RG '+F(width)+' w '+points.map(([x,y],i)=>pagePt(x,y)+(i?' l':' m')).join(' ')+' S');
  }
  circle(x,y,r,color,w){
    this.path(Array.from({length:81},(_,i)=>[x+r*Math.sin(i*TAU/80),y+r*Math.cos(i*TAU/80)]),color,w);
  }
}
function createPDF(sheets,stamp) {
  const o=['','<< /Type /Catalog /Pages 2 0 R >>','','<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>'];
  o.push('<< /Type /Font /Subtype /Type0 /BaseFont /STSong-Light /Encoding /UniGB-UTF16-H /DescendantFonts [5 0 R] >>',
    '<< /Type /Font /Subtype /CIDFontType0 /BaseFont /STSong-Light /CIDSystemInfo << /Registry (Adobe) /Ordering (GB1) /Supplement 5 >> /FontDescriptor 6 0 R /DW 1000 >>',
    '<< /Type /FontDescriptor /FontName /STSong-Light /Flags 6 /FontBBox [-250 -250 1100 1000] /ItalicAngle 0 /Ascent 880 /Descent -120 /CapHeight 700 /StemV 80 >>');
  let imageResource='';
  if(stamp){
    imageResource='/XObject << /Name '+o.length+' 0 R >>';
    o.push('<< /Type /XObject /Subtype /Image /Width '+stamp.width+' /Height '+stamp.height+' /ImageMask true /BitsPerComponent 1 /Decode [1 0] /Filter /ASCIIHexDecode /Length '+stamp.hex.length+' >>\nstream\n'+stamp.hex+'\nendstream');
  }
  const pages=[];
  for(const sheet of sheets){
    const id=o.length,content=sheet.ops.join('\n');pages.push(id+' 0 R');
    o.push('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 '+F(W)+' '+F(H)+'] /Resources << /Font << /F1 3 0 R /CJK 4 0 R >> '+imageResource+' >> /Contents '+(id+1)+' 0 R >>');
    o.push('<< /Length '+content.length+' >>\nstream\n'+content+'\nendstream');
  }
  o[2]='<< /Type /Pages /Count '+sheets.length+' /Kids ['+pages.join(' ')+'] >>';
  let out='%PDF-1.4\n';const offsets=[0];
  for(let i=1;i<o.length;i++){offsets.push(out.length);out+=i+' 0 obj\n'+o[i]+'\nendobj\n';}
  const start=out.length;
  out+='xref\n0 '+o.length+'\n0000000000 65535 f \n'+offsets.slice(1).map(n=>String(n).padStart(10,'0')+' 00000 n \n').join('')+'trailer\n<< /Size '+o.length+' /Root 1 0 R >>\nstartxref\n'+start+'\n%%EOF';
  return new TextEncoder().encode(out);
}
function strip(sheet,x,y,len,label,markers=[]) {
  sheet.text(x,y-4,label,10);
  sheet.line(x,y,x+len,y);sheet.line(x,y+8,x+len,y+8);
  for(const k of [0,len])sheet.line(x+k,y,x+k,y+8);
  for(let i=1;i<len;i++)sheet.line(x+i,y+8,x+i,y+(i%10===0?3:i%5===0?5:6.8),'#7b8577',.14);
  for(const [f,c] of markers)sheet.line(x+len*f,y,x+len*f,y+5,c,.55);
}
const polar=camera(-Math.PI/2,0);
function diagram(s,segments,active,cx,cy,r) {
  s.circle(cx,cy,r,'#9fa99b',.23);
  for(let k=0;k<8;k++){const a=k*TAU/8;
    s.line(cx,cy,cx+r*Math.cos(a),cy+r*Math.sin(a),'#c4c8bd',.14);
  }
  for(const [idx,seg] of segments.entries()){
    const color=idx===active?'#91432f':'#b9bfb2';
    for(const run of visible(seg.points,polar))s.path(run.map(p=>[cx+r*p[0],cy+r*p[1]]),color,idx===active?.72:.23);
  }
  const q=polar(segments[active].b.p);
  s.circle(cx+r*q[0],cy+r*q[1],1.05,'#6c2b20',.45);
}
export function patternPDF(d) {
  const seg=compile(d),cover=new Sheet(),sheets=[cover],length=d.circumference/4;
  cover.text(17,20,'KIKU / STITCH ATLAS',24);cover.text(17,29,'SIMPLE 8  /  NORTH POLE  /  UWAGAKE CHIDORI',11);
  cover.text(17,43,'Circumference '+d.circumference+' mm   |   Thread '+d.thread+' mm   |   '+d.rows.length+' rounds   |   '+seg.length+' stitches');
  cover.text(17,52,'Print A4 at 100% / Actual size. Measure the check line before cutting strips.');
  cover.text(17,59,'A and B each form four tips. Transfer the first-round inner and outer marks along the meridians.');
  cover.text(17,66,'Mark 8 equatorial intervals. Number lines 1-8 clockwise as seen from the north pole.');
  cover.text(17,73,'Carry new rounds over earlier threads at the inner turn. Secure each turn with a small tack.');
  cover.line(18,88,118,88,'#283e35',.5);for(const x of [18,118])cover.line(x,85,x,91);
  cover.text(18,97,'100 mm calibration');
  for(const [i,g] of ['A','B'].entries()){
    const y=117+28*i,a=d.anchors[g];
    strip(cover,18,y,length,'Set '+g+'    N to EQ = '+mm(length)+' mm',[[a.near,'#b33f27'],[a.far,'#426953']]);
    cover.text(18,y+14,'Red: '+mm(length*a.near)+' mm from N.    Green: '+mm(length*(1-a.far))+' mm up from EQ.',9);
  }
  strip(cover,18,181,length/2,'One equator interval = '+mm(length/2)+' mm');
  cover.text(17,209,'Working order',16);
  for(let i=0;i<d.rows.length;i++){
    const col=Math.floor(i/8),j=i%8,x=18+col*45,y=221+j*7;
    cover.line(x,y-1,x+7,y-1,d.rows[i].color,1.75);cover.text(x+9,y,'R'+(i+1)+' / '+d.rows[i].group,9);
  }
  cover.text(17,278,'Surface thread: '+mm(surfaceLength(seg,d.circumference))+' mm total. Excludes anchoring and tails.',9);
  cover.text(17,287,'01  /  MEASURING STRIPS');
  d.rows.forEach((row,ri)=>{
    const s=new Sheet();sheets.push(s);const a=seg.slice(ri*8,ri*8+8),n=a[0].a.fraction,f=a[0].b.fraction;
    s.text(16,18,'KIKU / ROUND '+String(ri+1).padStart(2,'0')+'   /   SET '+row.group,18);
    s.line(16,27,39,27,row.color,2.5);s.text(43,28,row.color.toUpperCase()+'    |    set round '+(a[0].level+1),10);
    s.text(16,38,'Inner '+mm(n*length)+' mm from N.   Outer '+mm((1-f)*length)+' mm up from EQ.');
    s.text(16,46,'Each diagram faces north: line 1 points right; lines increase clockwise. The ring marks the arriving pin.',9);
    a.forEach((st,j)=>{
      const x=16+(j%2)*92,y=54+Math.floor(j/2)*54;
      diagram(s,a.slice(0,j+1),j,x+22,y+23,19);
      s.text(x+45,y+16,'STITCH '+(ri*8+j+1),10);
      s.text(x+45,y+23,'M'+st.a.line+' > M'+st.b.line,10);
      s.text(x+45,y+30,j%2?'inner / near N':'outer / near EQ',8);
    });
    s.text(16,273,'Surface thread for this round: '+mm(surfaceLength(a,d.circumference))+' mm. Allow extra for anchoring.',9);
    s.text(16,280,'Return to the first meridian after stitch 8. Park the thread and follow the next round.',9);
    s.text(16,288,String(ri+2).padStart(2,'0')+'  /  STITCH CARD');
  });
  const name=d.name.replace(/\s+/gu,' ').trim(),stamp=titleStamp(name);
  printName(cover,name,stamp,17,36,175);
  for(const sheet of sheets)printName(sheet,name,stamp,77,287,116);
  return createPDF(sheets,stamp);
}

// Coordinates in this file use the lower-left PDF origin. All layouts are in mm.
async function buildPressPdf(sheets, render) {
  const encoder = new TextEncoder();
  const objects = [];
  const reserve = () => { objects.push(null); return objects.length; };
  const add = value => { const id=reserve(); objects[id-1]=value; return id; };
  const stream = (dictionary, bytes) => [
    encoder.encode('<< '+dictionary+' /Length '+bytes.length+' >>\nstream\n'),
    bytes, encoder.encode('\nendstream')
  ];
  const pt = mm => (mm*72/25.4).toFixed(4);
  const box = values => '['+values.map(pt).join(' ')+']';
  const catalog = reserve(), tree = reserve();
  const regular = add('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>');
  const italic = add('<< /Type /Font /Subtype /Type1 /BaseFont /Times-Italic >>');
  const pageIds = [];
  for (const [i,sheet] of sheets.entries()) {
    const img = await render(sheet,i);
    const rgb = new Uint8Array(img.width*img.height*3);
    for(let p=0,k=0;p<img.data.length;p+=4) {
      rgb[k++]=img.data[p]; rgb[k++]=img.data[p+1]; rgb[k++]=img.data[p+2];
    }
    let pixels=rgb, filter='';
    if (typeof CompressionStream!=='undefined') {
      const compressed=new Blob([rgb]).stream().pipeThrough(new CompressionStream('deflate'));
      pixels=new Uint8Array(await new Response(compressed).arrayBuffer());
      filter=' /Filter /FlateDecode';
    }
    const image=add(stream('/Type /XObject /Subtype /Image /Width '+img.width+
      ' /Height '+img.height+' /ColorSpace /DeviceRGB /BitsPerComponent 8'+filter,pixels));
    const ops=['q '+pt(206)+' 0 0 '+pt(126)+' '+pt(45.5)+' '+pt(42)+' cm /Art Do Q'];
    const line=(x1,y1,x2,y2)=>ops.push(pt(x1)+' '+pt(y1)+' m '+pt(x2)+' '+pt(y2)+' l S');
    const label=(x,y,font,size,text)=>ops.push('BT /'+font+' '+size+' Tf '+pt(x)+' '+pt(y)+' Td ('+text+') Tj ET');
    ops.push('0.08 0.17 0.18 RG 0.08 0.17 0.18 rg 0.4 w');
    // Each trim mark starts 1 mm outside the bleed. The center remains unprinted.
    for (const [x,dx] of [[48.5,-1],[248.5,1]]) {
      for (const [y,dy] of [[45,-1],[165,1]]) {
        line(x+dx*4,y,x+dx*9,y);
        line(x,y+dy*4,x,y+dy*9);
      }
    }
    ops.push('[2 1] 0 d');
    for (const [y,dy] of [[45,-1],[165,1]]) line(148.5,y+dy*4,148.5,y+dy*9);
    ops.push('[] 0 d');
    label(48.5,190,'R',8,'TIDE PRESS   /   BOOK ARTS');
    label(48.5,179,'I',24,'After the Ebb');
    label(202,185,'R',10,i?'II   /   BACK ENDPAPER':'I   /   FRONT ENDPAPER');
    label(202,178,'R',8,'TRIM   200 x 120 mm');
    label(48.5,30,'R',8,'PRINT AT 100%');
    line(48.5,24,98.5,24);
    for(let t=0;t<=50;t+=5)line(48.5+t,24,48.5+t,24+(t%10?1.3:2.4));
    label(48.5,19,'R',7,'0');label(92,19,'R',7,'50 mm');
    label(112,29,'R',8,'SOLID   /   TRIM');label(112,22,'R',8,'DASH   /   FOLD');
    label(195,30,'R',8,'PIGMENT REGISTER');
    sheet.palette.forEach((hex,k)=>{
      const color=[1,3,5].map(j=>(parseInt(hex.slice(j,j+2),16)/255).toFixed(5));
      ops.push(color.join(' ')+' rg '+pt(195+k*9)+' '+pt(21)+' '+pt(8)+' '+pt(5)+' re f');
    });
    const content=add(stream('',encoder.encode(ops.join('\n'))));
    const page=add('<< /Type /Page /Parent '+tree+' 0 R /MediaBox '+box([0,0,297,210])+
      ' /TrimBox '+box([48.5,45,248.5,165])+' /BleedBox '+box([45.5,42,251.5,168])+
      ' /Resources << /Font << /R '+regular+' 0 R /I '+italic+' 0 R >> /XObject << /Art '+image+' 0 R >> >>'+
      ' /Contents '+content+' 0 R >>');
    pageIds.push(page);
  }
  objects[catalog-1]='<< /Type /Catalog /Pages '+tree+' 0 R /ViewerPreferences << /PrintScaling /None >> >>';
  objects[tree-1]='<< /Type /Pages /Count '+pageIds.length+' /Kids ['+pageIds.map(id=>id+' 0 R').join(' ')+'] >>';
  const parts=[], offsets=[0];
  let size=0;
  function write(piece) {
    const bytes=typeof piece==='string'?encoder.encode(piece):piece;
    parts.push(bytes); size+=bytes.length;
  }
  write('%PDF-1.4\n'); write(new Uint8Array([37,226,227,207,211,10]));
  for(const [i,obj] of objects.entries()) {
    offsets.push(size); write((i+1)+' 0 obj\n');
    for(const piece of Array.isArray(obj)?obj:[obj]) write(piece);
    write('\nendobj\n');
  }
  const start=size;
  write('xref\n0 '+offsets.length+'\n0000000000 65535 f \n');
  for(const offset of offsets.slice(1)) write(String(offset).padStart(10,'0')+' 00000 n \n');
  write('trailer\n<< /Size '+offsets.length+' /Root '+catalog+' 0 R >>\nstartxref\n'+start+'\n%%EOF\n');
  return new Blob(parts,{type:'application/pdf'});
}

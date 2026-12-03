(function(global){
 function download(file,blob){
   const href=URL.createObjectURL(blob),a=document.createElement('a');a.href=href;a.download=file;a.click();setTimeout(()=>URL.revokeObjectURL(href),3000);
 }
 async function raster(svg){
   const url=URL.createObjectURL(new Blob([svg],{type:'image/svg+xml;charset=utf-8'}));
   try{
    const img=new Image();img.src=url;await img.decode();
    const c=document.createElement('canvas');c.width=2480;c.height=3508;
    c.getContext('2d').drawImage(img,0,0,c.width,c.height);
    const b=await new Promise(ok=>c.toBlob(ok,'image/jpeg',.97));if(!b)throw Error('图像渲染失败');
    return new Uint8Array(await b.arrayBuffer());
   }finally{URL.revokeObjectURL(url);}
 }
 async function pdf(p){
   const pages=Drawing.sheets(p),objects=[],enc=new TextEncoder(),asBytes=v=>typeof v==='string'?enc.encode(v):v;
   const add=(...pieces)=>{objects.push(pieces.map(asBytes));return objects.length;};
   add('<< /Type /Catalog /Pages 2 0 R >>');
   add('<< /Type /Pages /Count '+pages.length+' /Kids ['+pages.map((_,i)=>(3+i*3)+' 0 R').join(' ')+'] >>');
   for(const {svg} of pages){
     const number=objects.length+1,data=await raster(svg);
     add('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595.27559 841.88976] /Resources << /XObject << /Sheet '+(number+1)+' 0 R >> >> /Contents '+(number+2)+' 0 R >>');
     add('<< /Type /XObject /Subtype /Image /Width 2480 /Height 3508 /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length '+data.length+' >>\nstream\n',data,'\nendstream');
     const cmd='q 595.27559 0 0 841.88976 0 0 cm /Sheet Do Q\n';add('<< /Length '+cmd.length+' >>\nstream\n'+cmd+'endstream');
   }
   let size=0;const buf=[],offset=[0];
   function put(s){const b=asBytes(s);buf.push(b);size+=b.length;}
   put('%PDF-1.4\n');
   objects.forEach((parts,i)=>{offset.push(size);put((i+1)+' 0 obj\n');parts.forEach(put);put('\nendobj\n');});
   const start=size;put('xref\n0 '+offset.length+'\n0000000000 65535 f \n');
   offset.slice(1).forEach(v=>put(String(v).padStart(10,'0')+' 00000 n \n'));
   put('trailer\n<< /Size '+offset.length+' /Root 1 0 R >>\nstartxref\n'+start+'\n%%EOF\n');
   return new Blob(buf,{type:'application/pdf'});
 }
 global.Output={download,pdf};
})(globalThis);

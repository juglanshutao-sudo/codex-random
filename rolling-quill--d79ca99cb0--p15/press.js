/* Ink separations share a single sheet. ZIP uses uncompressed UTF-8 entries. */
(function(root){
  "use strict";
  const Q=typeof module!=="undefined"&&module.exports?require("./core.js"):root.Quill;
  const f=Q.fmt;
  function passes(doc) {
    const inks=[...new Set(doc.pens.map(p=>p.ink.toLowerCase()))];
    return [...new Set([...(doc.inkOrder||[]).filter(ink=>inks.includes(ink)),...inks])];
  }
  function registration(box) {
    const [x,y,w,h]=box, inset=1.45, half=.65;
    const arms=[];
    for(const cx of [x+inset,x+w-inset])for(const cy of [y+inset,y+h-inset]){
      arms.push('M '+f(cx-half)+' '+f(cy)+' h '+f(2*half)+' M '+f(cx)+' '+f(cy-half)+' v '+f(2*half));
    }
    return arms.join(' ');
  }
  function plateSet(m,page,marks=false) {
    return passes(m.doc).map((ink,order)=>{
      const pens=[];
      m.doc.pens.forEach((p,i)=>{if(p.ink.toLowerCase()===ink)pens.push(i+1);});
      const art=pens.map(number=>page.layers[number-1]).join('\n');
      const register=marks?'<g inkscape:groupmode="layer" inkscape:label="Registration"><path fill="none" stroke="'+ink+'" stroke-width="0.2" d="'+registration(page.box)+'"/></g>':'';
      return {ink,order:order+1,pens,art,register,name:'plate-'+String(order+1).padStart(2,'0')+'-'+ink.slice(1)+'.svg'};
    });
  }
  function content(plates,selected){
    const active=selected?plates.filter(p=>p.ink===selected):plates;
    if(!active.length)throw Error("无法找到所选墨版。");
    return active.map(p=>p.art).join('\n')+'\n'+active[active.length-1].register;
  }
  function serialize(m,page,plates,selected) {
    return Q.documentSVG(m.doc.title,page,content(plates,selected));
  }
  function archiveFiles(m,page,marks) {
    const plates=plateSet(m,page,marks);
    const manifest={
      title:m.doc.title,units:"mm",viewBox:page.viewBox,widthMm:Number(f(page.box[2])),heightMm:Number(f(page.box[3])),
      registration:marks?"four 1.3 mm crosses, centers 1.45 mm from the corners":"none",
      passes:plates.map(p=>({order:p.order,file:p.name,ink:p.ink,pens:p.pens}))
    };
    return [
      {name:'manifest.json',text:JSON.stringify(manifest,null,2)+'\n'},
      {name:'overprint.svg',text:serialize(m,page,plates,null)},
      ...plates.map(p=>({name:p.name,text:serialize(m,page,plates,p.ink)}))
    ];
  }
  function crc32(bytes){
    let crc=0xffffffff;
    for(const byte of bytes){
      crc^=byte;
      for(let i=0;i<8;i++)crc=(crc>>>1)^((crc&1)?0xedb88320:0);
    }
    return (crc^0xffffffff)>>>0;
  }
  function zip(files) {
    const encoder=new TextEncoder(), local=[],central=[];
    let offset=0,centralSize=0;
    function header(size,signature){
      const bytes=new Uint8Array(size),view=new DataView(bytes.buffer);
      view.setUint32(0,signature,true);
      return {bytes,u16:(i,n)=>view.setUint16(i,n,true),u32:(i,n)=>view.setUint32(i,n,true)};
    }
    for(const file of files){
      const body=encoder.encode(file.text),name=encoder.encode(file.name),crc=crc32(body);
      const h=header(30,0x04034b50);
      h.u16(4,20);h.u16(6,0x800);h.u16(12,33);h.u32(14,crc);h.u32(18,body.length);h.u32(22,body.length);h.u16(26,name.length);
      local.push(h.bytes,name,body);
      const c=header(46,0x02014b50);
      c.u16(4,20);c.u16(6,20);c.u16(8,0x800);c.u16(14,33);c.u32(16,crc);c.u32(20,body.length);c.u32(24,body.length);c.u16(28,name.length);c.u32(42,offset);
      central.push(c.bytes,name);
      offset+=30+name.length+body.length;
      centralSize+=46+name.length;
    }
    const end=header(22,0x06054b50);
    end.u16(8,files.length);end.u16(10,files.length);end.u32(12,centralSize);end.u32(16,offset);
    const out=new Uint8Array(offset+centralSize+22);
    let at=0;
    for(const part of [...local,...central,end.bytes]){out.set(part,at);at+=part.length;}
    return out;
  }
  const api={passes,plateSet,content,serialize,archiveFiles,zip};
  if(typeof module!=="undefined"&&module.exports)module.exports=api;
  else root.QuillPress=api;
})(globalThis);

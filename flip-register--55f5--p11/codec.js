"use strict";
// PNG uses one filter-zero scanline per atlas row, 8-bit palette indices and transparent ink 0.
const AtlasCodec = (() => {
  const enc = new TextEncoder();
  const u32 = n => Uint8Array.of(n>>>24,n>>>16,n>>>8,n);
  function join(parts) {
    const out=new Uint8Array(parts.reduce((n,p)=>n+p.length,0));
    let i=0; for(const part of parts) {out.set(part,i); i+=part.length}
    return out;
  }
  const table=Array.from({length:256},(_,i)=>{
    let c=i; for(let k=0;k<8;k++) c=(c>>>1)^((c&1)?0xedb88320:0); return c>>>0;
  });
  function crc(bytes) {
    let c=0xffffffff; for(const b of bytes) c=(c>>>8)^table[(c^b)&255]; return (c^0xffffffff)>>>0;
  }
  const chunk=(type,data)=>{
    const body=join([enc.encode(type), data]); return join([u32(data.length),body,u32(crc(body))]);
  };
  async function png(p) {
    const width=p.width*p.frames.length, height=p.height;
    const rows=new Uint8Array((width+1)*height);
    for(let y=0;y<height;y++) p.frames.forEach((f,i)=>{
      rows.set(f.pixels.slice(y*p.width,(y+1)*p.width),y*(width+1)+1+i*p.width);
    });
    const compressed=await new Response(new Blob([rows]).stream().pipeThrough(new CompressionStream("deflate"))).arrayBuffer();
    const palette=Uint8Array.from(p.palette.flatMap(color=>[1,3,5].map(start=>parseInt(color.slice(start,start+2),16))));
    return join([Uint8Array.of(137,80,78,71,13,10,26,10),
      chunk("IHDR",join([u32(width),u32(height),Uint8Array.of(8,3,0,0,0)])),
      chunk("PLTE",palette),chunk("tRNS",Uint8Array.of(0)),chunk("IDAT",new Uint8Array(compressed)),chunk("IEND",new Uint8Array())]);
  }
  // ZIP stored entries. PNG is already compressed; no second codec is required.
  function zip(entries) {
    const le16=n=>Uint8Array.of(n,n>>>8), le32=n=>Uint8Array.of(n,n>>>8,n>>>16,n>>>24);
    const files=[],directory=[]; let offset=0;
    for(const [name,bytes] of entries) {
      const path=enc.encode(name), metrics=join([le32(crc(bytes)),le32(bytes.length),le32(bytes.length),le16(path.length),le16(0)]);
      const fields=join([le16(20),le16(0),le16(0),le16(0),le16(33),metrics]);
      const local=join([le32(0x04034b50),fields,path,bytes]);
      directory.push(join([le32(0x02014b50),le16(20),fields,le16(0),le16(0),le16(0),le32(0),le32(offset),path]));
      files.push(local);offset+=local.length;
    }
    const cd=join(directory), end=join([le32(0x06054b50),le16(0),le16(0),le16(entries.length),le16(entries.length),le32(cd.length),le32(offset),le16(0)]);
    return new Blob([...files,cd,end],{type:"application/zip"});
  }
  async function bundle(p) {
    return zip([["atlas.png",await png(p)],["timing.json",enc.encode(JSON.stringify(Flip.timing(p),null,2)+"\n")]]);
  }
  return {bundle};
})();

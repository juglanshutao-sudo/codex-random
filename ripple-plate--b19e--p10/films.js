// A stored ZIP of a handful of small, already-compressed PNGs. ASCII filenames,
// deterministic DOS date 1980-01-01. Directory offsets and CRCs cover each file.
const FilmArchive = (() => {
  const crcTable = Uint32Array.from({length:256}, (_,n) => {
    let crc=n;
    for(let bit=0;bit<8;bit++) crc=(crc>>>1)^((crc&1)?0xedb88320:0);
    return crc>>>0;
  });
  function crc32(bytes) {
    let crc=0xffffffff;
    for (const b of bytes) crc=(crc>>>8)^crcTable[(crc^b)&255];
    return (~crc)>>>0;
  }
  function header(size, signature) {
    const bytes = new Uint8Array(size), view=new DataView(bytes.buffer);
    view.setUint32(0,signature,true);
    return {bytes,u16:(at,value)=>view.setUint16(at,value,true),u32:(at,value)=>view.setUint32(at,value,true)};
  }
  async function zip(entries) {
    const encoder=new TextEncoder(), local=[], directory=[];
    let offset=0, dirSize=0;
    for (const [name,blob] of entries) {
      const filename=encoder.encode(name), bytes=new Uint8Array(await blob.arrayBuffer());
      const checksum=crc32(bytes), h=header(30,0x04034b50);
      h.u16(4,20);h.u16(12,33);h.u32(14,checksum);h.u32(18,bytes.length);
      h.u32(22,bytes.length);h.u16(26,filename.length);local.push(h.bytes,filename,bytes);
      const d=header(46,0x02014b50);
      d.u16(4,20);d.u16(6,20);d.u16(14,33);d.u32(16,checksum);d.u32(20,bytes.length);
      d.u32(24,bytes.length);d.u16(28,filename.length);d.u32(42,offset);
      directory.push(d.bytes,filename);dirSize+=46+filename.length;
      offset+=30+filename.length+bytes.length;
    }
    const end=header(22,0x06054b50);
    end.u16(8,entries.length);end.u16(10,entries.length);end.u32(12,dirSize);end.u32(16,offset);
    return new Blob([...local,...directory,end.bytes],{type:'application/zip'});
  }
  return {zip};
})();

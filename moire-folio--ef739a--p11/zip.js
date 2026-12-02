function crc32(bytes) {
    let crc=-1;
    for(const b of bytes) {
      crc^=b;
      for(let i=0;i<8;i++) crc=(crc>>>1)^((crc&1)?0xedb88320:0);
    }
    return (crc^-1)>>>0;
  }

/* ZIP's stored method keeps SVG text byte-for-byte identical to the source. */
function makePlateArchive(files) {
  const encoder=new TextEncoder(), local=[], directory=[];
  let start=0, centralSize=0;
  function header(size) {
    const bytes=new Uint8Array(size), view=new DataView(bytes.buffer);
    return {bytes,u16:(p,n)=>view.setUint16(p,n,true),u32:(p,n)=>view.setUint32(p,n,true)};
  }
  for(const [path,text] of Object.entries(files)) {
    const name=encoder.encode(path), data=encoder.encode(text), crc=crc32(data);
    const entry=header(30);
    entry.u32(0,0x04034b50);entry.u16(4,20);entry.u16(12,33);
    entry.u32(14,crc);entry.u32(18,data.length);entry.u32(22,data.length);entry.u16(26,name.length);
    local.push(entry.bytes,name,data);
    const dir=header(46);
    dir.u32(0,0x02014b50);dir.u16(4,20);dir.u16(6,20);dir.u16(14,33);
    dir.u32(16,crc);dir.u32(20,data.length);dir.u32(24,data.length);dir.u16(28,name.length);dir.u32(42,start);
    directory.push(dir.bytes,name);
    start+=30+name.length+data.length;
    centralSize+=46+name.length;
  }
  const end=header(22), count=Object.keys(files).length;
  end.u32(0,0x06054b50);end.u16(8,count);end.u16(10,count);end.u32(12,centralSize);end.u32(16,start);
  return new Blob([...local,...directory,end.bytes],{type:"application/zip"});
}

/* Our own downloads store recipe.json without compression. Ignore unrelated files
   and never expand a document to disk. Offsets are relative to the selected file. */
function extractPlateRecipe(bytes) {
  const view=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
  const u16=offset=>view.getUint16(offset,true), u32=offset=>view.getUint32(offset,true);
  const decoder=new TextDecoder("utf-8",{fatal:true});
  const endRecord=bytes.length-22;
  if(endRecord<0 || u32(endRecord)!==0x06054b50 || u32(endRecord+12)+u32(endRecord+16)!==endRecord)
    throw new Error("The ZIP is incomplete. Choose the original download or its recipe.json.");
  const directoryOffset=u32(endRecord+16);
  let offset=0;
  while(offset+30<=directoryOffset && u32(offset)===0x04034b50) {
    const size=u32(offset+18), rawSize=u32(offset+22);
    const nameEnd=offset+30+u16(offset+26), start=nameEnd+u16(offset+28), end=start+size;
    if(end>directoryOffset || u16(offset+6)!==0)break;
    const name=decoder.decode(bytes.subarray(offset+30,nameEnd));
    if(name==="recipe.json"){
      const payload=bytes.subarray(start,end);
      if(u16(offset+8)!==0 || size!==rawSize || size>8192 || u32(offset+14)!==crc32(payload))break;
      return decoder.decode(payload);
    }
    offset=end;
  }
  throw new Error("Choose an original Moiré Folio ZIP or its extracted recipe.json.");
}

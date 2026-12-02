// Uncompressed ZIP with ASCII filenames, UTF-8 XML data and per-file CRC-32.
function crc32(bytes) {
  let crc=0xffffffff;
  for(const byte of bytes) {
    crc^=byte;
    for(let bit=0;bit<8;bit++) crc=(crc>>>1)^((crc&1)?0xedb88320:0);
  }
  return (crc^0xffffffff)>>>0;
}
function record(size,words,dwords) {
  const bytes=new Uint8Array(size), view=new DataView(bytes.buffer);
  for(const [i,n] of words) view.setUint16(i,n,true);
  for(const [i,n] of dwords) view.setUint32(i,n,true);
  return bytes;
}
export function zipSheets(files) {
  let offset=0,centralSize=0;
  const chunks=[],directory=[],encode=new TextEncoder();
  for(const file of files){
    const label=encode.encode(file.name),data=encode.encode(file.content),crc=crc32(data);
    const local=record(30,[[4,20],[12,33],[26,label.length]],[[0,0x04034b50],[14,crc],[18,data.length],[22,data.length]]);
    chunks.push(local,label,data);
    const central=record(46,[[4,20],[6,20],[14,33],[28,label.length]],[[0,0x02014b50],[16,crc],[20,data.length],[24,data.length],[42,offset]]);
    directory.push(central,label);
    centralSize+=central.length+label.length;
    offset+=local.length+label.length+data.length;
  }
  const end=record(22,[[8,files.length],[10,files.length]],[[0,0x06054b50],[12,centralSize],[16,offset]]);
  return new Blob([...chunks,...directory,end],{type:'application/zip'});
}

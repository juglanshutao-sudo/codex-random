/* Single-channel, unsigned 16-bit PNG. All integers in the PNG use network byte order. */
(function (root) {
  "use strict";
  const ascii = text => Uint8Array.from(text, char => char.charCodeAt(0));
  const crcTable = Uint32Array.from({length:256}, (_,byte) => {
    let value=byte;
    for(let bit=0;bit<8;bit++)value=(value>>>1)^((value&1) ? 0xedb88320 : 0);
    return value;
  });

  function chunk(type,data) {
    const bytes=new Uint8Array(data.length+12), view=new DataView(bytes.buffer);
    view.setUint32(0,data.length);
    bytes.set(ascii(type),4);bytes.set(data,8);
    let crc=0xffffffff;
    for(let i=4;i<8+data.length;i++)crc=crcTable[(crc^bytes[i])&255]^(crc>>>8);
    view.setUint32(bytes.length-4,(crc^0xffffffff)>>>0);
    return bytes;
  }

  // Stored DEFLATE blocks keep the encoder offline and portable across browsers.
  function zlib(raw) {
    const blocks=Math.ceil(raw.length/65535), data=new Uint8Array(2+blocks*5+raw.length+4);
    const view=new DataView(data.buffer);
    data.set([0x78,0x01]);
    let offset=2;
    for(let start=0;start<raw.length;start+=65535){
      const length=Math.min(65535,raw.length-start);
      data[offset++]=Number(start+length===raw.length);
      view.setUint16(offset,length,true);
      view.setUint16(offset+2,length^0xffff,true);
      offset+=4;data.set(raw.subarray(start,start+length),offset);offset+=length;
    }
    let a=1,b=0;
    for(const v of raw){a=(a+v)%65521;b=(b+a)%65521;}
    view.setUint32(offset,(b*65536+a)>>>0);
    return data;
  }

  function encode(field,seed) {
    const {n,h}=field, distance=new Float64Array(n);
    for(let i=0;i<n;i++)distance[i]=Math.pow(2*i/(n-1)-1,2);
    let low=Infinity, high=-Infinity;
    for(let j=0;j<n;j++)for(let i=0;i<n;i++)if(distance[i]+distance[j]<=1){
      const value=h[j*n+i];
      low=Math.min(low,value);high=Math.max(high,value);
    }
    const step=(high-low)/65534, stride=1+n*2;
    const raw=new Uint8Array(n*stride), scanline=new DataView(raw.buffer);
    for(let j=0;j<n;j++)for(let i=0;i<n;i++)if(distance[i]+distance[j]<=1){
      const code=step===0 ? 1 : 1+Math.round((h[j*n+i]-low)/step);
      scanline.setUint16(j*stride+1+i*2,code);
    }
    const header=new Uint8Array(13), view=new DataView(header.buffer);
    view.setUint32(0,n);view.setUint32(4,n);header[8]=16;
    const metadata={
      Title:"Crater Clock synthetic relief", Seed:String(seed),
      HeightMin:String(low), HeightMax:String(high), HeightStep:String(step),
      HeightUnits:"disc diameter", HeightFormula:"h = HeightMin + (sample - 1) * HeightStep; sample 0 = no data"
    };
    const chunks=[Uint8Array.of(137,80,78,71,13,10,26,10),chunk("IHDR",header),chunk("tRNS",Uint8Array.of(0,0))];
    for(const [k,v] of Object.entries(metadata))chunks.push(chunk("tEXt",ascii(k+"\0"+v)));
    chunks.push(chunk("IDAT",zlib(raw)),chunk("IEND",new Uint8Array()));
    return new Blob(chunks,{type:"image/png"});
  }
  root.HeightPNG={encode};
})(globalThis);

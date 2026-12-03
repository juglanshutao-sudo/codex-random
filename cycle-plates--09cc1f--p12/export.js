'use strict';
const Exports = (() => {
  const enc=new TextEncoder();
  function crc(data){
    let x=0xffffffff;
    for(const b of data){x^=b;for(let i=0;i<8;i++)x=(x>>>1)^((x&1)?0xedb88320:0);}
    return (x^0xffffffff)>>>0;
  }
  // Stored ZIP entries keep PNG bytes intact. Headers use the DOS epoch.
  function zip(files){
    const local=[],central=[];let offset=0,centralSize=0;
    function header(length){const raw=new Uint8Array(length),v=new DataView(raw.buffer);return {raw,u16:(i,n)=>v.setUint16(i,n,true),u32:(i,n)=>v.setUint32(i,n,true)};}
    for(const [name,data] of files){
      const n=enc.encode(name),c=crc(data),l=header(30),d=header(46);
      l.u32(0,0x04034b50);l.u16(4,20);l.u16(12,33);l.u32(14,c);l.u32(18,data.length);l.u32(22,data.length);l.u16(26,n.length);
      d.u32(0,0x02014b50);d.u16(4,20);d.u16(6,20);d.u16(14,33);d.u32(16,c);d.u32(20,data.length);d.u32(24,data.length);d.u16(28,n.length);d.u32(42,offset);
      local.push(l.raw,n,data);central.push(d.raw,n);offset+=30+n.length+data.length;centralSize+=46+n.length;
    }
    const end=header(22);end.u32(0,0x06054b50);end.u16(8,files.length);end.u16(10,files.length);end.u32(12,centralSize);end.u32(16,offset);
    return new Blob([...local,...central,end.raw],{type:'application/zip'});
  }
  async function sheet(project,start,count){
    const period=Cycle.period(project),{width:w,height:h}=project;
    if (!Number.isSafeInteger(start)||!Number.isSafeInteger(count)||start<0||count<1||start+count>period||count>Cycle.LIMIT) throw Error('导出帧范围无效');
    const columns=Math.min(count, Math.ceil(Math.sqrt(count*h/w))),rows=Math.ceil(count/columns);
    const canvas=document.createElement('canvas');canvas.width=columns*w;canvas.height=rows*h;
    const ctx=canvas.getContext('2d'),frames=[];
    for(let i=0;i<count;i++){
      const x=i%columns*w,y=Math.floor(i/columns)*h;
      ctx.putImageData(new ImageData(Cycle.rgba(project,start+i),w,h),x,y);
      frames.push({tick:start+i,x,y,w,h,durationMs:project.frameMs});
    }
    const manifest={format:'cycle-plates/sheet-1',image:'frames.png',title:project.title,period,
      completeLoop:count===period,frameMs:project.frameMs,start,count,columns,rows,frames};
    const png=await new Promise(resolve=>canvas.toBlob(resolve,'image/png'));
    if(!png)throw Error('浏览器未能编码 PNG');
    return zip([['frames.png',new Uint8Array(await png.arrayBuffer())],['timing.json',enc.encode(JSON.stringify(manifest,null,2))]]);
  }
  function save(name,blob){
    const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name.replace(/[\\/:*?"<>|]/g,'-');a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),30000);
  }
  return {sheet,save};
})();

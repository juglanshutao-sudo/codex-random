'use strict';
const $ = id => document.getElementById(id);
const clone = x => JSON.parse(JSON.stringify(x));
const key = 'tide-press.edition.v1';
const finite = (n,a,b) => typeof n === 'number' && Number.isFinite(n) && n>=a && n<=b;
function checkBook(b) {
  function check(ok) { if (!ok) throw Error('无效配方：请使用两张 200 × 120 mm 的潮汐图版。'); }
  const short = s => typeof s === 'string' && s.trim().length>0 && s.length<=60;
  check(b?.format==='tide-endpapers/1' && Array.isArray(b.sheets) && b.sheets.length===2);
  for (const s of b.sheets) {
    check(s && short(s.title) && short(s.english));
    check(Array.isArray(s.palette) && s.palette.length===6 && s.palette.every(c=>typeof c==='string' && /^#[0-9a-f]{6}$/i.test(c)));
    check(Array.isArray(s.names) && s.names.length===6 && s.names.every(short));
    check(Number.isInteger(s.base) && finite(s.base,0,5));
    check(Array.isArray(s.ops) && s.ops.length>=1 && s.ops.length<=96);
    for (const o of s.ops) {
      check(o && (o.kind==='drop' || o.kind==='comb'));
      if (o.kind==='drop') check(finite(o.x,-200,400)&&finite(o.y,-120,240)&&finite(o.r,0,150)&&Number.isInteger(o.ink)&&finite(o.ink,0,5));
      else check(finite(o.angle,-180,180)&&finite(o.pitch,2,260)&&finite(o.offset,-260,260)&&finite(o.travel,-160,160));
    }
  }
}
let book=clone(TIDE_EDITION), active=0, count=0, selected=0, lastWorker, renderId=0;
try { const b=JSON.parse(localStorage.getItem(key)); if(b){checkBook(b);book=b;} } catch {}
const sheet=()=>book.sheets[active];
const pad=n=>String(n).padStart(2,'0');
function note(s) { $('status').textContent=s; }
function persist(){try{localStorage.setItem(key,JSON.stringify(book));note('已暂存本次改样。');}catch{note('请保存双版配方以保留改样。');}}
const workerText = 'const e=('+makeMarblingEngine.toString()+')();onmessage=({data})=>{const bytes=e.raster(data);postMessage(bytes,[bytes.buffer])};';
const workerUrl=URL.createObjectURL(new Blob([workerText],{type:'text/javascript'}));
function generate(sheet,width,height,count,samples,preview=false,bleedPixels=0){
  const worker=new Worker(workerUrl);
  if(preview) lastWorker=worker;
  return new Promise((resolve,reject)=>{
    worker.onmessage=({data})=>{worker.terminate();resolve(new ImageData(data,width,height));};
    worker.onerror=()=>{worker.terminate();reject(Error('绘制失败，请减小配方复杂度后重试。'));};
    worker.postMessage({sheet,width,height,count,samples,bleedPixels});
  });
}
function redraw() {
  const token=++renderId;
  if(lastWorker)lastWorker.terminate();
  const s=sheet();
  $('step').value=count;
  $('readstep').textContent= count ? (s.ops[count-1].kind==='drop'?'落滴 ':'梳划 ')+count+' / '+s.ops.length : '空槽 0 / '+s.ops.length;
  $('art').setAttribute('aria-busy','true');
  const w=Math.max(350,Math.min(1000,Math.round($('art').getBoundingClientRect().width/5)*5));
  generate(s,w,w*3/5,count,2,true).then(img=>{
    if(token!==renderId)return;
    const canvas=$('art');canvas.width=img.width;canvas.height=img.height;
    canvas.getContext('2d').putImageData(img,0,0);canvas.setAttribute('aria-busy','false');
  }).catch(e=>{if(token===renderId){$('art').setAttribute('aria-busy','false');note(e.message);}});
}
function button(text,handler) {const b=document.createElement('button');b.textContent=text;b.onclick=handler;return b;}
function gestureName(op,i) {
  return pad(i+1)+'　'+(op.kind==='drop'?'落滴 · '+sheet().names[op.ink]:'梳划 · '+op.angle+'°');
}
function changed() {
  $('gesture').options[selected].textContent=gestureName(sheet().ops[selected],selected);
  if (count<=selected) count=selected+1;
  persist();redraw();
}
function parameter(parent,op,field,name,min,max,unit) {
  const row=document.createElement('div');row.className='row';
  const label=document.createElement('label'), value=document.createElement('output'), slider=document.createElement('input');
  slider.type='range';slider.min=min;slider.max=max;slider.step='any';slider.value=op[field];slider.className='parameter';
  slider.id='param-'+field;label.htmlFor=slider.id;label.textContent=name;value.textContent=op[field]+unit;
  slider.oninput=()=>{op[field]=Math.round(Number(slider.value)*10)/10;value.textContent=op[field]+unit;changed();};
  row.append(label,value);parent.append(row,slider);
}
function controls(){
  const c=$('controls'), s=sheet(),o=s.ops[selected];c.replaceChildren();
  if(o.kind==='drop'){
    const field=document.createElement('fieldset'), legend=document.createElement('legend'), sw=document.createElement('div');sw.className='swatches';
    legend.textContent='单滴颜料 · '+s.names[o.ink];field.append(legend,sw);
    for(let i=0;i<s.palette.length;i++){
      const b=button('',()=>{o.ink=i;legend.textContent='单滴颜料 · '+s.names[i];for(const [j,el] of [...sw.children].entries())el.setAttribute('aria-pressed',j===i);changed();});
      b.setAttribute('aria-label','使用'+s.names[i]);b.title=s.names[i];b.style.backgroundColor=s.palette[i];b.setAttribute('aria-pressed',i===o.ink);sw.append(b);
    }
    c.append(field);parameter(c,o,'r','滴半径',0,150,' mm');
  } else {
    parameter(c,o,'pitch','梳齿间距',2,260,' mm');
    parameter(c,o,'travel','梳划行程',-160,160,' mm');
    const b=button('翻转这遍梳划 ⇄',()=>{o.travel=-o.travel;changed();controls();c.querySelector('.flip').focus();});b.className='flip';c.append(b);
  }
}
function mount(i){
  active=i;const s=sheet();
  for(const [n,id] of ['front','back'].entries()){$(id).setAttribute('aria-pressed',n===i);$(id).textContent=(n?'II':'I')+'　'+book.sheets[n].title;}
  $('title').textContent=s.title;$('eng').textContent=s.english;$('folio').textContent='PLATE '+(i?'II':'I');
  count=s.ops.length;$('step').max=count;
  selected=Math.max(0,s.ops.findIndex(o=>o.kind==='drop'&&o.ink===(i?4:5)));
  $('gesture').replaceChildren(...s.ops.map((op,n)=>new Option(gestureName(op,n),n)));
  $('gesture').value=selected;controls();redraw();
}
$('front').onclick=()=>mount(0);$('back').onclick=()=>mount(1);
$('gesture').onchange=()=>{selected=Number($('gesture').value);controls();};
$('step').oninput=()=>{count=Number($('step').value);redraw();};
$('fold').onchange=()=>$('board').classList.toggle('flat',!$('fold').checked);
function download(blob,name){
  const a=document.createElement('a'),url=URL.createObjectURL(blob);a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),15000);
}
$('save').onclick=()=>{download(new Blob([JSON.stringify(book,null,2)],{type:'application/json'}),'tide-endpapers.json');note('已导出双版配方。');};
$('load').onchange=async ev=>{
  const file=ev.target.files[0];ev.target.value='';if(!file)return;
  try{
    if(file.size>130000)throw Error('配方超出 130 KB。');
    let b;try{b=JSON.parse(await file.text());}catch{throw Error('无法读取 JSON。');}
    checkBook(b);book=b;mount(active);persist();note('已载入两张通页。');
  }catch(e){note(e.message);}
};
function canvasFor(w,h){const c=document.createElement('canvas');c.width=w;c.height=h;return c;}
async function makeProof(s) {
  const n=s.ops.length;
  const combSteps=s.ops.flatMap((op,i)=>op.kind==='comb'?[i+1]:[]);
  // The last tile already depicts the final step. Fall back if it would repeat.
  const stages=combSteps.length>=2 && combSteps[1]<n
    ? [combSteps[0]-1,combSteps[0],combSteps[1],n]
    : [0,Math.round(n/3),Math.round(n*2/3),n];
  const c=canvasFor(1260,910),ctx=c.getContext('2d');ctx.fillStyle='#f6f3e8';ctx.fillRect(0,0,c.width,c.height);
  ctx.fillStyle='#152f30';ctx.font='38px Georgia';ctx.fillText(s.english,32,55);
  ctx.font='16px sans-serif';ctx.fillText('工序小样  /  '+s.title,32,84);
  for(let j=0;j<4;j++){
    const x=32+(j%2)*611,y=104+Math.floor(j/2)*395, step=stages[j];
    ctx.putImageData(await generate(s,580,348,step,2),x,y);
    ctx.fillStyle='#152f30';ctx.font='18px sans-serif';
    const action=step ? s.ops[step-1].kind==='drop'?'落滴':'梳划' : '空槽';
    ctx.fillText(pad(step)+' / '+pad(n)+'     '+action,x,y+374);
  }
  return c;
}
function physicalPng(bytes){
  // Canvas encoders default to 96 dpi. Replace or insert pHYs with 12000 px/m.
  const view=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength), out=[bytes.slice(0,8)];
  const p=new Uint8Array(21),v=new DataView(p.buffer);v.setUint32(0,9);p.set([112,72,89,115],4);v.setUint32(8,12000);v.setUint32(12,12000);p[16]=1;
  let crc=-1;for(const b of p.slice(4,17)){crc^=b;for(let k=0;k<8;k++)crc=(crc>>>1)^((crc&1)?0xedb88320:0);}v.setUint32(17,(crc^-1)>>>0);
  for(let i=8;i<bytes.length;){const end=i+12+view.getUint32(i),name=String.fromCharCode(...bytes.slice(i+4,i+8));if(name!=='pHYs')out.push(bytes.slice(i,end));if(name==='IHDR')out.push(p);i=end;}
  return new Blob(out,{type:'image/png'});
}
function lockPrint(locked) {
  for (const id of ['print','proof','press']) $(id).disabled=locked;
}
$('press').onclick=async ()=>{
  const edition=clone(book);
  lockPrint(true);
  try {
    const pdf=await buildPressPdf(edition.sheets,async (s,i)=>{
      note('正在排印 '+(i===0?'前衬':'后衬')+'与四边出血…');
      return generate(s,2472,1512,s.ops.length,2,false,36);
    });
    download(pdf,'after-the-ebb-A4.pdf');
    note('双版 PDF 已导出。请用 A4 横向、实际大小打印。');
  } catch(e) {note(e.message);} finally {lockPrint(false);}
};
async function output(isProof){
  const s=clone(sheet()),id=active?'II':'I';
  lockPrint(true);note(isProof?'正在拉取四道工序小样…':'正在生成 2400 × 1440 px 通页…');
  try{
    let c;if(isProof)c=await makeProof(s);else{c=canvasFor(2400,1440);c.getContext('2d').putImageData(await generate(s,2400,1440,s.ops.length,2),0,0);}
    let blob=await new Promise((res,rej)=>c.toBlob(b=>b?res(b):rej(Error('PNG 编码失败。'))));
    if(!isProof)blob=physicalPng(new Uint8Array(await blob.arrayBuffer()));
    download(blob,'tide-'+id+(isProof?'-proof':'')+'.png');note((isProof?'工序小样':'通页')+'已导出 · '+s.title);
  }catch(e){note(e.message);}finally{lockPrint(false);}
}
$('print').onclick=()=>output(false);$('proof').onclick=()=>output(true);
mount(0);

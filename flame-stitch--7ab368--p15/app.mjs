import {presets,compile,ledger,drawing,threadMark} from './pattern.mjs';
import {checkpoint,restore,remap,nextOpen} from './progress.mjs';
const $=id=>document.getElementById(id), notify=text=>{$('message').textContent=text};
let data=compile(presets[0]),active=1,symbol=false,done=new Set();
for(const [idx,p] of presets.entries())$('preset').add(new Option(p.name,String(idx)));
const customOption=new Option('自定义图样','custom');customOption.disabled=true;$('preset').add(customOption);
function selectNeedle(id){
  active=Math.max(1,Math.min(id,data.stitches.length));
  const s=data.stitches[active-1];$('needle').value=active;
  $('readout').textContent=`第 ${s.id} 针 · 第 ${s.col} 列 · 孔 ${s.start} → ${s.end} · T${s.color+1}${s.clipped?' · 收边':''}`;
  $('chart').innerHTML=drawing(data,{symbol,active,done});
  $('mark').textContent=done.has(active)?'撤销已绣':'标记已绣';
  $('mark').setAttribute('aria-pressed',String(done.has(active)));
  $('progress-count').textContent=`已绣 ${done.size} / ${data.stitches.length} 针`;
  $('unfinished').disabled=done.size===data.stitches.length;
}
function render(p,fill,{progress=null,keep=false}={}){
  const prepared=compile(p);
  const state=progress?restore(progress,prepared.stitches.length):{needle:1,done:keep?remap(done,data,prepared):new Set()};
  data=prepared;done=state.done;const d=data.pattern;
  if(fill){
    for(const key of ['name','width','height','span','origin'])$(key).value=d[key];
    $('steps').value=d.steps.join(' ');$('palette').replaceChildren();
    d.colors.forEach((color,i)=>{const input=document.createElement('input');input.type='color';input.value=color;input.setAttribute('aria-label',`T${i+1} 颜色`);$('palette').append(input)});
  }
  $('title').textContent=d.name;$('shape').textContent=`${d.width} 列 × ${d.height} 格　·　${data.stitches.length} 针`;
  $('counts').innerHTML=data.counts.map((c,i)=>`<tr><td><span class="chip" style="background:${d.colors[i]}"></span>T${i+1}　${threadMark(i)}</td><td>${c.stitches}</td><td>${c.front}</td><td>${c.clipped}</td></tr>`).join('');
  $('needle').max=data.stitches.length;selectNeedle(state.needle);
}
$('zoom').onclick=()=>{
  const on=$('chart').classList.toggle('zoomed');
  $('zoom').setAttribute('aria-pressed',String(on));$('zoom').textContent=on?'全图':'放大';
  if(on){
    const group=$('chart').querySelector(`[data-id="${active}"]`);
    const origin=$('chart').getBoundingClientRect(),next=group.getBoundingClientRect();
    $('chart').scrollLeft+=next.left-origin.left-origin.width/2;
    $('chart').scrollTop+=next.top-origin.top-origin.height/2;
  }
};
function chooseSymbols(on){symbol=on;$('symbol').setAttribute('aria-pressed',String(on));$('thread').setAttribute('aria-pressed',String(!on));selectNeedle(active)}
$('thread').onclick=()=>chooseSymbols(false);$('symbol').onclick=()=>chooseSymbols(true);
$('chart').addEventListener('click',e=>{const s=e.target.closest('[data-id]');if(s)selectNeedle(+s.dataset.id)});
$('mark').onclick=()=>{if(done.has(active))done.delete(active);else done.add(active);selectNeedle(active)};
$('unfinished').onclick=()=>{const n=nextOpen(done,active,data.stitches.length);if(n!==null)selectNeedle(n)};
$('prev').onclick=()=>selectNeedle(active-1);$('next').onclick=()=>selectNeedle(active+1);
$('needle').onchange=e=>{const n=e.target.valueAsNumber;if(Number.isInteger(n))selectNeedle(n);else selectNeedle(active)};
$('controls').onsubmit=e=>{
  e.preventDefault();
  try{
    const original=done.size;
    render({name:$('name').value,width:$('width').valueAsNumber,height:$('height').valueAsNumber,span:$('span').valueAsNumber,origin:$('origin').valueAsNumber,
      steps:$('steps').value.trim().split(/[ ,，;；\s]+/).map(s=>s.length?Number(s):NaN), colors:[...$('palette').children].map(n=>n.value)},false,{keep:true});
    $('preset').value='custom';notify(`针谱已更新；保留 ${done.size} 针已绣记录，移除 ${original-done.size} 针位置或颜色有变的记录。`);
  }catch(err){notify(err.message)}
};
$('preset').onchange=()=>{render(presets[+$('preset').value],true);notify('已载入样谱。')};
function download(ext,text,type){
  const a=document.createElement('a'),url=URL.createObjectURL(new Blob([text],{type}));a.href=url;a.download=`${data.pattern.name}.${ext}`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1500);notify('已导出 '+a.download);
}
$('svg').onclick=()=>download('svg',drawing(data,{symbol,print:true}),'image/svg+xml');
$('csv').onclick=()=>download('csv',ledger(data),'text/csv;charset=utf-8');
$('json').onclick=()=>download('json',JSON.stringify({format:'flame-stitch/2',pattern:data.pattern,progress:checkpoint(done,active)},null,2),'application/json');
$('open').onclick=()=>$('file').click();
$('file').onchange=async e=>{
  try{
    const f=e.target.files[0];if(!f)return;if(f.size>262144)throw Error('工程文件超过 256 KiB');
    const doc=JSON.parse(await f.text());if(!['flame-stitch/1','flame-stitch/2'].includes(doc?.format))throw Error('工程格式不受支持');
    if(doc.format==='flame-stitch/2'&&!doc.progress)throw Error('工程缺少制作记录');
    render(doc.pattern,true,{progress:doc.format==='flame-stitch/2'?doc.progress:null});$('preset').value='custom';notify('已打开 '+data.pattern.name);
  }catch(err){notify('打开失败：'+err.message)}finally{e.target.value=''}
};
render(presets[0],true);

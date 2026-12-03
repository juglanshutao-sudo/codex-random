'use strict';
const {motifs,palettes,analyze,validateFile,validateWork,family,crossingSites,lineLabel}=PressCore;
const {sheet,field,inkIndex}=PressPrint;
const $=id=>document.getElementById(id);
const sample={title:'折潮',lines:motifs[0].lines,inks:palettes[0].colors,scan:.78};
let work=structuredClone(sample),proofs=[],timer=null,drag=null;
const announce=(msg,error=false)=>{ $('status').textContent=msg; $('status').className=error?'error':''; };
function stop(){clearInterval(timer);timer=null;$('play').textContent='▶ 连续扫印';}
function renderCrossings(sites){
  const panel=$('crossings');panel.replaceChildren();
  const span=(className,text)=>{const el=document.createElement('span');el.className=className;el.textContent=text;return el;};
  sites.forEach((site,index)=>{
    const row=document.createElement('div');row.className='cross-row';
    row.append(span('site-no',String(index+1)),span('site-height','距上沿 '+Number(site.height.toFixed(2))+'%'));
    const seq=ids=>ids.map(lineLabel).join(' ');
    const orderLine=document.createElement('span');orderLine.className='site-change';
    if(site.before.length<=4){
      for(const [side,ids] of [site.before,site.after].entries()){
        if(side)orderLine.append(' → ');
        ids.forEach((id,k)=>{
          if(k)orderLine.append(' ');
          const chip=span('line-chip',lineLabel(id));chip.style.setProperty('--ink',work.inks[inkIndex(id)]);
          orderLine.append(chip);
        });
      }
    }else{
      const short=ids=>lineLabel(ids[0])+'…'+lineLabel(ids.at(-1));
      orderLine.textContent=short(site.before)+' → '+short(site.after);
    }
    row.append(orderLine);panel.append(row);
    if(site.pairs.length>1){
      const details=document.createElement('details'),summary=document.createElement('summary');
      summary.textContent='展开 '+site.before.length+' 线 / '+site.pairs.length+' 对相交明细';
      const order=span('full-order',seq(site.before)+' → '+seq(site.after));
      const pairs=span('pair-list',site.pairs.map(p=>p.map(lineLabel).join('×')).join('、'));
      details.append(summary,order,pairs);panel.append(details);
    }
  });
}
function renderScan(){
  const analysis=analyze(work.lines),{events,slabs}=analysis;
  const passed=events.filter(e=>e.x<=work.scan+1e-12).length;
  const slab=slabs[passed];
  const current=events[passed-1];
  const sites=current && Math.abs(current.x-work.scan)<1e-10?crossingSites(analysis,passed-1):[];
  const unit=800/Math.max(200,$('sheet').clientWidth);
  $('sheet').innerHTML=sheet(work,{live:true,id:'press',sites,unit});
  renderCrossings(sites);
  $('scan').value=Math.round(work.scan*10000);
  $('scanvalue').textContent=(work.scan*100).toFixed(1)+'%';
  $('bedmeta').textContent=work.lines.length+' 根线段 · 三色套印';
  $('eventcount').textContent='交点组 '+passed+' / '+events.length;
  $('order').textContent='当前切面（上→下）　'+slab.order.map(lineLabel).join(' › ')+'　·　纸右字母标示终点';
  $('prev').disabled=work.scan===0;$('next').disabled=work.scan===1;
}
function renderWork(){
  $('title').value=work.title;
  const found=motifs.findIndex(m=>JSON.stringify(m.lines)===JSON.stringify(work.lines));
  $('motif').value=found<0?'custom':String(found);
  palettes.forEach((p,i)=>{
    const active=p.colors.every((c,k)=>c===work.inks[k]);const b=$('pal'+i);
    b.classList.toggle('picked',active);b.setAttribute('aria-pressed',active);
  });
  work.inks.forEach((c,i)=>$('color'+i).value=c);renderScan();
}
function button(text,handler){const b=document.createElement('button');b.textContent=text;b.onclick=handler;return b;}
function saveBlob(text,type,filename){
  const url=URL.createObjectURL(new Blob([text],{type}));
  const link=document.createElement('a');link.href=url;link.download=filename;link.click();
  setTimeout(()=>URL.revokeObjectURL(url),5000);
}
const safeName=s=>s.replace(/[<>:"/\\|?*\x00-\x1f]/g,'_');
function renderProofs(){
  $('compare').hidden=proofs.length<2;
  const holder=$('proofs');holder.replaceChildren();$('proofcount').textContent=proofs.length+' / 24 张';
  if(!proofs.length){const p=document.createElement('p');p.textContent='留取当前印样，即可比较版本、重开或导出 SVG 墨版。';holder.append(p);return;}
  proofs.forEach((w,i)=>{
    const card=document.createElement('article');card.className='proof';
    const thumb=document.createElement('div');thumb.className='thumb';thumb.innerHTML=sheet(w,{id:'thumb'+i});
    const title=document.createElement('h3');title.textContent=String(i+1).padStart(2,'0')+'　'+w.title+' · '+Math.round(w.scan*100)+'%';
    const row=document.createElement('div');row.className='proof-actions';
    const open=button('重开',()=>{stop();work=structuredClone(w);renderWork();announce('已重开印样 '+(i+1)+'。');$('scan').focus();});
    const plate=document.createElement('select');plate.setAttribute('aria-label','印样 '+(i+1)+' 导出版次');
    ['三色合印','墨版 1','墨版 2','墨版 3'].forEach((s,k)=>plate.add(new Option(s,String(k-1))));
    const exportBtn=button('导出 SVG',()=>{
      const k=Number(plate.value),suffix=k<0?'合印':'墨版'+(k+1);
      saveBlob(sheet(w,{plate:k,id:'print'}),'image/svg+xml',safeName(w.title)+'-'+(i+1)+'-'+suffix+'.svg');
      announce('已导出「'+w.title+'」'+suffix+'。');
    });
    row.append(open,plate,exportBtn);card.append(thumb,title,row);holder.append(card);
  });
}
palettes.forEach((p,i)=>{
  const b=button('',()=>{work.inks=[...p.colors];renderWork();announce('已配墨：'+p.name+'。');});b.id='pal'+i;b.className='palette';b.title=p.name;b.setAttribute('aria-label',p.name);
  p.colors.forEach(c=>{const s=document.createElement('i');s.style.setProperty('--color',c);b.append(s);});$('palettes').append(b);
});
for(let i=0;i<3;i++){
  const l=document.createElement('label');l.textContent='0'+(i+1);
  const c=document.createElement('input');c.type='color';c.id='color'+i;c.setAttribute('aria-label','自定墨色 '+(i+1));
  c.oninput=()=>{work.inks[i]=c.value;renderWork();};l.append(c);$('colors').append(l);
}
function move(x){work.scan=Math.max(0,Math.min(1,x));renderScan();}
$('scan').oninput=e=>{stop();move(Number(e.target.value)/10000);};
for(let dir of [-1,1]){
  $(dir<0?'prev':'next').onclick=()=>{
    stop();const marks=[0,...analyze(work.lines).events.map(e=>e.x),1];
    const x=dir>0?marks.find(v=>v>work.scan+1e-12):marks.reverse().find(v=>v<work.scan-1e-12);
    if(x!==undefined)move(x);
  };
}
$('play').onclick=()=>{
  if(timer){stop();return;}if(work.scan>=1)move(0);
  $('play').textContent='Ⅱ 暂停扫印';const start=performance.now(),from=work.scan;
  timer=setInterval(()=>{move(from+(performance.now()-start)/10000);if(work.scan>=1)stop();},50);
};
function onPaper(e){const r=$('sheet').getBoundingClientRect();move(((e.clientX-r.left)/r.width*800-field.x)/field.w);}
$('sheet').onpointerdown=e=>{if(e.button!==0)return;stop();drag=e.pointerId;$('sheet').setPointerCapture(drag);onPaper(e);};
$('sheet').onpointermove=e=>{if(drag===e.pointerId)onPaper(e);};
$('sheet').onlostpointercapture=()=>{drag=null;};
$('motif').onchange=e=>{stop();const m=motifs[Number(e.target.value)];work.lines=structuredClone(m.lines);work.title=m.name;renderWork();announce('已换用「'+m.name+'」线束。');};
$('reroll').onclick=()=>{stop();const seed=crypto.getRandomValues(new Uint32Array(1))[0];work.lines=family(seed);work.title='散版 '+seed.toString(16).toUpperCase();renderWork();announce('新线束已上版。');};
$('edit').onclick=()=>{stop();$('endpoints').value=work.lines.map(l=>l.join(', ')).join('\n');$('editerror').textContent='';$('editor').showModal();};
$('cancel').onclick=()=>$('editor').close();
$('editform').onsubmit=e=>{
  e.preventDefault();
  try{
    const rows=$('endpoints').value.trim().split(/\n/).map((s,i)=>{
      const m=s.trim().match(/^(\d+)\s*[,，\s]\s*(\d+)$/);
      if(!m)throw Error('第 '+(i+1)+' 行需要两个整数，如 10, 85。');return [Number(m[1]),Number(m[2])];
    });
    const checked=validateWork({...work,title:$('title').value,lines:rows});
    work=checked;renderWork();$('editor').close();announce('已重新计算线束和交点。');
  }catch(err){$('editerror').textContent=err.message;}
};
$('title').oninput=e=>{work.title=e.target.value;renderScan();};
$('pull').onclick=()=>{
  try{const copy=validateWork(work);if(proofs.length>=24)throw Error('晾印架已满 24 张。请保存作品后，打开新的作品。');
    proofs.push(copy);renderProofs();announce('第 '+proofs.length+' 张已留在晾印架，可在下方导出。');}
  catch(err){announce(err.message,true);}
};
$('save').onclick=()=>{
  try{const obj=validateFile({format:'crossing-impressions/1',work,proofs});saveBlob(JSON.stringify(obj,null,2)+'\n','application/json',safeName(obj.work.title)+'.json');announce('已保存作品和 '+proofs.length+' 张印样。');}catch(err){announce(err.message,true);}
};
$('open').onclick=()=>$('file').click();
$('file').onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  try{if(file.size>256000)throw Error('作品文件超过 256 KB。');const obj=validateFile(JSON.parse(await file.text()));stop();work=obj.work;proofs=obj.proofs;renderWork();renderProofs();announce('已打开作品「'+work.title+'」，架上 '+proofs.length+' 张印样。');}
  catch(err){announce('打开失败：'+(err instanceof SyntaxError?'JSON 格式错误。':err.message),true);}finally{e.target.value='';}
};
$('compare').onclick=()=>{
  stop();
  openComparison(proofs,derived=>{
    work=derived;renderWork();
    announce('已将借墨稿上版，可调节并留取为新印样。');
    $('scan').focus();
  });
};
renderWork();renderProofs();
new ResizeObserver(renderScan).observe($('sheet'));

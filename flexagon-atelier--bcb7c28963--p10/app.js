"use strict";
(() => {
  const $=id=>document.getElementById(id), A=Art, M=FlexModel;
  const KEY='fold-atelier.project.v1', labels=['花冠','潮汐','星图'];
  const initial={format:'fold-atelier',version:1,name:'三色植物志',faces:Array.from({length:3},(_,f)=>Array.from({length:6},(_,s)=>({
    motif:[0,1,2][f],ink:[[0,4,0,5,0,4],[1,3,1,3,1,3],[2,3,2,5,2,5]][f][s],turn:0,mark:''
  })))};
  const validInt=(v,n)=>Number.isInteger(v)&&v>=0&&v<n;
  function decode(text){
    const o=JSON.parse(text);
    if(!o||o.format!=='fold-atelier'||o.version!==1||typeof o.name!=='string'||!o.name.trim()||o.name.length>45||!Array.isArray(o.faces)||o.faces.length!==3)throw Error('工程格式、版本或名称无效');
    const faces=o.faces.map(f=>{
      if(!Array.isArray(f)||f.length!==6)throw Error('每面必须含有六格');
      return f.map(t=>{
        if(!t||!validInt(t.motif,A.names.length)||!validInt(t.ink,A.inks.length)||!validInt(t.turn,3)||typeof t.mark!=='string'||t.mark.length>8)throw Error('图块配色、方向或标记无效');
        return {motif:t.motif,ink:t.ink,turn:t.turn,mark:t.mark};
      });
    });
    return {format:'fold-atelier',version:1,name:o.name,faces};
  }
  let data=structuredClone(initial),face=0,slot=0,mode='edit',top=0,back=1,showIds=false;
  let history=[];
  const status=t=>{$('notice').textContent=t;};
  try{
    const previous=localStorage.getItem(KEY);
    if(previous)data=decode(previous);
    $('storage').textContent=previous?'已恢复草稿':'本地草稿';
  }catch(e){status('上次草稿未能读取，当前显示示例。');}
  function record(){history.push(JSON.stringify(data));if(history.length>50)history.shift();}
  function persist(){
    try{localStorage.setItem(KEY,JSON.stringify(data));$('storage').textContent='草稿已保存';}
    catch{$('storage').textContent='本地存储不可用';status('当前浏览器不能保存草稿，可用“保存工程”下载文件。');}
  }
  function change(fn){
    record();fn();persist();draw();
  }
  function download(blob,name){
    const url=URL.createObjectURL(blob),a=document.createElement('a');
    a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  const basename=()=>data.name.replace(/[\\/:*?"<>|\u0000-\u001f]/g,'_');
  const letters='ABC';
  function showBoard(){
    const sim=mode==='flex',current=sim?top:face;
    $('editMode').setAttribute('aria-pressed',!sim);$('flexMode').setAttribute('aria-pressed',sim);
    $('currentFace').textContent='FACE '+letters[current];
    $('currentLabel').textContent=sim?'捏折读面':'图样编排';
    $('modeHint').textContent=sim?'按当前折态的基准角，从上方顺时针读格。':'点选一格，更改图案、油墨或朝向。';
    $('artboard').innerHTML=A.hex(data,current,'stage',{interactive:!sim,selected:sim?-1:slot,exposed:sim?M.exposed(top,back):null});
    $('faces').innerHTML=labels.map((name,i)=>`<button class="faceButton" data-face="${i}" aria-label="编辑 ${letters[i]} 面" aria-pressed="${current===i}">${A.hex(data,i,'mini'+i)}<span><small>FACE ${letters[i]}</small><b>${name}</b></span></button>`).join('');
  }
  function showControls(){
    if(mode==='flex'){
      const hidden=3-top-back;
      $('toolTitle').textContent='捏折读面';$('toolIndex').textContent='PINCH FLEX';
      $('controls').innerHTML=`<div class="simRead">${[[top,'朝上'],[back,'背面'],[hidden,'藏面']].map(([f,s])=>`<div><small>${s}</small><b>${letters[f]}</b></div>`).join('')}</div><p class="simInfo">把背面沿三条间隔的折缝合起，展开中心，再将新面朝上。翻转可从另一侧观察。</p><div class="simButtons"><button id="pinch">捏开藏面</button><button id="flip">翻转纸玩具</button></div><div class="readout"><span>当前六格 · 顺时针纸叶与印面</span>${M.exposed(top,back).map(e=>e.leaf+(e.side==='F'?'正':'反')).join(' · ')}</div>`;
      $('pinch').onclick=()=>{const old=top;top=hidden;back=old;draw();};
      $('flip').onclick=()=>{[top,back]=[back,top];draw();};
      return;
    }
    const t=data.faces[face][slot],e=M.faces[face][slot];
    $('toolTitle').textContent='图块设置';$('toolIndex').textContent=letters[face]+' / 0'+(slot+1);
    $('controls').innerHTML=`<div class="row"><p class="grouplabel">印纹</p><span style="font-size:.75rem;color:#59685b">纸叶 ${e.leaf} · ${e.side==='F'?'正面':'反面'}</span></div><div class="motifs">${A.names.map((n,i)=>`<button data-motif="${i}" aria-pressed="${t.motif===i}"><svg viewBox="0 0 100 87" aria-hidden="true">${A.tile({motif:i,ink:1,turn:0,mark:''},A.ref,'tool'+i)}</svg>${n}</button>`).join('')}</div><p class="grouplabel">配墨 · ${A.inks[t.ink].name}</p><div class="swatches">${A.inks.map((p,i)=>`<button data-ink="${i}" aria-label="${p.name}" title="${p.name}" aria-pressed="${t.ink===i}" style="--sw:${p.bg};--sw2:${p.fg}"></button>`).join('')}</div><div class="fields"><div><p class="grouplabel">朝向</p><button id="rotate">↻ &nbsp;${t.turn*120}°</button></div><label for="mark">格内标记<input id="mark" maxlength="8" placeholder="可选" value="${A.esc(t.mark)}"></label></div><div class="projectRow"><label class="projectLabel" for="project">工程名称<input id="project" maxlength="45" value="${A.esc(data.name)}"></label><button id="undo" ${history.length?'':'disabled'}>撤销</button></div>`;
    $('rotate').onclick=()=>change(()=>{t.turn=(t.turn+1)%3;});
    $('undo').onclick=()=>{if(history.length){data=decode(history.pop());persist();draw();}};
    for(const [id,obj,key] of [['mark',t,'mark'],['project',data,'name']]){
      const input=$(id);
      let before=null;
      input.onfocus=()=>{before=JSON.stringify(data);};
      input.oninput=()=>{
        const val=key==='name'?(input.value.trim()||data.name):input.value;
        if(val===obj[key])return;
        if(before!==null){history.push(before);if(history.length>50)history.shift();before=null;}
        obj[key]=val;persist();showBoard();showNet();$('undo').disabled=false;
      };
      input.onblur=()=>{input.value=obj[key];};
    }
  }
  function showNet(){
    $('proof').innerHTML=['F','R'].map((s,i)=>`<div class="netrow"><span>${i?'反面':'正面'}<br>${s}</span><svg xmlns="http://www.w3.org/2000/svg" viewBox="-1 -1 222 36.7" aria-label="纸带${i?'反':'正'}面">${A.strip(data,s,'net'+s,showIds)}</svg></div>`).join('');
  }
  function draw(){showBoard();showControls();showNet();}
  function selectSlot(el){
    if(!el||mode!=='edit')return;
    slot=Number(el.dataset.slot);draw();
    document.querySelector(`[data-slot="${slot}"]`)?.focus({preventScroll:true});
  }
  $('artboard').onclick=e=>selectSlot(e.target.closest('[data-slot]'));
  $('artboard').onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();selectSlot(e.target.closest('[data-slot]'));}};
  $('controls').addEventListener('click',e=>{
    const b=e.target.closest('[data-motif],[data-ink]');if(!b)return;
    const prop=b.hasAttribute('data-motif')?'motif':'ink',v=Number(b.dataset[prop]);
    if(data.faces[face][slot][prop]!==v)change(()=>{data.faces[face][slot][prop]=v;});
  });
  $('faces').onclick=e=>{const b=e.target.closest('[data-face]');if(b){face=Number(b.dataset.face);slot=0;mode='edit';draw();}};
  $('editMode').onclick=()=>{mode='edit';draw();};$('flexMode').onclick=()=>{mode='flex';status('');draw();};
  $('ids').onchange=()=>{showIds=$('ids').checked;showNet();};
  $('open').onclick=()=>$('file').click();
  $('file').onchange=async()=>{
    const file=$('file').files[0];if(!file)return;
    try{
      if(file.size>80000)throw Error('文件超过 80 KB');
      const fresh=decode(await file.text());
      record();data=fresh;face=slot=top=0;back=1;mode='edit';persist();draw();status('已打开工程“'+data.name+'”，共三面十八格。');
    }catch(e){status('未能打开工程：'+e.message+'。当前图样已保留。');}
    $('file').value='';
  };
  $('save').onclick=()=>{download(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}),basename()+'.fold.json');status('已导出可重新编辑的图样工程。');};
  $('download').onclick=()=>{download(new Blob([A.sheet(data,showIds)],{type:'image/svg+xml;charset=utf-8'}),basename()+'-A4.svg');status('已导出 A4 横向纸模。打开 SVG，以 100% 原尺寸单面打印；图内含折制说明。');};
  draw();
})();

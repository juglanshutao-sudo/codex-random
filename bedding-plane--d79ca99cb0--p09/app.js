'use strict';
(() => {
  const E=Bedding, $=id=>document.getElementById(id);
  const storeKey='fieldwork.bedding-plane.v1';
  let state=E.create(), tool='probe', cell=15, cached, cachedSeed;
  let storageNote='Survey saved locally';
  try {
    const saved=localStorage.getItem(storeKey);
    if (saved) {
      state=E.restore(saved);
      // A replayed cut may have removed the opening cursor's section.
      // Choose an actionable position using only the same public preview as the player.
      if (!state.ending && !state.parts.some(part=>E.inside(part,cell))) {
        for (const mode of ['probe','vertical','horizontal']) {
          const point=Array.from({length:36},(_,i)=>i).find(i=>!E.preview(state,mode,i).error);
          if (point!==undefined) {tool=mode;cell=point;break;}
        }
      }
    }
  } catch {storageNote='Previous journal unreadable · fresh survey opened';}
  const surface=$('surface'), context=surface.getContext('2d');
  const buttons=[];
  function persist() {
    try {localStorage.setItem(storeKey,E.save(state));storageNote='Survey saved locally';}
    catch {storageNote='Storage unavailable · current tab only';}
  }
  const canvasScale=900, step=canvasScale/6;
  function paint() {
    const c=context, size=canvasScale;
    if (!cached || cachedSeed!==state.seed) {
      cached=document.createElement('canvas');cached.width=size;cached.height=size;cachedSeed=state.seed;
      Art.stone(cached.getContext('2d'),size,state.seed);
    }
    surface.width=size; surface.height=size;
    c.drawImage(cached,0,0);
    const rect=(p)=>[p.x*step,p.y*step,p.w*step,p.h*step];
    for(let i=0;i<36;i++){
      const x=(i%6)*step, y=Math.floor(i/6)*step;
      if(!state.parts.some(p=>E.inside(p,i))){c.fillStyle='rgba(21,29,21,.30)';c.fillRect(x,y,step,step);}
      c.strokeStyle='rgba(240,231,195,.21)';c.lineWidth=1.4;c.strokeRect(x+.7,y+.7,step-1.4,step-1.4);
    }
    if(!state.ending){
      const p=E.preview(state,tool,cell);
      if(tool==='probe' && p.rect){
        c.fillStyle='rgba(255,217,124,.085)';
        const xx=Math.max(p.rect.x,cell%6-1), yy=Math.max(p.rect.y,Math.floor(cell/6)-1);
        const ww=Math.min(p.rect.x+p.rect.w,cell%6+2)-xx,hh=Math.min(p.rect.y+p.rect.h,Math.floor(cell/6)+2)-yy;
        c.fillRect(xx*step,yy*step,ww*step,hh*step);
        c.strokeStyle='#dbb976';c.lineWidth=2;c.setLineDash([11,8]);
        c.strokeRect(xx*step+2,yy*step+2,ww*step-4,hh*step-4);c.setLineDash([]);
      }
    }
    for(let i=0;i<36;i++){
      if(!state.ending && !state.seen.includes(i)) continue;
      const x=(i%6+.5)*step,y=(Math.floor(i/6)+.5)*step, id=E.owner(state,i);
      if(id<0){
        if(state.seen.includes(i)){c.fillStyle='#c3c4ac';c.beginPath();c.arc(x,y,3.7,0,Math.PI*2);c.fill();}
        continue;
      }
      const ink=state.status[id]==='broken'?'#f5a083':state.status[id]==='lifted'?'#d0dcac':'#ecd3a2';
      if(state.groups[id][0]===i){
        Art.fossil(c,id,x,y,step*.83,ink,'#696553');
      } else {
        c.strokeStyle=ink;c.lineWidth=2;c.beginPath();c.arc(x,y,step*.16,0,Math.PI*2);c.stroke();
        c.fillStyle=ink;c.textAlign='center';c.textBaseline='middle';c.font='bold '+Math.round(step*.17)+'px monospace';c.fillText('TAF'[id],x,y+1);
      }
    }
    for(const seam of state.seams){
      const v=seam.mode==='vertical',r=seam.rect;
      const start=(v?r.y:r.x)*step,end=(v?r.y+r.h:r.x+r.w)*step;
      const jitter=E.rng('seam'+state.seed+seam.edge+seam.mode);
      c.beginPath();
      for(let n=start;n<=end;n+=5){
        const off=seam.edge*step+(jitter()-.5)*7;
        const [sx,sy]=v?[off,n]:[n,off];
        if(n===start)c.moveTo(sx,sy);else c.lineTo(sx,sy);
      }
      c.strokeStyle='#1c201b';c.lineWidth=8;c.stroke();c.strokeStyle='#baae8d';c.lineWidth=2.3;c.stroke();
    }
    // Retained sections have a light outline.
    if(state.moves.some(m=>m.mode!=='probe')) for(const p of state.parts){
      c.strokeStyle='#ddd5b6';c.lineWidth=4;c.strokeRect(...rect(p));
    }
    if(!state.ending){
      const p=E.preview(state,tool,cell), x=cell%6*step, y=Math.floor(cell/6)*step;
      c.strokeStyle='#ffd28b';c.lineWidth=4;
      if(tool==='probe'||p.error) {
        const n=step*.17;
        for(const [xx,yy,sx,sy] of [[x+5,y+5,1,1],[x+step-5,y+5,-1,1],[x+5,y+step-5,1,-1],[x+step-5,y+step-5,-1,-1]]){
          c.beginPath();c.moveTo(xx+sx*n,yy);c.lineTo(xx,yy);c.lineTo(xx,yy+sy*n);c.stroke();
        }
        if(tool==='probe'){c.beginPath();c.arc(x+step/2,y+step/2,step*.31,0,Math.PI*2);c.lineWidth=1.8;c.stroke();}
      } else {
        const v=tool==='vertical',r=p.rect;
        const a=v?[p.edge*step,r.y*step]:[r.x*step,p.edge*step];
        const b=v?[p.edge*step,(r.y+r.h)*step]:[(r.x+r.w)*step,p.edge*step];
        c.beginPath();c.moveTo(...a);c.lineTo(...b);c.strokeStyle='#222b22';c.lineWidth=8;c.stroke();
        c.setLineDash([15,8]);c.strokeStyle=p.risk.length?'#f69a78':'#ffd28b';c.lineWidth=5;c.stroke();
        c.setLineDash([]);
      }
    }
  }
  function drawWitness(canvas, map, rect, example, edge) {
    const unit=34, inset=5;
    canvas.width=unit*6+inset*2;canvas.height=canvas.width;
    const c=canvas.getContext('2d');
    c.fillStyle='#e4dfd0';c.fillRect(0,0,canvas.width,canvas.height);c.translate(inset,inset);
    const stamps=new Map();
    for(const {id,cells} of example.witness) for(const i of cells)stamps.set(i,id);
    for(let i=0;i<36;i++){
      const x=i%6*unit,y=Math.floor(i/6)*unit;
      if(!E.inside(rect,i))continue;
      c.fillStyle='#f7f4e9';c.fillRect(x+1,y+1,unit-2,unit-2);
      const id=stamps.get(i);
      if(id===undefined){
        if(map[i]===-1){c.fillStyle='#878b7b';c.fillRect(x+16,y+16,3,3);}
        continue;
      }
      const known=map[i]===id, ink=['#615037','#495c59','#566044'][id];
      c.fillStyle=ink;c.strokeStyle=ink;c.lineWidth=2;
      c.setLineDash(known?[]:[3,3]);
      if(known)c.fillRect(x+3,y+3,unit-6,unit-6);
      else c.strokeRect(x+4,y+4,unit-8,unit-8);
      c.setLineDash([]);c.fillStyle=known?'#fff9e9':ink;
      c.font='bold 18px monospace';c.textAlign='center';c.textBaseline='middle';
      c.fillText('TAF'[id],x+unit/2,y+unit/2+1);
    }
    const v=tool==='vertical',pos=edge*unit;
    c.strokeStyle='#a84f2c';c.lineWidth=4;c.beginPath();
    c.moveTo(v?pos:rect.x*unit,v?rect.y*unit:pos);
    c.lineTo(v?pos:(rect.x+rect.w)*unit,v?(rect.y+rect.h)*unit:pos);c.stroke();
  }
  function renderStudy() {
    const drawer=$('cut-study'), p=E.preview(state,tool,cell);
    drawer.hidden=tool==='probe' || !!p.error;
    if(drawer.hidden || !drawer.open)return;
    const {map,activeIds}=E.evidenceForSection(state,p.rect);
    const {total,outcomes}=CutStudy.study(map,p.rect,activeIds,tool,p.edge,E.solution);
    const best=outcomes[0],worst=outcomes.at(-1),mixed=outcomes.length>1;
    const range=best.broken===worst.broken?String(best.broken):best.broken+'–'+worst.broken;
    $('study-head').textContent=range+' possible fracture'+(range==='1'?'':'s');
    $('study-intro').textContent=total.toLocaleString('en-US')+' compatible layout'+(total===1?'':'s')+' in this section. '+
      (mixed?'Examples show the best and worst outcomes.':'Every layout yields the same outcome.');
    const examples=mixed?[best,worst]:[best];
    $('witnesses').replaceChildren(...examples.map((example,index)=>{
      const figure=document.createElement('figure'),title=document.createElement('b');
      title.textContent=mixed?(index===0?'Best case':'Worst case'):'One possible layout';
      const drawing=document.createElement('canvas');
      drawing.setAttribute('role','img');
      drawing.setAttribute('aria-label',example.witness.map(g=>E.names[g.id]+' '+g.cells.map(E.coord).join(' ')).join('. '));
      drawWitness(drawing,map,p.rect,example,p.edge);
      const caption=document.createElement('figcaption');
      caption.textContent=example.broken+' fractured · '+example.lifted+' lifted';
      figure.append(title,drawing,caption);return figure;
    }));
  }
  function render() {
    const lifted=state.status.filter(x=>x==='lifted').length;
    $('budget').textContent=state.budget;
    $('ticks').replaceChildren(...Array.from({length:7},(_,i)=>{const node=document.createElement('i');if(i>=state.budget)node.className='spent';return node;}));
    $('seed-tag').textContent=state.seed;
    $('plate-name').textContent=state.seed==='MARL-01'?'Marlstone slab':'Survey slab';
    $('yield').textContent=lifted+' / 3 intact';
    $('tools').hidden=!!state.ending;$('end').hidden=!state.ending;
    $('saved').textContent=storageNote;
    $('last').textContent=state.log.at(-1)||'Three exposed impressions mark the slab. Try a probe at D3 to read the surrounding rock.';
    const tray=$('specimens');tray.replaceChildren();
    E.names.forEach((name,id)=>{
      const r=document.createElement('div');r.className='spec';
      const img=document.createElement('canvas');img.setAttribute('aria-hidden','true');Art.icon(img,id);
      const label=document.createElement('b');label.textContent=name;
      const badge=document.createElement('small');badge.className=state.status[id];badge.textContent={buried:'IN SITU',lifted:'LIFTED',broken:'FRACTURED'}[state.status[id]];
      r.append(img,label,badge);tray.append(r);
    });
    buttons.forEach((b,i)=>{
      const id=E.owner(state,i);
      const info=(state.seen.includes(i)||state.ending)?(id===-1?'clear matrix':E.names[id]):'unmapped';
      b.setAttribute('aria-label',E.coord(i)+', '+info);
      b.setAttribute('aria-pressed',String(i===cell));b.tabIndex=i===cell?0:-1;
    });
    document.querySelectorAll('[data-tool]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.tool===tool)));
    if(state.ending){
      $('end-title').textContent=state.ending==='complete'?'Collection complete.':'Survey closed.';
      const broken=state.status.filter(x=>x==='broken').length, buried=3-lifted-broken;
      $('summary').textContent=lifted+' intact, '+broken+' fractured, '+buried+' left in rock. '+(state.ending==='complete'?'All specimens recovered with '+state.budget+' shifts left.':(buried?'Too few shifts remain for another cut.':'The cut faces reveal the original traces.'));
    } else {
      const p=E.preview(state,tool,cell), probe=tool==='probe',v=tool==='vertical';
      $('selection').textContent=probe?'Probe window · '+E.coord(cell):(v?'Vertical':'Horizontal')+' cut · '+(p.label||E.coord(cell));
      $('forecast').textContent=p.error|| (probe?'Map '+p.area.length+' new cells inside the outlined window.':
        p.risk.length?'Known fracture risk: '+p.risk.join(' + ')+'. This cut is permanent.':
        p.unknown?p.unknown+' seam interval'+(p.unknown===1?'':'s')+' still lack'+(p.unknown===1?'s':'')+' direct sampling.':'Surveyed clear. No intact fossil crosses this guide.');
      $('act').disabled=!!p.error;
      $('act').replaceChildren(document.createTextNode(probe?'Probe '+E.coord(cell):'Cut '+(p.label||'slab')));
      const cost=document.createElement('span');cost.textContent=probe?'−1 shift':'−2 shifts';$('act').append(cost);
    }
    renderStudy();paint();
  }
  function commit() {
    if(state.ending)return;
    const msg=E.apply(state,tool,cell);
    if(msg){$('last').textContent=msg;return;}
    if(!state.ending && !state.parts.some(p=>E.inside(p,cell)))cell=state.parts[0].y*6+state.parts[0].x;
    persist();render();
    if(state.ending)$('retry').focus();
  }
  function fresh(code) {state=E.create(code);tool='probe';cell=15;persist();render();}
  for(let i=0;i<36;i++){
    const b=document.createElement('button');b.type='button';
    b.addEventListener('click',()=>{cell=i;render();});
    b.addEventListener('keydown',event=>{
      const {key}=event;
      if(key==='Enter'){event.preventDefault();commit();return;}
      if(['1','2','3'].includes(key) && !state.ending){event.preventDefault();tool=['probe','vertical','horizontal'][Number(key)-1];render();return;}
      const delta={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[key];
      if(!delta)return;event.preventDefault();
      const x=Math.max(0,Math.min(5,cell%6+delta[0])),y=Math.max(0,Math.min(5,Math.floor(cell/6)+delta[1]));
      cell=y*6+x;render();buttons[cell].focus();
    });
    buttons.push(b);$('cells').append(b);
  }
  document.querySelectorAll('[data-tool]').forEach(b=>b.addEventListener('click',()=>{tool=b.dataset.tool;render();}));
  $('act').addEventListener('click',commit);
  $('cut-study').addEventListener('toggle',renderStudy);
  $('guide-open').onclick=()=>$('guide').showModal();
  $('change').onclick=()=>{$('seed-input').value=state.seed;$('new-slab').showModal();$('seed-input').focus();$('seed-input').select();};
  $('shuffle').onclick=()=>{const r=new Uint32Array(1);crypto.getRandomValues(r);$('seed-input').value='BED-'+r[0].toString(36).toUpperCase();};
  $('seed-form').onsubmit=e=>{e.preventDefault();if(!$('seed-form').reportValidity())return;fresh($('seed-input').value);$('new-slab').close();};
  document.querySelectorAll('.close').forEach(b=>b.onclick=()=>b.closest('dialog').close());
  $('retry').onclick=()=>{fresh(state.seed);buttons[cell].focus();};
  render();
})();

(() => {
  const F=FaultGarden, $=id=>document.getElementById(id);
  const storeKey='fault-garden-session-v1', levels=F.levels;
  const letter=i=>String.fromCharCode(65+i), format=n=>String(n).padStart(2,'0');
  const blank=()=>levels.map(()=>[]);
  function validPath(level,input) {
    if(!Array.isArray(input) || input.length>level.shots) return [];
    try {
      if(input.some(a=>!Array.isArray(a)||a.length!==2))return [];
      F.play(level,input);
      return input;
    } catch {return [];}
  }
  let index=0, paths=blank(), best=blank(), drafts=levels.map(()=>null), saveError=false;
  function loadSession(){
    let raw;
    try { raw=localStorage.getItem(storeKey); } catch { saveError=true;return; }
    let session;
    try { session=JSON.parse(raw); } catch { return; }
    if(session?.v!==1 && session?.v!==2)return;
    if(Number.isInteger(session.index)&&levels[session.index])index=session.index;
    paths=levels.map((l,i)=>validPath(l,session.paths?.[i]));
    best=levels.map((l,i)=>{
      const p=validPath(l,session.best?.[i]);
      return F.status(l,F.play(l,p))==='won'?p:[];
    });
    if(session.v===2)drafts=levels.map((l,i)=>{
      const action=session.drafts?.[i];
      if(F.status(l,F.play(l,paths[i]))!=='playing' || !Array.isArray(action) || action.length!==2)return null;
      const [w,d]=action;
      return Number.isInteger(w)&&l.wells[w]&&Number.isInteger(d)&&F.vectors[d]?[w,d]:null;
    });
  }
  loadSession();
  let playback=null, clock=0, animated=false;
  const level=()=>levels[index], path=()=>paths[index];
  const state=()=>F.play(level(),path());
  const selection=()=>drafts[index] || path().at(-1) || [0,0];
  function save() {
    try {localStorage.setItem(storeKey,JSON.stringify({v:2,index,paths,best,drafts})); saveError=false;}
    catch {saveError=true;}
  }
  function changeLevel(i) {
    cancelReplay();index=i;animated=false;save();render();
  }
  function previewAction(w,d) {
    if(playback||F.status(level(),state())!=='playing')return;
    drafts[index]=[w,d];animated=false;save();render();
  }
  function chooseWell(i) {previewAction(i,selection()[1]);}
  function chooseDirection(d) {previewAction(selection()[0],d);}
  function cancelReplay(){clearTimeout(clock);playback=null;}
  function restart(){cancelReplay();paths[index]=[];drafts[index]=null;animated=false;save();render();}
  function perform() {
    if(playback)return;
    const l=level(), s=state(), result=F.status(l,s);
    if(result==='won'){
      if(index===levels.length-1)openAtlas();
      else changeLevel(index+1);
      return;
    }
    if(result!=='playing'){restart();return;}
    const [well,dir]=selection();
    const next=F.cast(l,s,well,dir).state;
    path().push([well,dir]);drafts[index]=null;animated=true;
    if(F.status(l,next)==='won' && (!best[index].length || path().length<best[index].length))best[index]=path().map(a=>a.slice());
    save();render();
  }
  function undo(count=1){
    if(!path().length||playback)return;
    drafts[index]=path().splice(-count)[0];animated=false;save();render();
  }
  function replay(){
    if(playback){cancelReplay();animated=false;render();return;}
    if(!path().length)return;
    playback={step:0};
    function frame(){
      if(!playback)return;
      animated=true;render();
      if(playback.step>=path().length){clock=setTimeout(()=>{cancelReplay();animated=false;render();},1050);return;}
      clock=setTimeout(()=>{if(playback) {playback.step++;frame();}},playback.step===0?450:1050);
    }
    frame();
  }
  function render(){
    const focus=document.activeElement?.id;
    const l=level(), steps=playback?path().slice(0,playback.step):path(), s=F.play(l,steps);
    const result=F.status(l,s), ended=result!=='playing', preview=(!!drafts[index]||!steps.length)&&!ended&&!playback;
    const last=steps.at(-1), [well,dir]=selection();
    const [markWell, markDir]=playback ? (last || path()[0]) : [well,dir];
    const visibleCast=preview?F.cast(l,s,well,dir):last?F.cast(l,F.play(l,steps.slice(0,-1)),...last):null;
    const trace=visibleCast?.trace || [];
    $('previous').textContent=preview && last ? `上次释放　${letter(last[0])} 井 · ${F.names[last[1]]}` : '';
    $('previous').hidden=!$('previous').textContent;
    $('plotNumber').textContent='地块 '+format(index+1)+' / '+format(levels.length);
    $('title').textContent=l.title;$('mission').textContent=l.hint;
    $('map').innerHTML=Terrain.draw(l,index,s,markWell,trace,visibleCast?.endpoints || [],preview,animated);
    $('buds').textContent=F.count(s.awake)+' / '+l.buds.length;
    $('preserves').textContent=s.damage?'受损':'完好';
    $('shots').textContent=(l.shots-s.used)+' / '+l.shots;
    const disabled=ended||playback?'disabled':'';
    $('wells').innerHTML=l.wells.map((_,i)=>`<button id="well-${i}" data-well="${i}" aria-pressed="${i===markWell}" ${disabled}>${letter(i)} 井</button>`).join('');
    const arrows=['→','↘','↙','←','↖','↗'];
    $('directions').innerHTML=[4,5,0,3,2,1].map(d=>`<button id="dir-${d}" data-dir="${d}" aria-pressed="${d===markDir}" ${disabled}><span class="dir-icon" aria-hidden="true">${arrows[d]}</span>${F.names[d]}</button>`).join('');
    let action='释放裂隙',msg;
    if(playback){action='正在回放';msg=`回放第 ${playback.step} / ${path().length} 次释放`;}
    else if(result==='won'){action=index===levels.length-1?'查看地块记录':'下一地块';msg='地块已复苏。全部晶芽已醒，保护林完好。';}
    else if(result==='damage'){action='重新挑战';msg='裂隙触及保护林。撤销本次释放，可以保留之前的进度。';}
    else if(result==='spent'){action='重新挑战';msg='次数用尽，仍有晶芽沉睡。撤销一步，试试另一条路线。';}
    else if(preview){msg=trace.length?`虚线预判 · ${letter(well)} 井向${F.names[dir]}释放，圆环标出终点。`:'该方向朝向地块外，释放将消耗一次机会。';}
    else {const previous=F.play(l,steps.slice(0,-1));msg=`实线轨迹 · ${letter(last[0])} 井向${F.names[last[1]]}唤醒 ${F.count(s.awake)-F.count(previous.awake)} 簇${s.open!==previous.open?'，页岩已松动':''}。选择方向可预判下一次。`;}
    $('fire').innerHTML=action+' <span aria-hidden="true">→</span>';$('fire').disabled=!!playback;
    $('message').textContent=msg+(saveError?' 当前浏览器无法保存。':'');
    $('hint').disabled=result==='won'||!!playback;
    $('undo').disabled=!path().length||!!playback;
    $('replay').disabled=!path().length;$('replay').textContent=playback?'■ 停止':'▷ 回放';
    $('restart').disabled=!path().length||!!playback;
    const kinds=['well','bud','reserve','fork','turn','gate','rock'];
    $('legend').innerHTML=kinds.filter(kind=>[...l.map.values()].some(c=>c.kind===kind)).map(kind=>`<span>${Terrain.icon(kind)}${Terrain.descriptions[kind]}</span>`).join('');
    if(focus && $(focus) && !$(focus).disabled && document.activeElement===document.body)$(focus).focus({preventScroll:true});
  }
  function showDialog(title,body){
    $('dialogTitle').textContent=title;$('dialogBody').innerHTML=body;
    if(!$('dialog').open)$('dialog').showModal();
  }
  function openAtlas(){
    showDialog('地块目录',levels.map((l,i)=>`<button class="level-link" data-level="${i}" aria-current="${index===i}"><strong>${format(i+1)}　${l.title}</strong><small>${best[i].length?'已复苏 · '+best[i].length+' 次':paths[i].length?'进行中':l.shots+' 次释放'}</small></button>`).join(''));
  }
  function hint() {
    const tip=F.advise(level(),path());
    if(tip.kind==='move'){
      const target=`${letter(tip.well)} 井 · ${F.names[tip.direction]}`;
      const effects=[];
      if(tip.buds)effects.push(`唤醒 ${tip.buds} 簇晶芽`);
      if(tip.gates)effects.push(`松动 ${tip.gates} 块页岩`);
      const detail=effects.length?effects.join('，'):'通过这条路线继续勘探';
      showDialog('一步提示',`<h3 class="advice">${target}</h3><p>这一步可以${detail}，并保留在剩余次数内完成本关的路线。</p><button id="applyTip" class="tip-action">在图上预判</button>`);
      $('applyTip').onclick=()=>{$('dialog').close();previewAction(tip.well,tip.direction);$('fire').focus({preventScroll:true});};
    }else if(tip.kind==='rewind'){
      const n=tip.count;
      showDialog('找回可解局面',`<h3 class="advice">撤销 ${n} 次释放</h3><p>按照当前记录，剩余次数无法唤醒全部晶芽并保全林地。最近的可解局面在 ${n} 步前。</p><button id="rewindTip" class="tip-action">撤销 ${n} 次并返回</button>`);
      $('rewindTip').onclick=()=>{$('dialog').close();undo(n);$('hint').focus({preventScroll:true});};
    }
  }
  function guide(){
    showDialog('玩法图鉴','<p>在次数用尽前，用裂隙唤醒所有紫色晶芽。裂隙触及任何保护林，本关即告失败。</p><p>选择震井和六个方向之一，虚线将显示整次传播路径。点击「释放裂隙」确认，晶芽会记录此前所有释放的结果。</p><p>分流石把裂隙向左右各偏转 60°。箭纹石按刻印方向传递。岩障截停裂隙，页岩吸收整次释放后松动，下次可穿过。</p><p>随时撤销一步或回放已走的路线。点击「提示」可查阅当前一步，或找回最近的可解局面。浏览器会在本机保存各关进度。</p>');
  }
  $('wells').onclick=e=>{const b=e.target.closest('[data-well]');if(b)chooseWell(+b.dataset.well);};
  $('directions').onclick=e=>{const b=e.target.closest('[data-dir]');if(b)chooseDirection(+b.dataset.dir);};
  $('map').onclick=e=>{const b=e.target.closest('[data-mapwell]');if(b)chooseWell(+b.dataset.mapwell);};
  $('map').onkeydown=e=>{if(e.key==='Enter'||e.key===' '){const b=e.target.closest('[data-mapwell]');if(b){e.preventDefault();const n=+b.dataset.mapwell;chooseWell(n);$('well-'+n)?.focus();}}};
  $('dialogBody').onclick=e=>{const b=e.target.closest('[data-level]');if(b){$('dialog').close();changeLevel(+b.dataset.level);}};
  $('guide').onclick=guide;$('atlas').onclick=openAtlas;$('closeDialog').onclick=()=>$('dialog').close();
  $('hint').onclick=hint;$('undo').onclick=()=>undo();$('restart').onclick=restart;$('replay').onclick=replay;$('fire').onclick=perform;
  render();
})();

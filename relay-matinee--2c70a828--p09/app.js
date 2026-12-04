'use strict';
const {stages,blank,inspect,plates,cueSheet}=Matinee;
const $=id=>document.getElementById(id);
const arrows={U:'↑',R:'→',D:'↓',L:'←',W:'·'};
const storeKey='relay-matinee.1';
let sessions={}, best={}, state=blank(0), cursor=null, timer=null, message='', storageIssue='';
const selectedKey=storeKey+'.selected';
const sessionKey=id=>storeKey+'.session.'+id;
const winKey=(id,beats)=>storeKey+'.win.'+id+'.'+beats;
// Keep a failed write usable in this tab. A later edit may retry that key.
const unsaved=new Map();
function readItem(key){
  return unsaved.get(key)??localStorage.getItem(key);
}
function writeItem(key,value){
  try{localStorage.setItem(key,value);unsaved.delete(key);}
  catch{
    unsaved.set(key,value);
    storageIssue='浏览器未允许本机保存，请导出胶片保留进度。';
  }
}

function restoreFilm(id,decode,bestOnly=false){
  try{
    const film=decode();
    if(film==null)return;
    const {won}=inspect(film);
    if(film.stage!==id || (bestOnly && !won))throw Error();
    return film;
  }catch{storageIssue='第 '+(id+1)+' 卷有一条存档未能载入，可导入之前导出的胶片。';}
}
function storedFilm(id,key,bestOnly=false){
  const raw=readItem(key);
  if(raw!==null)return restoreFilm(id,()=>JSON.parse(raw),bestOnly);
}
function refreshBest({id,limit}){
  // Distinct lengths cannot overwrite each other, even if two tabs finish together.
  const ceiling=best[id]?.live.length??limit+1;
  for(let beats=1;beats<ceiling;beats++){
    const win=storedFilm(id,winKey(id,beats),true);
    if(win && win.live.length===beats){
      best[id]=win;
      break;
    }
  }
}
function refreshReels(){
  for(const stage of stages){
    const entry=storedFilm(stage.id,sessionKey(stage.id));
    if(entry)sessions[stage.id]=entry;
    refreshBest(stage);
  }
}
function load(){
  let selected=0;
  try{
    // Unedited reels can still come from the original all-reels save.
    const saved=JSON.parse(localStorage.getItem(storeKey));
    if(saved){
      if(saved.v!==1)throw Error();
      for(const {id} of stages){
        const entry=restoreFilm(id,()=>saved.sessions?.[id]);
        if(entry)sessions[id]=entry;
        const win=restoreFilm(id,()=>saved.best?.[id],true);
        if(win)best[id]=win;
      }
      selected=saved.stage;
    }
  }catch{storageIssue='本机存档无法读取，可载入之前导出的胶片。';}
  try{
    const last=localStorage.getItem(selectedKey);
    if(last!==null)selected=Number(last);
    refreshReels();
  }catch{storageIssue='本机存档无法读取，可载入之前导出的胶片。';}
  state=sessions[selected]??blank(stages[selected]?.id??0);
}
function save(){
  const id=state.stage;
  sessions[id]=state;
  const {stage,won}=inspect(state);
  const improved=won && (!best[id]||state.live.length<best[id].live.length);
  if(improved)best[id]=state;
  writeItem(sessionKey(id),JSON.stringify(state));
  if(best[id]){
    const key=winKey(id,best[id].live.length);
    if(improved || unsaved.has(key))writeItem(key,JSON.stringify(best[id]));
  }
  if(won){
    try{refreshBest(stage);}
    catch{storageIssue='本机存档无法读取，可载入之前导出的胶片。';}
  }
  writeItem(selectedKey,String(id));
}
function halt(){clearInterval(timer);timer=null;}
function leaveReplay(){halt();cursor=null;}
function commit(next,info=''){
  inspect(next); leaveReplay(); state=next; message=info; save(); render();
}
function tell(info){message=info;render();}
function changeStage(id){
  try{refreshReels();}
  catch{storageIssue='本机存档无法读取，可载入之前导出的胶片。';}
  writeItem(selectedKey,String(id));
  leaveReplay();state=sessions[id]??blank(id);message='';render();
}
function act(cmd){
  const {stage,won,echo,route}=inspect(state);
  const field=state.phase==='record'?'record':'live', seq=state[field];
  if(cursor!==null||won||seq.length>=stage.limit)return;
  const next={...state,[field]:seq+cmd};
  const after=inspect(next);
  const oldPos=(field==='record'?echo:route).at(-1), newPos=(field==='record'?after.echo:after.route).at(-1);
  commit(next,cmd!=='W'&&oldPos===newPos?'这一步被挡住，仍走过了一拍。':'');
}
function rewind(){
  if(cursor!==null)return;
  const field=state.phase==='record'?'record':'live';
  if(state[field].length)commit({...state,[field]:state[field].slice(0,-1)});
  else if(state.phase==='live')commit({...state,phase:'record'},'胶片已开封，可以继续修改走位。');
}
function getView(){
  const data=inspect(state), recorded=state.phase==='record', sequence=recorded?state.record:state.live;
  const t=cursor??sequence.length;
  const g=recorded?data.echo[t]:data.echo[Math.min(t,data.echo.length-1)];
  const p=recorded?-1:data.route[t];
  return {...data,recorded,sequence,t,g,p,doors:plates(data.stage,p,g)};
}
function mapArt(v){
  const {stage:s,recorded,t,g,p,doors}=v;
  const scale=44, margin=12;
  let art='<defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse"><path d="M0 6L6 0" stroke="#52705b" stroke-width=".65" opacity=".36"/></pattern><pattern id="mesh" width="8" height="8" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r=".75" fill="#8ca98c" opacity=".4"/></pattern></defs>';
  function center(i){return [margin+(i%s.width+.5)*scale,margin+(Math.floor(i/s.width)+.5)*scale];}
  let doorLabels='';
  for(let i=0;i<s.cells.length;i++){
    const tile=s.cells[i], [cx,cy]=center(i),x=cx-22,y=cy-22;
    if(tile==='#'){
      art+='<rect x="'+x+'" y="'+y+'" width="44" height="44" fill="url(#mesh)"/>';
      // Etch a low-relief surface along solid edges adjoining open floor.
      for (const [n,path] of [[i-1,'M2 2v40h9V2z'],[i+1,'M42 2v40H31V2z'],[i-s.width,'M2 2h40v9H2z'],[i+s.width,'M2 42h40V31H2z']]){
        if(s.cells[n]&&s.cells[n]!=='#')art+='<path transform="translate('+x+' '+y+')" d="'+path+'" fill="url(#hatch)" stroke="#71856d" stroke-width=".55"/>';
      }
      continue;
    }
    const label={S:'起点',E:'出口',a:'触点 A',b:'触点 B',A:'门 A',B:'门 B','.':'通道'}[tile];
    art+='<g transform="translate('+cx+' '+cy+')"><title>'+label+'</title><rect x="-22" y="-22" width="44" height="44" rx="2" fill="#3b5143" stroke="#728570" stroke-width="1.3"/>';
    art+='<path d="M-18-13v-5h5M13 18h5v-5" fill="none" stroke="#728b72" stroke-width="1"/>';
    if(tile==='S')art+='<path d="M-11 12V-9l12-4 11 4v21z" fill="none" stroke="#b1c4aa" stroke-dasharray="2 3"/>';
    if(tile==='E')art+='<rect x="-15" y="-14" width="30" height="26" rx="2" fill="#cfddbb"/><path d="M-11-9h22V6h-22zM0 7v6m-8 2H8" fill="none" stroke="#304b3e" stroke-width="2.5"/>';
    if(tile==='a'||tile==='b'){
      const b=tile==='b', color=b?'#a5c9ec':'#ebac76';
      art+='<rect x="-16" y="-16" width="32" height="32" rx="'+(b?15:6)+'" stroke="'+color+'" stroke-width="2.3" fill="#26392e"/><text y="6" text-anchor="middle" font-family="monospace" font-weight="bold" font-size="18" fill="'+color+'">'+tile.toUpperCase()+'</text>';
    }
    if(tile==='A'||tile==='B'){
      const c=tile==='A'?'#ebac76':'#a5c9ec', open=doors[tile];
      art+=open
        ? '<path d="M-16-6v-10h10M6-16h10v10M16 6v10H6M-6 16h-10V6" fill="none" stroke="'+c+'" stroke-width="2.8"/>'
        : '<rect x="-16" y="-15" width="32" height="30" rx="2" fill="#26372d" stroke="'+c+'" stroke-width="2"/><path d="M-9-13v26M0-13v26M9-13v26" stroke="'+c+'" stroke-width="2"/>';
      // Draw the letter after the actors, inside a dedicated corner tab.
      doorLabels+='<g transform="translate('+cx+' '+cy+')" pointer-events="none"><rect x="-21" y="-21" width="12" height="13" rx="2" fill="'+c+'"/><text x="-15" y="-11" text-anchor="middle" font-family="monospace" font-weight="bold" font-size="11" fill="#192a24">'+tile+'</text></g>';

    }
    art+='</g>';
  }
  function track(line,color){
    if(line.length<2)return '';
    const pts=line.map(i=>center(i).join(',')).join(' ');
    return '<polyline points="'+pts+'" fill="none" stroke="'+color+'" stroke-dasharray="2 6" stroke-linecap="round" stroke-width="2" opacity=".8"/>';
  }
  art+=track(v.echo.slice(0,t+1),'#fed573');
  if(!recorded)art+=track(v.route.slice(0,t+1),'#a2e0d4');
  if(g>=0){
    const [x,y]=center(g),offset=p===g?-7:0;
    art+='<g transform="translate('+(x+offset)+' '+(y-5)+')"><path d="M0-13 11 0 0 13-11 0z" fill="#f7cb60" stroke="#1d2e25" stroke-width="2.6"/><path d="M-4 0H4" stroke="#554a23" stroke-width="2.2"/></g>';
  }
  if(p>=0){
    const [x,y]=center(p),offset=p===g?8:0;
    art+='<g transform="translate('+(x+offset)+' '+(y+3)+')"><circle r="11" fill="#9bdfcf" stroke="#162d25" stroke-width="2.6"/><circle r="3" fill="#315247"/></g>';
  }
  $('board').setAttribute('viewBox','0 0 '+(s.width*scale+margin*2)+' '+(s.rows.length*scale+margin*2));
  $('board').setAttribute('aria-label','放映室地图，第 '+t+' 拍。下一拍 A 门'+(doors.A?'开':'关')+(s.cells.includes('B')?'，B 门'+(doors.B?'开':'关'):''));
  $('board').innerHTML=art+doorLabels;
}
function strip(seq,kind,max,t,holdUntil=0){
  const cells=Array.from({length:max},(_,i)=>{
    const held=i>=seq.length && i<holdUntil;
    const label=held?'卷尾停驻':seq[i]==='W'?'主动停拍':seq[i]?arrows[seq[i]]:'未录';
    const active=i===t-1?' sel':'';
    return '<span class="cell '+(seq[i]?'used':held?'hold':'')+active+'" title="第 '+(i+1)+' 拍 · '+label+'">'+(held?'驻':arrows[seq[i]]??'')+'</span>';
  });
  return '<div class="track '+kind+'"><b>'+(kind==='live'?'现场':'胶片')+'</b><div class="frames">'+cells.join('')+'</div></div>';
}
const actionNames={U:'向上',R:'向右',D:'向下',L:'向左',W:'停拍'};
function outcomeText(row){
  const action=actionNames[row.action];
  switch(row.result){
    case 'closed': return action+'遇到关闭的 '+row.gate+' 门，留在原格';
    case 'cross': return action+'穿过 '+row.gate+' 门';
    case 'wall': return action+'遇墙，留在原格';
    case 'wait': return '主动停拍，留在原格';
    case 'finish': return action+'抵达银幕';
    default: return action+'移动一格';
  }
}
function changesText(row){
  return row.changes.map(key=>key+' 门'+(row.after[key]?'打开':'关闭')).join('、');
}
function cueName(row){
  const change=changesText(row);
  const important=['closed','cross','finish'].includes(row.result);
  if(!change&&!important)return '';
  return '第 '+row.t+' 拍 · '+[important?outcomeText(row):'',change].filter(Boolean).join('，');
}
function gateStrip(key,rows,max,t){
  const cells=Array.from({length:max},(_,i)=>{
    const row=rows[i];
    const open=row?.before[key];
    const title=row?'第 '+row.t+' 拍起步时 '+key+' 门'+(open?'开放':'关闭'):'尚未行动';
    const content=row?(open?'开':'·'):'';
    const style=(row?(open?' available':' shut'):'')+(t===i+1?' sel':'');
    return '<span class="cell'+style+'" title="'+title+'">'+content+'</span>';
  });
  return '<div class="track gate-track"><b>'+key+' 门</b><div class="frames">'+cells.join('')+'</div></div>';
}
function showCues(rows,t){
  const row=rows[t-1];
  $('outcome').textContent=row?'第 '+t+' 拍：'+outcomeText(row)+'。':'还在起点。第一步根据起点的触点状态判定。';
  const changes=row?changesText(row):'';
  $('switches').textContent=row?(changes?'落脚后'+changes+'，从下一拍起生效。':'本拍前后，门的开合状态相同。'):'';
  const options=[new Option('起点',0)];
  for(const entry of rows){
    const label=cueName(entry);
    if(label)options.push(new Option(label,entry.t));
    else if(entry.t===t)options.push(new Option('第 '+t+' 拍 · '+outcomeText(entry),t));
  }
  $('cues').replaceChildren(...options);$('cues').value=String(t);
}
function render(){
  const v=getView(), {stage:s,recorded,t,won,sequence,doors}=v, reviewing=cursor!==null;
  const locked=reviewing||won||sequence.length>=s.limit;
  $('stage').innerHTML=stages.map(st=>'<option value="'+st.id+'">'+String(st.id+1).padStart(2,'0')+' · '+st.name+(best[st.id]?' ✓':'')+'</option>').join('');
  $('stage').value=s.id;
  $('progress').textContent=Object.keys(best).length+' / '+stages.length+' 已映';
  $('reel').textContent=s.ordinal+' · '+s.name;
  $('clock').textContent=String(t).padStart(2,'0')+' / '+s.limit+' 拍';
  $('mode').textContent=reviewing?'逐帧检查':recorded?'第一班 · 录制':'第二班 · 现场';
  $('phase-count').textContent=best[s.id]?'最佳 '+best[s.id].live.length+' 拍':'';
  $('scene').textContent=reviewing?'逐拍看机关':won?'放映成功':recorded?'留下你的走位':'借光穿过片门';
  $('objective').textContent=reviewing?'门行显示每拍起步时的状态，开表示可以进入。':won?'两班在 '+state.live.length+' 拍完成放映。可以检查双轨，或换卷再试。':recorded?s.tip:'随替身一起走向出口。触点在本拍踩下，下一步就能穿门。';
  const open=Object.keys(doors).filter(k=>doors[k]).join('、');
  $('readout').textContent=locked&&!won&&!reviewing?'本卷已满，可以撤一拍或重新安排。':open?'下一步可过 '+open+' 门。':'下一步的门都关闭。';
  if(!recorded && t>state.record.length) $('readout').textContent+=' 胶片已播完，替身停驻末格。';
  mapArt(v);
  document.querySelectorAll('[data-move]').forEach(b=>b.disabled=locked);
  $('primary').textContent=won?(s.id===stages.length-1?'重走现场':'放映下一卷 →'):recorded?'封卷，交给下一班 →':'从头重走现场';
  $('primary').disabled=reviewing||(recorded?!state.record.length:!state.live.length&&!won);
  $('undo').disabled=reviewing||(!state.record.length&&!state.live.length);
  $('reset').disabled=reviewing||!state.record.length;
  $('replay').disabled=reviewing||!sequence.length;
  $('strips').innerHTML=strip(state.record,'record',s.limit,t,recorded?0:state.live.length)+strip(state.live,'live',s.limit,recorded?0:t);
  $('cue-detail').hidden=!reviewing;
  document.querySelector('.console').classList.toggle('reviewing',reviewing);
  if(reviewing){
    const rows=cueSheet(state);
    for(const key of ['A','B']){
      if(s.cells.includes(key)) $('strips').insertAdjacentHTML('beforeend',gateStrip(key,rows,s.limit,t));
    }
    showCues(rows,t);
  }
  $('playback').hidden=!reviewing;
  $('scrub').max=sequence.length;$('scrub').value=t;$('frame').textContent=t+' / '+sequence.length;
  $('play').textContent=timer?'暂停':t===sequence.length?'从头播放':'播放';
  $('back').disabled=t===0;$('forth').disabled=t===sequence.length;
  $('notice').textContent=[message,storageIssue].filter(Boolean).join(' ');
}
function setFrame(t){halt();cursor=Math.max(0,Math.min(getView().sequence.length,t));render();}
document.querySelectorAll('[data-move]').forEach(b=>b.onclick=()=>act(b.dataset.move));
$('undo').onclick=rewind;
$('reset').onclick=()=>{
  if(confirm('重录本卷将清空本卷两条行动带。已完成的放映成绩会保留。'))commit(blank(state.stage));
};
$('primary').onclick=()=>{
  const {won}=inspect(state);
  if(won&&state.stage<stages.length-1)changeStage(state.stage+1);
  else if(state.phase==='record'&&state.record.length)commit({...state,phase:'live',live:''},'胶片已就位。现在控制圆形的现场放映员。');
  else if(state.phase==='live')commit({...state,live:''});
};
$('stage').onchange=e=>changeStage(Number(e.target.value));
$('replay').onclick=()=>setFrame(0);
$('close').onclick=()=>{leaveReplay();render();};
$('cues').onchange=e=>setFrame(Number(e.target.value));
$('back').onclick=()=>setFrame(cursor-1);$('forth').onclick=()=>setFrame(cursor+1);
$('scrub').oninput=e=>setFrame(Number(e.target.value));
$('play').onclick=()=>{
  if(timer){halt();render();return;}
  if(cursor===getView().sequence.length)cursor=0;
  timer=setInterval(()=>{cursor++;if(cursor>=getView().sequence.length)halt();render();},550);render();
};
$('export').onclick=()=>{
  const url=URL.createObjectURL(new Blob([JSON.stringify(state,null,2)],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download='relay-matinee-'+(state.stage+1)+'.json';a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);tell('已导出本卷胶片。');
};
$('import').onchange=async e=>{
  const file=e.target.files[0];if(!file)return;
  try{
    if(file.size>16000)throw Error('文件超过胶片容量');
    const parsed=JSON.parse(await file.text());inspect(parsed);
    const {version,stage,phase,record,live}=parsed;
    commit({version,stage,phase,record,live},'已载入胶片。');
  }catch{tell('载入失败。请选择本游戏导出的有效 JSON 胶片。原进度保留。');}
  finally{e.target.value='';}
};
// Direction pads map Space to a wait. Cancel both halves of native button
// activation: touch-focused Chromium may still synthesize a click on keyup.
for(const pad of document.querySelectorAll('[data-move]')){
  pad.addEventListener('keydown',event=>{
    if(event.key!==' '||event.altKey||event.ctrlKey||event.metaKey)return;
    event.preventDefault();
    event.stopPropagation();
    if(!event.repeat)act('W');
  });
  pad.addEventListener('keyup',event=>{
    if(event.key===' ')event.preventDefault();
  });
}
document.addEventListener('keydown',e=>{
  if(e.altKey||e.ctrlKey||e.metaKey||e.repeat||['INPUT','SELECT','TEXTAREA','SUMMARY'].includes(e.target.tagName))return;
  if(e.key===' '&&e.target.tagName==='BUTTON')return;
  const cmd={ArrowUp:'U',w:'U',ArrowRight:'R',d:'R',ArrowDown:'D',s:'D',ArrowLeft:'L',a:'L','.':'W',' ':'W'}[e.key];
  if(cmd){e.preventDefault();act(cmd);}
  else if(e.key.toLowerCase()==='z'){e.preventDefault();rewind();}
  else if(e.key==='Escape'&&cursor!==null){leaveReplay();render();}
});
load(); render();

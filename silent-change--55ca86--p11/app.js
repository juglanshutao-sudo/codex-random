'use strict';
const $=s=>document.querySelector(s);
const S=Stage, key='silent-change-v1.';
let plot, moves=[], message='', bad=false;
const phases={
  blank:{label:'空白排练谱',note:'两组各选动作，准备第一拍。'},
  rehearsing:{label:'排练中',note:'可继续发令，或撤回改谱。'},
  missed:{label:'亮灯未就位',note:'拍数已用完。撤回一拍可改谱。'},
  won:{label:'亮灯成功',note:'两块景片已就位，可打印已验解的工作单。'}
};
const stateOf=()=>S.replay(plot,moves);
const fmt=n=>String(n).padStart(2,'0');
function store(k,v){try{localStorage.setItem(key+k,v);}catch{}}
function read(k){try{return localStorage.getItem(key+k);}catch{return null;}}
function target(p,i){return S.stations[p.end[2*i]]+' · '+S.faces[i][p.end[2*i+1]];}
function conditions(p,beat){
  const labels=[p.quiet.includes(beat)?'静默 · 仅绒轮可推':'可发声'];
  if(p.actor[beat])labels.push('演员占'+S.stations[p.actor[beat]]);
  return labels.join(' ／ ');
}
function setMessage(t,invalid=false){message=t;bad=invalid;$('#notice').textContent=t;$('#notice').className=bad?'bad':'';}
function change(id){
  plot=S.plots.find(p=>p.id===id)||S.plots[0];
  let saved=[];try{saved=JSON.parse(read(plot.id)||'[]');}catch{}
  moves=Array.isArray(saved)&&!S.replay(plot,saved).error?saved:[];
  $('#plot').value=plot.id;store('plot',plot.id);message='';bad=false;render();
}
function render(){
  const r=stateOf(),beat=moves.length+1,done=r.phase==='won'||r.phase==='missed',phase=phases[r.phase];
  $('#name').textContent=plot.name;$('#aim').textContent=plot.aim;
  $('#count').textContent='已发令 '+fmt(moves.length)+' / '+fmt(plot.limit)+' 拍';
  $('#beats').innerHTML=Array.from({length:plot.limit},(_,i)=>'<span class="'+(i+1<beat?'past':i+1===beat?'now':'')+'">'+fmt(i+1)+'</span>').join('');
  $('#condition').textContent=phase.label+'　'+(done?'已结场':'下一拍 '+fmt(beat)+'　'+conditions(plot,beat));
  $('#map').innerHTML=drawMap(plot,r.state,done?0:beat);
  $('#goals').innerHTML='<strong>亮灯目标</strong><span class="copper">▲ 铜　'+target(plot,0)+'</span><span class="felt">● 绒　'+target(plot,1)+'</span>';
  $('#selections').innerHTML=S.crews.map((c,i)=>'<label class="crew"><span><b>'+(i?'● ':'▲ ')+c+'</b><small>'+S.stations[r.state[i*2]]+' · '+S.faces[i][r.state[2*i+1]]+'</small></span><select id="act'+i+'" aria-label="'+c+'动作" '+(done?'disabled':'')+'>'+S.actions(r.state,i).map(a=>'<option value="'+a+'">'+S.mark(a)+'</option>').join('')+'</select></label>').join('');
  $('#go').disabled=done;$('#go').textContent=done?(r.win?'✓　换景完成':'已到亮灯拍'):'GO　执行第 '+beat+' 拍';
  $('#undo').disabled=!moves.length;$('#hint').disabled=done;$('#save').disabled=!moves.length;
  $('#dialogue').textContent='发令台词　'+plot.go+'　／　截止第 '+plot.limit+' 拍';
  $('#log').innerHTML=r.history.length?r.history.map(e=>'<div class="row"><span class="number">'+fmt(e.beat)+'</span><span>'+e.actions[0]+'</span><span>'+e.actions[1]+'</span><small>'+([...e.notes,e.beat===moves.length&&r.win?'亮灯':''].filter(Boolean).join(' · ')||'可发声')+'</small></div>').join(''):'<div class="empty">两组各选一个动作，按 GO 记录第一拍。</div>';
  setMessage(message||(done?phase.note:''),bad);
  refreshStudy();
}
function commit(next){moves=next;store(plot.id,JSON.stringify(moves));message='';bad=false;render();}
$('#plot').innerHTML=S.plots.map((p,i)=>'<option value="'+p.id+'">'+fmt(i+1)+'　'+p.name+'</option>').join('');
$('#plot').onchange=e=>change(e.target.value);
$('#zoom').onclick=()=>{
  const expanded=$('#map').classList.toggle('expanded');
  $('#zoom').setAttribute('aria-pressed',String(expanded));
  $('#zoom').textContent=expanded?'收起放大图':'放大图面';
  if(expanded){
    $('#map').tabIndex=0;
    $('#map').setAttribute('aria-label','放大地板图，可横向滚动');
  }else{
    $('#map').removeAttribute('tabindex');
    $('#map').removeAttribute('aria-label');
    $('#map').scrollLeft=0;
  }
};
$('#go').onclick=()=>{
  const next=[...moves,[$('#act0').value,$('#act1').value]], r=S.replay(plot,next);
  if(r.error) return setMessage('第 '+r.beat+' 拍未执行 · '+r.error.message,true);
  commit(next);
};
$('#undo').onclick=()=>commit(moves.slice(0,-1));
$('#reset').onclick=()=>commit([]);
$('#hint').onclick=()=>{
  const h=S.search(plot,stateOf().state,moves.length);
  if(!h.path) return setMessage('从当前站位已赶不上亮灯。撤回最近一拍，再检查接续与静默。',true);
  if(h.path.length)setMessage('一种可行发令：铜组'+S.mark(h.path[0][0])+'，绒组'+S.mark(h.path[0][1])+'。');
};
function saveScore(score,filename){
  const url=URL.createObjectURL(new Blob([JSON.stringify(score,null,2)+'\n'],{type:'application/json'})), a=document.createElement('a');
  a.href=url;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
$('#save').onclick=()=>saveScore(moves,plot.id+'.json');
$('#load').onclick=()=>$('#upload').click();
$('#upload').onchange=async e=>{
  const file=e.target.files[0], original=plot;
  e.target.value='';if(!file)return;
  try{
    if(file.size>65536)throw Error('解谱文件不能超过 64 KB。');
    const v=JSON.parse(await file.text());if(original!==plot)return;
    const r=S.replay(plot,v);if(r.error)throw Error('第 '+r.beat+' 拍 · '+r.error.message);
    commit(v);
    const phase=phases[r.phase];
    setMessage((r.win?'导入验解通过':'已导入')+' · '+phase.label+'。'+phase.note,r.phase==='missed');
  }catch(err){if(original===plot)setMessage('导入失败 · '+err.message,true);}
};
function sheets(p,commands){
  const r=S.replay(p,commands),rows=Array.from({length:p.limit},(_,i)=>r.history[i]);
  const status=phases[r.phase].label+' · 已发令 '+commands.length+' / '+p.limit+' 拍';
  const row=(c,i)=>'<tr><td>'+fmt(i+1)+'</td><td>'+conditions(p,i+1)+'</td><td>'+(c?c.actions[0]:'')+'</td><td>'+(c?c.actions[1]:'')+'</td></tr>';
  return '<section class="sheet"><div class="slug">静场换景　/　舞台监督总谱</div><h1>'+p.name+'</h1><p>'+p.aim+'</p><p><b>台词 GO</b>　'+p.go+'　　<b>截止</b>　第 '+p.limit+' 拍　　<b>'+status+'</b></p><div class="pmap">'+drawMap(p,p.start,0)+'</div><p><b>亮灯站位</b>　铜组 '+target(p,0)+'　／　绒组 '+target(p,1)+'</p><table><thead><tr><th>拍</th><th>声场 / 走位</th><th>▲ 铜组动作</th><th>● 绒组动作</th></tr></thead><tbody>'+rows.map(row).join('')+'</tbody></table><h3>发令规则</h3><p class="fine">两组同拍候令、沿线推一站或在转台翻面。允许接入对方刚空出的站位。争同站或同轨对穿会冲突。静默时仅绒组可以推车，两组都可候令，翻面锁扣会响。演员占用整拍，景车起终点须避开。亮灯同时检查两车的位置和朝面。</p></section><section class="sheet"><div class="slug">静场换景　/　剪下给两组</div><h1>'+p.name+' · 口袋卡</h1><p>各组只看自己的卡。监督读台词、逐拍喊 GO，两组先指目标，再同步摆车。</p>'+S.crews.map((crew,i)=>'<div class="card"><h3>'+(i?'● ':'▲ ')+crew+'　'+p.name+'</h3><p class="fine">'+status+'</p><p>起始 '+S.stations[p.start[2*i]]+' · '+S.faces[i][p.start[2*i+1]]+'　→　亮灯 '+target(p,i)+'</p><p>台词 '+p.go+'</p><ol>'+rows.map((e,j)=>'<li>'+(e?S.mark(e.cmd[i]):'____________')+'　<small>'+conditions(p,j+1)+'</small></li>').join('')+'</ol></div>').join('')+'<h3>双面景车纸签</h3><p class="fine">剪下两条，沿中线折起，让景名朝外。横放在站位上，翻面时将纸签翻过来。</p><div class="tokens"><span class="token">▲ 铜　雨棚　┆　楼梯　▲ 铜</span><span class="token">● 绒　店窗　┆　月窗　● 绒</span></div></section>';
}
function refreshPrint(){ $('#sheets').innerHTML=sheets(plot,moves);}
$('#paper').onclick=()=>{refreshPrint();window.print();};
window.addEventListener('beforeprint',refreshPrint);
let studyReport, selectedPair, alternative;
function compact(action){
  return action==='hold'?'候令':action==='flip'?'翻面':S.stations[action];
}
function refreshStudy(){
  const max=Math.min(moves.length+1,plot.limit);
  $('#studyBeat').innerHTML=Array.from({length:max},(_,i)=>'<option value="'+(i+1)+'">第 '+(i+1)+' 拍'+(i<moves.length?' · 已发令':' · 下一拍')+'</option>').join('');
  $('#studyBeat').value=String(max);
  if($('#strategy').open) showStudy();
}
function showStudy(){
  const beat=Number($('#studyBeat').value);
  studyReport=CueStrategy.compare(plot,moves,beat);
  const {pairs,recorded,before,options}=studyReport;
  const prefix=beat===1?'起始位':'执行完第 '+(beat-1)+' 拍';
  $('#studyIntro').textContent=prefix+'：铜组在'+S.stations[before[0]]+'，绒组在'+S.stations[before[2]]+'。'+conditions(plot,beat)+'。';
  let header='<tr><th scope="col">铜 ＼ 绒</th>'+options[1].map(a=>'<th scope="col">'+compact(a)+'</th>').join('')+'</tr>';
  let rows=options[0].map((a,i)=>'<tr><th scope="row">'+compact(a)+'</th>'+options[1].map((b,j)=>{
    const index=i*options[1].length+j,pair=pairs[index];
    const result=pair.outcome==='conflict'?'冲突':pair.outcome==='late'?'误期':pair.ways+' 条';
    return '<td><button class="cell '+pair.outcome+'" data-pair="'+index+'" aria-label="铜'+S.mark(a)+'，绒'+S.mark(b)+'，'+result+'">'+result+'</button></td>';
  }).join('')+'</tr>').join('');
  $('#matrix').innerHTML='<table><thead>'+header+'</thead><tbody>'+rows+'</tbody></table>';
  let first=recorded?pairs.findIndex(p=>p.cue.every((a,i)=>a===recorded[i])):pairs.findIndex(p=>p.outcome==='on-time');
  showPair(Math.max(first,0));
}
function showPair(index){
  selectedPair=index;
  const pair=studyReport.pairs[index], detail=CueStrategy.inspect(plot,studyReport,index);
  $('#matrix').querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.pair)===index)));
  const wasCalled=studyReport.recorded?.every((a,i)=>a===pair.cue[i]);
  $('#studyTitle').textContent=(wasCalled?'已发令':'试排')+'　铜'+compact(pair.cue[0])+' ／ 绒'+compact(pair.cue[1]);
  $('#studyPosition').textContent=pair.after?S.explain(plot,studyReport.before,pair.after,studyReport.beat,pair.cue).actions.join('。')+'。':'这一拍不能执行。';
  $('#studyReason').textContent=detail.reason;
  alternative=detail.readyScore||null;
  $('#branchExport').hidden=!alternative;
}
$('#strategy').ontoggle=()=>{if($('#strategy').open)showStudy();};
$('#studyBeat').onchange=showStudy;
$('#matrix').onclick=e=>{const button=e.target.closest('button[data-pair]');if(button)showPair(Number(button.dataset.pair));};
$('#branchExport').onclick=()=>{if(alternative)saveScore(alternative,plot.id+'-beat-'+studyReport.beat+'-'+studyReport.pairs[selectedPair].cue.join('-')+'.json');};
change(read('plot'));

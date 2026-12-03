'use strict';
(function(){
 const $=id=>document.getElementById(id);
 const names={B:'蓝方',R:'红方'},storageKey='tideline-game-v1';
 const boards=TideLevels.map(TideGame.board);
 let state,turns,selection=null,cursor=null,timer=null,trial=null;
 const fresh=(level=0,mode='cpu',human='B',first='B')=>({format:'tide-record-1',level:boards[level].data.id,mode,human,first,moves:[]});
 function validate(record){
   if(!record||record.format!=='tide-record-1'||!['cpu','duo'].includes(record.mode)||!['B','R'].includes(record.human)||!['B','R'].includes(record.first))throw Error('对局设置无效');
   const b=boards.find(b=>b.data.id===record.level);
   if(!b)throw Error('找不到此礁盘');
   return TideGame.replay(b,record.first,record.moves);
 }
 const board=()=>boards.find(b=>b.data.id===state.level);
 const save=()=>{try{localStorage.setItem(storageKey,JSON.stringify(state));}catch{}};
 function install(next,persist=true){
   const nextTurns=validate(next);
   clearTimeout(timer);timer=null;state=next;turns=nextTurns;cursor=null;selection=null;trial=null;
   if(persist)save();render();
 }
 function add(i){
   const current=turns.at(-1),b=board();b.cut(current.mask,i,current.side);
   state={...state,moves:[...state.moves,b.edges[i].key]};turns=validate(state);selection=null;save();render();
 }
 function undoIndex(){
   for(let i=state.moves.length-1;i>=0;i--){
     if(state.mode==='duo'||turns[i].side===state.human)return i;
   }
   return null;
 }
 $('undo').onclick=()=>{
   const index=undoIndex();
   if(index===null)return;
   install({...state,moves:state.moves.slice(0,index)});
   $('choices').querySelector('button')?.focus({preventScroll:true});
 };
 function eventText(t){
   const b=board(),edge=b.edges[t.edge];
   if(!edge)return '初始局面';
   return names[edge.side]+'剪 '+edge.key+'，'+(t.fallen.length?'随落 '+t.fallen.map(i=>b.edges[i].key).join('、'):'没有连带掉枝')+'。';
 }
 function select(i){
   const t=turns.at(-1),b=board();
   if(cursor!==null||(state.mode==='cpu'&&t.side!==state.human)||!b.legal(t.mask,t.side).some(e=>e.i===i))return;
   selection=i;render();
 }
 function stepButtons(index,last,change){
   const group=$('choices');group.replaceChildren();
   for(const [label,delta,disabled] of [['上一手',-1,index===0],['下一手',1,index===last]]){
     const btn=document.createElement('button');
     btn.textContent=label;btn.disabled=disabled;btn.dataset.step=String(delta);
     btn.onclick=()=>change(delta);group.append(btn);
   }
 }
 function restoreStep(step) {
   if(!step)return;
   const same=$('choices').querySelector('[data-step="'+step+'"]:not(:disabled)');
   (same||$('choices').querySelector('button:not(:disabled)')||$('action')).focus({preventScroll:true});
 }
 function startTrial(){
   if(selection===null)return;
   const b=board(),{mask,side}=turns.at(-1);
   const chosen=b.variation(mask,side,selection);
   const others=b.legal(mask,side).filter(e=>e.i!==selection);
   // Prefer a counterexample producing a different winner, otherwise compare the best alternative.
   const lines=others.map(e=>b.variation(mask,side,e.i));
   const best=b.solve(mask,side).i;
   const alternative=lines.find(l=>l.winner!==chosen.winner)||lines.find(l=>l.firstEdge===best)||lines[0];
   trial={lines:alternative?[chosen,alternative]:[chosen],branch:0,index:1};
   render();
   $('choices').querySelector('button:not(:disabled)')?.focus({preventScroll:true});
 }
 function renderTrial(focusedStep){
   const b=board(),line=trial.lines[trial.branch],t=line.states[trial.index],last=line.states.length-1;
   const {mask,side}=t, done=trial.index===last;
   $('counts').innerHTML='<span>蓝 '+b.legal(mask,'B').length+'</span><span>红 '+b.legal(mask,'R').length+'</span>';
   $('diagram').innerHTML=TideDrawing.plate(b,mask,side,null,[],false);
   $('turn-no').textContent='推演 '+trial.index+' / '+last+' 手';
   $('player-mark').className=(done?line.winner:side)==='R'?'redmark':'';
   $('turn').textContent=done?'推演终局 · '+names[line.winner]+'胜':'试走收官';
   $('turn-help').textContent='从当前局面试剪。首手之后，双方都走精确应手。';
   stepButtons(trial.index,last,delta=>{trial.index+=delta;render();});
   $('forecast-title').textContent=trial.index===0?'落剪前':('第 '+trial.index+' 手 · '+b.edges[t.edge].key);
   $('forecast-body').textContent=trial.index===0?(trial.lines.length>1?'两条路线从这个相同局面出发。':'当前局面只有这一种落剪。'):eventText(t)+(done?names[side]+'已经无枝可走。':'轮到'+names[side]+'。');
   $('explore').hidden=true;$('branches').hidden=false;$('branches').replaceChildren();
   trial.lines.forEach((v,j)=>{
     const btn=document.createElement('button');btn.dataset.branch=String(j);
     btn.setAttribute('aria-pressed',String(trial.branch===j));
     btn.textContent=(j===0?'原选 ':'对照 ')+b.edges[v.firstEdge].key+' · '+names[v.winner]+'胜 / '+(v.states.length-1)+' 手';
     btn.onclick=()=>{trial.branch=j;trial.index=1;render();$('branches').children[j].focus({preventScroll:true});};
     $('branches').append(btn);
   });
   $('action').disabled=false;$('action').textContent='结束推演，返回落剪';
   $('action').onclick=()=>{trial=null;render();$('explore').focus({preventScroll:true});};
   document.querySelector('.cmd-foot').hidden=true;
   restoreStep(focusedStep);
 }
 $('explore').onclick=startTrial;
 function render(){
   const focusedStep=document.activeElement?.dataset.step;
   clearTimeout(timer);timer=null;
   if(trial){renderTrial(focusedStep);return;}
   $('branches').hidden=true;document.querySelector('.cmd-foot').hidden=false;
   const b=board(),d=b.data,n=boards.indexOf(b),index=cursor??turns.length-1,current=turns[index],{mask,side}=current;
   const legal=b.legal(mask,side),over=!legal.length,computer=state.mode==='cpu'&&side!==state.human&&!over,replay=cursor!==null;
   const preview=selection!==null&&!replay?b.cut(mask,selection,side):null;
   $('level-no').textContent='礁盘 '+String(n+1).padStart(2,'0')+' / 05';
   $('level-name').textContent=d.name+' · '+d.theme;
   $('level-note').textContent=d.note;
   $('counts').innerHTML='<span>蓝 '+b.legal(mask,'B').length+'</span><span>红 '+b.legal(mask,'R').length+'</span>';
   $('diagram').innerHTML=TideDrawing.plate(b,mask,side,selection,preview?.fallen||[],!replay&&!computer&&!over);
   $('turn-no').textContent=(replay?'复盘 ':over?'已结束 · ':'第 ')+(replay?index+' / '+(turns.length-1):over?index+' 手':(index+1)+' 手');
   $('player-mark').className=(over?TideGame.other(side):side)==='R'?'redmark':'';
   $('turn').textContent=replay?'棋谱回放':over?names[TideGame.other(side)]+'胜出':names[side]+'落剪';
   $('turn-help').textContent=replay?(index===0?'当前是开局。按「下一手」查看落剪。':'棋盘显示第 '+index+' 手落剪后的余枝。'):over?names[side]+'已无接地的己方枝。':computer?'电脑正在选择应手。':(state.mode==='cpu'?'你执'+names[side][0]+'，电脑执'+names[TideGame.other(side)][0]+'。':'同机双人。')+'点选棋枝或枝号预览。';
   $('choices').innerHTML='';
   if(replay){
     stepButtons(index,turns.length-1,delta=>{cursor+=delta;render();});
   }else if(!over&&!computer){
     for(const e of legal){const btn=document.createElement('button');btn.textContent=e.key;btn.dataset.choice=e.i;btn.setAttribute('aria-label','选择 '+e.key);btn.setAttribute('aria-pressed',String(e.i===selection));$('choices').append(btn);}
   }
   $('forecast-title').textContent=replay?'本手记录':over?'终局记录':preview?'试剪 '+b.edges[selection].key:'落枝预览';
   $('forecast-body').textContent=replay||over?eventText(current):preview?(
     preview.fallen.length?'剪开后，'+preview.fallen.map(i=>b.edges[i].key).join('、')+' 将与所有地脚失联，一同掉落。':'仅移除 '+b.edges[selection].key+'。其余枝仍与地脚相连。'
   ):index?('上手 · '+eventText(current)):'选一根己方枝，查看它会带落哪些枝。';
   const act=$('action');act.disabled=!replay&&!over&&(selection===null||computer);
   act.textContent=replay?'返回当前对局':over?'重玩本关':selection===null?'选枝后落剪':'确认剪下 '+b.edges[selection].key;
   act.onclick=()=>{if(replay){cursor=null;render();}else if(over){reopen();}else if(selection!==null){add(selection);}};
   if(replay)restoreStep(focusedStep);
   $('explore').hidden=!preview;
   $('undo').textContent=state.mode==='cpu'?'撤销我的落剪':'撤销上一手';
   $('undo').disabled=undoIndex()===null;
   $('book').textContent='对局棋谱'+(state.moves.length?' · '+state.moves.length:'');
   $('atlas').innerHTML=boards.map((v,i)=>'<button data-level="'+i+'" aria-current="'+(i===n)+'">'+TideDrawing.miniature(v)+'<span>'+v.data.name+'<small>'+String(i+1).padStart(2,'0')+' / '+v.data.theme+'</small></span></button>').join('');
   if(computer&&!replay&&!$('modal').open){timer=setTimeout(()=>{timer=null;add(b.solve(mask,side).i);},650);}
 }
 $('diagram').onclick=e=>{const el=e.target.closest('[data-edge]');if(el)select(Number(el.dataset.edge));};
 $('diagram').onkeydown=e=>{const el=e.target.closest('[data-edge]');if(el&&['Enter',' '].includes(e.key)){e.preventDefault();const i=Number(el.dataset.edge);select(i);$('diagram').querySelector('[data-edge="'+i+'"]')?.focus();}};
 $('choices').onclick=e=>{const el=e.target.closest('[data-choice]');if(el){const i=Number(el.dataset.choice);select(i);$('choices').querySelector('[data-choice="'+i+'"]')?.focus({preventScroll:true});}};
 const modal=$('modal');
 function show(title,html){clearTimeout(timer);timer=null;$('modal-title').textContent=title;$('modal-body').innerHTML=html;if(!modal.open)modal.showModal();}
 const close=()=>modal.close();
 $('close').onclick=close;modal.addEventListener('close',render);
 modal.addEventListener('click',e=>{if(e.target===modal){const r=modal.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)close();}});
 function newGame(next){
   if(!state.moves.length||!board().legal(turns.at(-1).mask,turns.at(-1).side).length){if(modal.open)close();install(next);return;}
   show('开始新对局','<p>本局已走 '+state.moves.length+' 手。开始新局会替换当前棋谱，可先从对局棋谱导出。</p><button class="go" id="agree">开始新局</button><button class="go secondary" id="keep">保留当前对局</button>');
   $('agree').onclick=()=>{close();install(next);};$('keep').onclick=close;
 }
 function reopen(){newGame(fresh(boards.indexOf(board()),state.mode,state.human,state.first));}
 $('restart').onclick=reopen;
 $('atlas').onclick=e=>{const el=e.target.closest('[data-level]');if(el)newGame(fresh(Number(el.dataset.level),state.mode,state.human,state.first));};
 $('how').onclick=()=>{
   show('如何落剪','<p>轮到你时，从仍接地的己方枝中剪去一根。每条枝都有固定枝号。</p><ol><li>蓝方走蓝色实枝 B，红方走红色纹枝 R。</li><li>点击盘上枝号，或点行动台枝号。淡去的枝会随这手掉落。确认后才落剪。</li><li>每次从所有地脚重新找路。还能沿任一颜色的枝走到地脚，就会留下。</li><li>轮到谁时已无己方枝，谁就输。对手可以仍有枝。</li></ol><p><b>本关 · '+board().data.name+'</b><br>'+board().data.note+'</p><button class="go" id="got">回到棋盘</button>');
   $('got').onclick=close;
 };
 $('settings').onclick=()=>{
   const field=(name,title,opts,val)=>'<fieldset><legend>'+title+'</legend>'+opts.map(([k,v])=>'<label><input type="radio" name="'+name+'" value="'+k+'" '+(k===val?'checked':'')+'>'+v+'</label>').join('')+'</fieldset>';
   show('对局设置',field('mode','对手',[['cpu','电脑对手'],['duo','同机双人']],state.mode)+field('human','单人执色',[['B','蓝方'],['R','红方']],state.human)+field('first','先手',[['B','蓝先'],['R','红先']],state.first)+'<button class="go" id="apply">使用设置开局</button>');
   $('apply').onclick=()=>{const get=n=>modal.querySelector('input[name="'+n+'"]:checked').value;newGame(fresh(boards.indexOf(board()),get('mode'),get('human'),get('first')));};
 };
 function book(){
   show('对局棋谱','<p>'+board().data.name+' · '+(state.mode==='cpu'?'人机对局':'同机双人')+' · '+names[state.first]+'先行</p><div id="log-list"></div><p>查看任一步可回到该手结束时的棋盘。</p><div class="log-controls"><button id="export">导出棋谱</button><button id="import">载入棋谱</button><input type="file" id="file" accept=".json,application/json" hidden></div><p id="load-status" role="status"></p>');
   const list=$('log-list');
   turns.forEach((t,i)=>{const btn=document.createElement('button');btn.className='recordrow'+((cursor??turns.length-1)===i?' active':'');btn.textContent=i===0?'开局 · '+names[t.side]+'行动':i+'. '+eventText(t);btn.onclick=()=>{cursor=i;selection=null;close();render();};list.append(btn);});
   $('export').onclick=()=>{
     const a=document.createElement('a'),url=URL.createObjectURL(new Blob([JSON.stringify(state,null,2)+'\n'],{type:'application/json'}));a.href=url;a.download='潮线棋谱-'+state.level+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
   };
   $('import').onclick=()=>$('file').click();
   $('file').onchange=async e=>{
     try{
       const file=e.target.files[0];if(!file)return;if(file.size>16384)throw Error('文件过大');
       const record=JSON.parse(await file.text());validate(record);newGame(record);
     }catch(error){$('load-status').textContent='载入失败：'+error.message;}
   };
 }
 $('book').onclick=book;
 let restored=false;
 try{const raw=localStorage.getItem(storageKey);if(raw){install(JSON.parse(raw),false);restored=true;}}catch{}
 if(!restored)install(fresh());
})();

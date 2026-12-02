'use strict';
const E=globalThis.Courier, levels=globalThis.CourierLevels, $=id=>document.getElementById(id);
const names={F:'前进',L:'左转',R:'右转'}, directions=['东','南','西','北'], arrows=['→','↓','←','↑'];
const faces=['正面','反面'], pairs=['▲','◆','●','■'], ns='http://www.w3.org/2000/svg';
const key='halfturn-courier.v1', pad=n=>String(n).padStart(2,'0'), row=y=>String.fromCharCode(65+y), coord=p=>row(p.y)+pad(p.x+1);
const rule=p=>[p.face!==undefined?faces[p.face]:'',p.dir!==undefined?'向'+directions[p.dir]+'进入':''].filter(Boolean).join(' · ');
const lnum=n=>pad(n+1);
function trace(l,path) {
  if(typeof path!=='string' || /[^FLR]/.test(path)) return null;
  const states=[E.start(l)];
  for (const a of path) {
    const r=E.step(l,states[states.length-1],a);
    if(r.error) return null;
    states.push(r.state);
  }
  return states;
}
let disk={active:0,paths:{},best:{}},notice='';
try{
  const raw=localStorage.getItem(key);
  if(raw){
    const obj=JSON.parse(raw);
    if(!obj || typeof obj!=='object') throw Error('format');
    if(Number.isInteger(obj.active)&&levels[obj.active]) disk.active=obj.active;
    let repaired=false;
    for(let i=0;i<levels.length;i++){
      const path=obj.paths?.[i], best=obj.best?.[i];
      const current=trace(levels[i],path);
      if(current) disk.paths[i]=path;
      else if(path!==undefined) {notice='已忽略损坏的行程。';repaired=true;}
      if(best!==undefined){const states=trace(levels[i],best);if(states && E.won(levels[i],states.at(-1))) disk.best[i]=best;else {notice='已忽略损坏的回执。';repaired=true;}}
      if(current && E.won(levels[i],current.at(-1)) && (disk.best[i]===undefined || path.length<disk.best[i].length)){
        disk.best[i]=path;repaired=true;notice='已根据妥投行程恢复回执。';
      }
    }
    if(repaired){try{localStorage.setItem(key,JSON.stringify(disk));}catch{notice='已在本次会话修复记录，浏览器未能保存。';}}
  }
}catch{notice='未能读取本地存档，已启用本次会话。';}
let index=disk.active, level, path, history, replay=null, inspection=null, timer=null, message='', heading='';
let restoreFocus=null;
function persist(){
  disk.active=index; disk.paths[index]=path;
  try{localStorage.setItem(key,JSON.stringify(disk));}catch{notice='浏览器未能保存，进度仅保留至关闭页面。';}
}
function tell(h,m){heading=h;message=m;}
function loadLevel(i){
  stopReplay(false);index=i; level=levels[i]; path=disk.paths[i]??''; history=trace(level,path);
  tell(path?'续投':'线路提示',path?'已恢复上次行程。':level.tip); render();
}
function visibleHistory(){return inspection ? inspection.states : history;}
function state(){return visibleHistory()[replay??history.length-1];}
function record(s){
  if(E.won(level,s) && (disk.best[index]===undefined || path.length<disk.best[index].length)) disk.best[index]=path;
}
function move(a){
  if(replay!==null) return;
  const prev=state(), r=E.step(level,prev,a);
  if(r.error){
    if(r.error==='gate') tell('闸门未开','此门要求'+rule(r.gate)+'。后退可用撤销。');
    if(r.error==='wall') tell('此路不通','前方是封路或纸边，请转向。');
    render();return;
  }
  history.push(r.state);path+=a;record(r.state);
  const eventText={stamp:'已盖第 '+r.state.stamp+' 枚邮戳。',wrongFace:'印台要求'+rule(level.stamps[prev.stamp]??{})+'。调整后再驶入。',order:'先去投递清单中靠前的印台。',early:'邮筒已到，仍需集齐邮戳后再来。'};
  let detail=r.seam?row(prev.y)+' 排 → '+row(r.state.y)+' 排，'+faces[prev.face]+'翻到'+faces[r.state.face]+'。':'';
  detail+=eventText[r.event]??'';
  if(!detail) detail=names[a]+'。当前位置 '+coord(r.state)+'，朝'+directions[r.state.dir]+'。';
  tell(r.seam?'穿过接缝':r.event==='stamp'?'邮戳已收':'行进记录',detail);
  persist();render();
}
function undo(){
  if(replay!==null||!path.length) return;
  history.pop();path=path.slice(0,-1);tell('已撤销','退回 '+coord(state())+'，'+faces[state().face]+'朝上。');persist();render();
}
function makeSvg(name,attrs={},text){
  const el=document.createElementNS(ns,name);
  for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);
  if(text!==undefined)el.textContent=text;
  return el;
}
function draw(){
  const st=state(),w=level.map[0].length,h=level.map.length,C=56,X=52,Y=29,W=X*2+w*C,H=Y+h*C+23;
  const svg=makeSvg('svg',{viewBox:'0 0 '+W+' '+H,role:'img','aria-label':'线路图，'+coord(st)+'，朝'+directions[st.dir]+'，'+faces[st.face]+'。完整信息见文字地图。'});
  const add=(n,a,t)=>{const v=makeSvg(n,a,t);svg.append(v);return v;};
  const text=(x,y,t,a={})=>add('text',{x,y,'text-anchor':'middle','font-family':'DejaVu Sans Mono, monospace','font-size':11,fill:'#dae3d2',...a},t);
  const cx=x=>X+(x+.5)*C,cy=y=>Y+(y+.5)*C;
  const defs=add('defs',{}), hatch=makeSvg('pattern',{id:'hatch',patternUnits:'userSpaceOnUse',width:6,height:6});
  hatch.append(makeSvg('path',{d:'M-2 2l4-4M0 6l6-6M4 8l4-4',stroke:'#879282','stroke-width':1}));defs.append(hatch);
  add('rect',{x:X-12,y:Y-3,width:w*C+24,height:h*C+7,fill:'#0d292d'});
  add('rect',{x:X-12,y:Y-5,width:w*C+24,height:h*C+9,fill:'#e8e5cd',stroke:'#929b85'});
  for(let x=0;x<w;x++) text(cx(x),Y-12,pad(x+1),{'font-size':13});
  for(let y=0;y<h;y++){
    text(9,cy(y)+5,row(y),{'font-size':15,'font-weight':'bold'});
    for(const [x,id] of [[X-16,y],[X+w*C+16,h-1-y]]){
      const colors=['#f5ba92','#c8db9d','#9ed7d5','#e0bdde'];
      add('rect',{x:x-12,y:cy(y)-13,width:24,height:26,rx:3,fill:colors[id],stroke:'#172f33','stroke-width':1.6});
      text(x,cy(y)+6,pairs[id],{fill:'#203b40','font-size':18,'font-weight':'bold'});
    }
    for(let x=0;x<w;x++){
      const p={x:X+x*C,y:Y+y*C,width:C,height:C},closed=level.map[y][x]==='#';
      add('rect',{...p,fill:closed?'#adb4a1':(x+y)%2?'#f4efda':'#ede9d3',stroke:'#a5aa93','stroke-width':.8});
      if(closed){add('rect',{...p,fill:'url(#hatch)'});add('path',{d:'M'+(cx(x)-4)+' '+(cy(y)-4)+'l8 8m0 -8l-8 8',stroke:'#6b796a','stroke-width':1.4});}
      else {
        for (const [ox,oy] of [[5,5],[C-5,C-5]]) add('circle',{cx:p.x+ox,cy:p.y+oy,r:.9,fill:'#929c86'});
      }
    }
  }
  // Trails stop at an identified edge. Never draw a false segment through the rectangle.
  const shown=visibleHistory().slice(0,(replay??history.length-1)+1);
  let route='';
  for(let i=1;i<shown.length;i++){
    const a=shown[i-1],b=shown[i];if(a.x===b.x && a.y===b.y)continue;
    if(a.face!==b.face) {
      const sign=a.dir===0?1:-1;
      route+='M'+cx(a.x)+' '+cy(a.y)+'h'+(C/2*sign)+'M'+(cx(b.x)-C/2*sign)+' '+cy(b.y)+'h'+(C/2*sign);
    } else route+='M'+cx(a.x)+' '+cy(a.y)+'L'+cx(b.x)+' '+cy(b.y);
  }
  add('path',{d:route,fill:'none',stroke:'#728a73','stroke-width':3,'stroke-dasharray':'2 5','stroke-linecap':'round'});
  for(const g of level.gates){
    const x=cx(g.x),y=cy(g.y);add('rect',{x:x-19,y:y-16,width:38,height:32,rx:3,fill:'#dfe8c7',stroke:'#496d59','stroke-width':1.8});
    text(x,y-1,arrows[g.dir],{fill:'#305644','font-size':18,'font-weight':'bold'});
    text(x,y+11,faces[g.face],{fill:'#305644','font-size':9,'font-family':'sans-serif'});
  }
  level.stamps.forEach((t,i)=>{
    const occupied=E.at(t,st.x,st.y),x=cx(t.x)-(occupied?10:0),y=cy(t.y)-(occupied?10:0);
    const done=i<st.stamp,c=done?'#315941':'#a84433',r=occupied?14:17;
    add('circle',{cx:x,cy:y,r,fill:done?'#d8e9bd':'#f4e1c9',stroke:c,'stroke-width':2});
    add('circle',{cx:x,cy:y,r:r-3,fill:'none',stroke:c,'stroke-dasharray':'2.5 2.4'});
    text(x,y+5,done?'✓':String(i+1),{fill:c,'font-size':done?18:16,'font-weight':'bold'});
    if(t.dir!==undefined) text(x+17,y-14,arrows[t.dir],{fill:'#8c3326','font-size':14,'font-weight':'bold'});
  });
  const gx=cx(level.goal.x),gy=cy(level.goal.y);
  add('path',{d:'M'+(gx-10)+' '+(gy+15)+'v-30l23 3-6 6 6 5-19-2',fill:'#315b57',stroke:'#193b39','stroke-width':2,'stroke-linejoin':'round'});
  add('path',{d:'M'+(gx-14)+' '+(gy+16)+'h12',stroke:'#264a45','stroke-width':3});
  const x=cx(st.x),y=cy(st.y), overlaps=level.stamps.some(t=>E.at(t,st.x,st.y))||E.at(level.goal,st.x,st.y)||level.gates.some(t=>E.at(t,st.x,st.y));
  const g=add('g',{transform:'translate('+(x+(overlaps?12:0))+' '+(y+(overlaps?12:0))+') rotate('+(st.dir*90)+') scale('+(overlaps?.67:1)+')'});
  g.append(makeSvg('circle',{r:21,fill:'#fbf6df',stroke:'#bb4936','stroke-width':1.5}));
  g.append(makeSvg('path',{d:'M-14 -10 L17 0 -14 10 -8 0Z',fill:'#b63e2b',stroke:'#77271f','stroke-width':1.2,'stroke-linejoin':'round'}));
  g.append(makeSvg('path',{d:st.face?'M-8 0l-4 11 11-7':'M-8 0l-4-11 11 7',fill:'#412e2a',stroke:'#fbf6df','stroke-width':1}));
  $('board').replaceChildren(svg);
}
function task(point,i,end){
  const st=state(),done=end?E.won(level,st):i<st.stamp;
  const li=document.createElement('li');li.className='task'+(end?' end':'')+(done?' complete':'');
  const label=end?'送达'+level.district:'第 '+(i+1)+' 枚邮戳';
  li.innerHTML='<span class="taskicon" aria-hidden="true">'+(done?'✓':end?'⚑':pad(i+1))+'</span><div><strong>'+label+'</strong><small>'+coord(point)+' · '+(end?'集齐后抵达':rule(point))+'</small></div><span class="mark">'+(done?'已收':(!end && i===st.stamp || end && st.stamp===level.stamps.length)?'当前':'待办')+'</span>';
  return li;
}
function render(){
  const s=state(),won=E.won(level,s),length=replay??path.length;
  $('boardid').textContent='ROUTE '+lnum(index)+' / '+pad(levels.length)+'   ·   '+level.code;
  $('levelname').textContent=level.name;
  $('face').textContent=(s.face?'◒ 反面':'◐ 正面')+'朝上';$('face').classList.toggle('flipped',!!s.face);
  $('position').textContent=coord(s)+'  ·  朝'+directions[s.dir]+' '+arrows[s.dir];
  $('moves').textContent=pad(length)+' 步';
  const last=length>0?visibleHistory()[length-1]:null,mirrored=level.map.length-1-s.y;
  const crossed=last && last.face!==s.face;
  const stampMark=last && s.stamp>last.stamp?' · ✓ 已盖章':'';
  $('pairinfo').textContent=crossed?'穿缝 '+coord(last)+' → '+coord(s)+' · '+faces[last.face]+' → '+faces[s.face]+stampMark:
    '同形接缝　'+(s.dir===2?'左 '+row(s.y)+' ↔ 右 '+row(mirrored):'右 '+row(s.y)+' ↔ 左 '+row(mirrored))+stampMark;
  $('pairinfo').classList.toggle('crossed',!!crossed);

  $('tasks').replaceChildren(...level.stamps.map((t,i)=>task(t,i,false)),task(level.goal,level.stamps.length,true));
  $('status').replaceChildren();const b=document.createElement('b');
  b.textContent=replay!==null?inspection.title:won?'此封已妥投':heading;
  const completed=Object.keys(disk.best).length;
  const result=completed===levels.length?'五条邮路全部妥投。':'已将回执存入线路册。';
  const body=replay!==null?'第 '+length+' / '+inspection.moves.length+' 步。'+frameDescription():won?result+' 本趟 '+path.length+' 步，个人最少 '+disk.best[index].length+' 步。':message;
  $('status').append(b,document.createTextNode(body+(notice?' '+notice:'')));
  document.querySelectorAll('[data-move]').forEach(el=>{el.disabled=won || replay!==null;});
  $('undo').disabled=!path.length || replay!==null;$('restart').disabled=!path.length || replay!==null;$('hint').disabled=won || replay!==null;
  $('next').hidden=!won || replay!==null;$('next').textContent=index<levels.length-1?'领取下一封 →':'查看线路册 →';
  $('journalcount').textContent=path.length+' 步';$('transcript').textContent=path?Array.from(path,a=>names[a]).join(' · '):'出发后这里会逐步记录动作。';
  $('replay').disabled=!path.length || replay!==null;$('manual').disabled=$('replay').disabled;
  $('bestreview').disabled=!disk.best[index] || replay!==null;
  $('navcontrols').hidden=replay!==null;$('reviewtools').hidden=replay===null;$('return').hidden=replay===null;
  if(inspection){
    const facing=state(), left=E.step(level,facing,'L'), right=E.step(level,facing,'R');
    $('frame').textContent=inspection.title+' · '+replay+' / '+inspection.moves.length+' 步 · '+frameDescription();
    $('turns').textContent=won?'这一步已妥投。':faces[facing.face]+'朝上，左转会朝'+directions[left.state.dir]+'，右转会朝'+directions[right.state.dir]+'。';
    $('previousframe').disabled=replay===0;$('nextframe').disabled=replay===inspection.moves.length;
    $('nextseam').disabled=nextCrossing()<0;
  }
  const rows=level.map.map((line,y)=>row(y)+' 排从左到右：'+[...line].map((ch,x)=>{
    const a=[];if(E.at(s,x,y))a.push('信使');if(ch==='#')a.push('封路');if(E.at(level.goal,x,y))a.push('邮筒');
    level.stamps.forEach((t,i)=>{if(E.at(t,x,y))a.push('邮戳'+(i+1)+' '+rule(t));});level.gates.forEach(t=>{if(E.at(t,x,y))a.push('闸门 '+rule(t));});
    return a.join('/')||'空';
  }).join('、')+'。');
  rows.push('接缝配对：'+level.map.map((_,y)=>'左'+row(y)+'↔右'+row(level.map.length-1-y)).join('，')+'。');
  $('maptext').replaceChildren(...rows.map(t=>{const p=document.createElement('p');p.textContent=t;return p;}));draw();
}
function frameDescription(){
  if(replay===0)return '从 '+coord(state())+' 出发，朝'+directions[state().dir]+'。';
  const s=state(),prev=inspection.states[replay-1],action=inspection.moves[replay-1];
  if(prev.face!==s.face)return coord(prev)+' → '+coord(s)+'，'+faces[prev.face]+'翻到'+faces[s.face]+'。';
  return names[action]+'，到 '+coord(s)+' 朝'+directions[s.dir]+'。';
}
function nextCrossing(){
  return inspection.states.findIndex((s,i,all)=>i>replay && s.face!==all[i-1].face);
}
function stopReplay(redraw=true){
  clearInterval(timer);timer=null;const origin=inspection?.origin;
  replay=null;inspection=null;
  if(redraw){render();origin?.focus({preventScroll:true});}
}
function seek(n){
  if(!inspection || n<0 || n>inspection.moves.length)return;
  clearInterval(timer);timer=null;replay=n;render();
}
function inspectRun(best,automatic,origin){
  const moves=best?disk.best[index]:path;
  if(!moves || inspection)return;
  inspection={moves,states:best?trace(level,moves):history,title:best?'最佳回执':automatic?'行程回放':'本趟复盘',origin};
  replay=0;render();
  $('return').focus({preventScroll:true});
  document.querySelector('.boardcard').scrollIntoView({block:'start'});
  if(automatic){
    timer=setInterval(()=>{
      if(replay===inspection.moves.length){stopReplay();return;}
      replay++;render();
    },window.matchMedia('(prefers-reduced-motion: reduce)').matches?700:450);
  }
}
function closeDialog(){if($('dialog').open)$('dialog').close();}
function modal(title,content){
  restoreFocus=document.activeElement;$('dialogname').textContent=title;$('dialogbody').innerHTML=content;
  $('dialog').setAttribute('aria-labelledby','dialogname');$('dialog').showModal();$('close').focus();
}
function routes(){
  if(replay!==null)stopReplay();modal('线路册 · '+Object.keys(disk.best).length+' / '+levels.length,
    levels.map((l,i)=>'<button class="route '+(i===index?'sel':'')+'" data-route="'+i+'"><span class="routecode">'+lnum(i)+'</span><b>'+l.name+'</b><small>'+(disk.best[i]!==undefined?'已投 · '+disk.best[i].length+' 步':i===index?'本趟':'开启线路')+'</small></button>').join(''));
  document.querySelectorAll('[data-route]').forEach(el=>el.onclick=()=>{closeDialog();loadLevel(Number(el.dataset.route));persist();render();});
}
$('close').onclick=closeDialog;$('dialog').addEventListener('close',()=>restoreFocus?.focus());$('dialog').addEventListener('click',e=>{if(e.target===$('dialog')){const box=$('dialog').getBoundingClientRect();if(e.clientX<box.left||e.clientX>box.right||e.clientY<box.top||e.clientY>box.bottom)closeDialog();}});
$('routes').onclick=routes;
$('help').onclick=()=>{if(replay!==null)stopReplay();modal('投递手册','<p><b>① 开车</b>　红色箭头是信使的车头。前进走一格，左转、右转只改变方向。封路和上下纸边不能穿过。</p><p><b>② 穿缝</b>　从左右边缘驶出，接到另一边同形符号所在的行。每穿一次就翻面。反面朝上时，信使的左右与地图相反。</p><p><b>③ 盖章</b>　按清单次序驶入印台，正反面及入格方向都要吻合。方框箭头是闸门，只能以标注的面与方向进入。集齐后驶入旗形邮筒。</p><hr><p>键盘 ↑ / W 前进，← / A 左转，→ / D 右转，Z 撤销。触屏使用棋盘下方的三个按钮。每次有效操作自动保存，本趟行程可回放。</p>');};
document.querySelectorAll('[data-move]').forEach(b=>b.onclick=()=>move(b.dataset.move));
$('undo').onclick=undo;$('hint').onclick=()=>{const w=E.solve(level,state());tell('一步提示',w?'从现在起最少还需 '+w.length+' 步。下一步：'+names[w[0]]+'。':'这份行程没有出路，可撤销或重走。');render();};
$('restart').onclick=()=>{modal('重走本封？','<p>本趟动作会清空，已取得的最少步数仍保存在线路册。</p><div class="rowbtn"><button id="confirmreset">重新出发</button><button id="cancelreset">继续本趟</button></div>');
  $('cancelreset').onclick=closeDialog;$('confirmreset').onclick=()=>{closeDialog();path='';history=[E.start(level)];tell('重新出发',level.tip);persist();render();};
};
$('next').onclick=()=>{if(index===levels.length-1)routes();else{loadLevel(index+1);persist();render();}};
$('replay').onclick=e=>inspectRun(false,true,e.currentTarget);
$('manual').onclick=e=>inspectRun(false,false,e.currentTarget);
$('bestreview').onclick=e=>inspectRun(true,false,e.currentTarget);
$('previousframe').onclick=()=>seek(replay-1);$('nextframe').onclick=()=>seek(replay+1);
$('nextseam').onclick=()=>seek(nextCrossing());$('return').onclick=()=>stopReplay();
document.addEventListener('keydown',e=>{
  if($('dialog').open||e.altKey||e.ctrlKey||e.metaKey||e.shiftKey)return;
  if(replay!==null){
    if(e.key==='Escape'){e.preventDefault();stopReplay();}
    if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();if(!e.repeat)seek(replay+(e.key==='ArrowLeft'?-1:1));}
    return;
  }
  const keymap={ArrowUp:'F',w:'F',W:'F',ArrowLeft:'L',a:'L',A:'L',ArrowRight:'R',d:'R',D:'R'};
  if(keymap[e.key]){e.preventDefault();if(!e.repeat && !E.won(level,state()))move(keymap[e.key]);}
  if(e.key.toLowerCase()==='z'){e.preventDefault();if(!e.repeat)undo();}
});
loadLevel(index);

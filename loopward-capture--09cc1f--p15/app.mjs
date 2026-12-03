import {label,index,xy,dirName,directions,edge,movesFrom,sideName} from './engine.mjs';
import {initial,game,setups,advance,compact,replay,resultTitle,choose} from './game.mjs';
const $=id=>document.getElementById(id);
const KEY='loopward.game.v1';
let doc=game(),frames=[initial(doc.setup)],cursor=0,selected=null,candidates=[],choice=0;
let timer=null, focusCell=index('B5'), dialogAction=null, serial=0;
let initialNotice='';
try {
  const saved=localStorage.getItem(KEY);
  if(saved) {const value=JSON.parse(saved); frames=replay(value); doc=value; cursor=frames.length-1;}
} catch {initialNotice='自动存档无法读取，已载入练习棋局。'}
const frame=()=>frames[cursor], latest=()=>cursor===frames.length-1;
const human=()=>latest()&&!frame().result&&!(doc.mode==='solo'&&frame().side==='R');
const currentRoute=()=>candidates[choice]||(!Number.isInteger(selected)?frame().last:null);
const corner={'NW':'左上','NE':'右上','SW':'左下','SE':'右下'};
const ringNames=m=>m.path.filter(p=>p.arc).map(p=>corner[p.arc.corner]+(p.arc.radius===1?'内环':'外环'));
const note=s=>{$('notice').textContent=s};
function persist() {try{localStorage.setItem(KEY,JSON.stringify(doc))}catch{note('浏览器无法自动存档，可导出棋谱保留本局。')}}
function resetSelection() {selected=null; candidates=[]; choice=0}
function forSetup() {resetSelection(); if(cursor===0&&human()&&doc.setup!=='full'){selected=index('B5'); focusCell=selected}}
function setView(n) {cursor=n; resetSelection(); render()}
function add(m) {
  const next=advance(frames,m);
  doc.moves.push(compact(m)); frames.push(next); cursor=frames.length-1;
  resetSelection(); persist(); render();
}
function activate(n) {
  if(!human()) return;
  const f=frame();
  if(f.board[n]===f.side) {
    resetSelection(); selected=n; note(''); render(); return;
  }
  if(selected===null) {note('先选择己方棋子。');return}
  const dest=movesFrom(f.board,selected).filter(m=>m.to===n);
  if(!dest.length) {
    candidates=[]; choice=0; render();
    note('此处不能落子。空步须相邻，吃子须经过外环且沿途畅通。');
    return;
  }
  if(!dest[0].loops) {note(''); add(dest[0]);return}
  candidates=dest; choice=0;note('');render();
}
function svgPath(from,path) {
  let out='M'+xy(from).join(' ');
  for(const p of path) {
    const [x,y]=xy(p.to);
    out+=p.arc?' A'+p.arc.radius+' '+p.arc.radius+' 0 1 '+p.arc.sweep+' '+x+' '+y:' L'+x+' '+y;
  }
  return out;
}
const fixed=(()=>{
  let s='<defs><radialGradient id="j" cx="34%" cy="23%"><stop stop-color="#498276"/><stop offset="1" stop-color="#245648"/></radialGradient><radialGradient id="r" cx="34%" cy="23%"><stop stop-color="#c96b4d"/><stop offset="1" stop-color="#a24631"/></radialGradient></defs>';
  for(let i=0;i<6;i++) {
    s+='<path d="M0 '+i+' H5 M'+i+' 0 V5" fill="none" stroke="#a39a7b" stroke-width=".025"/>';
    s+='<text x="'+i+'" y="-2.31">'+'ABCDEF'[i]+'</text><text x="-2.31" y="'+i+'">'+(6-i)+'</text>';
  }
  for(const y of [0,5]) for(const x of [1,2,3,4]) {
    const n=y*6+x,p=edge(n,y?2:0);
    s+='<path d="'+svgPath(n,[p])+'" fill="none" stroke="'+(p.arc.radius===1?'#557967':'#ad8352')+'" stroke-width=".055"/>';
  }
  return s;
})();
let inspectedRoute = null;
let step = 0;
function syncRouteInspector() {
  const move = currentRoute();
  if (move !== inspectedRoute) {
    inspectedRoute = move;
    step = move?.path.length || 0;
  }
  $('walk').hidden = !move?.loops;
  if (!move?.loops) return;
  $('step').max = move.path.length;
  $('step').value = step;
  const prev = step < 2 ? move.from : move.path[step-2].to;
  const leg = move.path[step-1];
  const kind = leg?.arc ? corner[leg.arc.corner]+(leg.arc.radius===1?'内环':'外环') : '直线';
  const text = leg ? step+'/'+move.path.length+' · '+label(prev)+' → '+label(leg.to)+' · '+kind : '起点 · '+label(move.from);
  $('station').textContent = text;
  $('step').setAttribute('aria-valuetext',text);
}
$('step').oninput = () => {
  step = Number($('step').value);
  syncRouteInspector();
  paintBoard();
};
function paintBoard() {
  const f=frame(), moves=selected===null?[]:movesFrom(f.board,selected);
  const targets=new Set(moves.map(m=>m.to)), m=currentRoute();
  let s=fixed;
  if(m) {
    const visible = m.loops ? m.path.slice(0,step) : m.path;
    const d=svgPath(m.from,visible);
    s+='<path data-route="'+m.dir+'" d="'+d+'" fill="none" stroke="#fff3cb" stroke-width=".143" stroke-linejoin="round"/>';
    s+='<path d="'+d+'" fill="none" stroke="'+(m.loops?'#a84028':'#526f50')+'" stroke-width=".074" stroke-linejoin="round"/>';
    // Orientation on every straight leg; ring crossings remain visible underneath.
    let n=m.from;
    for(const p of visible) {
      if(!p.arc) {
        const [x,y]=xy(n),[tx,ty]=xy(p.to),a=Math.atan2(ty-y,tx-x)*180/Math.PI;
        s+='<path transform="translate('+((x+tx)/2)+' '+((y+ty)/2)+') rotate('+a+')" d="M-.065 -.073 L.045 0 L-.065 .073" stroke="#fff2d2" stroke-width=".035" fill="none"/>';
      }
      n=p.to;
    }
  }
  for(let n=0;n<36;n++){
    const [x,y]=xy(n),p=f.board[n], a=label(n);
    const target=candidates.length ? n===candidates[choice].to : targets.has(n);
    const alt=a+' '+(p?sideName[p]+'棋子':'空点')+(target?(p?' 可吃子':' 可移动'):'');
    s+='<g transform="translate('+x+' '+y+')" data-cell="'+n+'" role="button" aria-label="'+alt+'" tabindex="'+(n===focusCell?0:-1)+'">';
    s+='<rect x="-.49" y="-.49" width=".98" height=".98" fill="transparent"/>';
    if(p) {
      const jade=p==='J';
      s+='<circle cy=".033" r=".315" fill="#544b3342"/><circle r=".30" fill="url(#'+(jade?'j':'r')+')" stroke="'+(jade?'#193e31':'#7e3829')+'" stroke-width=".035"/>';
      s+='<circle r=".238" fill="none" stroke="#fae8b4" opacity=".6" stroke-width=".014"/>';
      s+=jade?'<path d="M0 -.083 L.077 0 0 .083 -.077 0Z" fill="#d5dfc0"/>':'<circle r=".072" stroke="#f5d5aa" stroke-width=".029" fill="none"/>';
    }else if(target){s+='<circle r=".105" fill="#728963" stroke="#f6f0db" stroke-width=".025"/>'}
    else{s+='<circle r=".039" fill="#898269"/>'}
    if(n===selected||(m&&n===m.from)) s+='<circle r=".38" fill="none" stroke="#976a12" stroke-width=".055"/>';
    if((target&&p)||(m?.loops&&m.to===n)) s+='<circle r=".395" fill="none" stroke="#a7452c" stroke-width=".055" stroke-dasharray=".13 .075"/>';
    s+='<circle class="focus" r=".46" fill="none"/></g>';
  }
  $('board').innerHTML=s;
}
function showRoute() {
  const m=currentRoute(),p=frame(), preview=!!candidates.length;
  const rt=$('routeText');
  if(m) {
    const title=preview?'路线预览':'上一步';
    rt.innerHTML='<div class="route-num">'+label(m.from)+' <span>→</span> '+label(m.to)+'</div><p>'+title+' · '+(m.loops?'向'+dirName[m.dir]+'出发，经'+ringNames(m).join('、')+'。':'相邻空点，普通一步。')+'</p>';
  }else {
    rt.innerHTML='<p>'+((!cursor&&doc.setup!=='full')?setups[doc.setup].note:'选择一枚己子，查看这枚棋子的合法落点。')+'</p><div class="legend"><span><i class="dot"></i>普通步</span><span><i class="ring"></i>可吃子</span></div>';
  }
  $('barTitle').textContent=preview?'预览 '+label(m.from)+' → '+label(m.to):p.result?resultTitle(p.result):!latest()?'正在复盘':selected!==null?'已选择 '+label(selected):'选择出发棋子';
  $('barInfo').textContent=preview?'向'+dirName[m.dir]+' · 经过 '+m.loops+' 环 · 路线 '+(choice+1)+'/'+candidates.length:p.result?p.result.text:!latest()?'可用棋谱逐手查看。':selected!==null?'点空位移动，点虚圈敌子预览。':'查看走法与可吃的敌子。';
  $('swap').hidden=candidates.length<=1; $('confirm').hidden=!preview;
}
function showHistory() {
  const pane=$('history'),prior=pane.scrollTop;
  pane.innerHTML=doc.moves.length?frames.slice(1).map((f,i)=>{
    const m=f.last,side=frames[i].side;
    return '<button class="hist '+(cursor===i+1?'selected':'')+'" data-ply="'+(i+1)+'"><span>'+String(i+1).padStart(2,'0')+'</span><i class="'+(side==='J'?'jade':'red')+'"></i>'+label(m.from)+' '+(m.loops?'×':'–')+' '+label(m.to)+'<small>'+(m.loops?m.loops+' 环':'移步')+'</small></button>';
  }).join(''):'<p class="empty">首手落定后，这里会记下路线。</p>';
  if(latest())pane.scrollTop=pane.scrollHeight;
  else{pane.scrollTop=prior;const el=pane.querySelector('.selected');if(el){const delta=el.getBoundingClientRect().top-pane.getBoundingClientRect().top;if(delta<0||delta+el.offsetHeight>pane.clientHeight)pane.scrollTop+=delta;}}
  $('cursor').textContent=cursor+' / '+doc.moves.length; $('first').disabled=$('prev').disabled=cursor===0;
  $('last').disabled=$('next').disabled=latest();
}
function render(){
  clearTimeout(timer);timer=null;
  const f=frame(), preset=setups[doc.setup];
  $('setupName').textContent=preset.title;$('setupType').textContent=preset.subtitle;
  $('modeMark').textContent=doc.mode==='local'?'同屏双人':'人机对弈';
  $('ply').textContent=latest()?'实况 · '+String(cursor).padStart(2,'0')+' 手':'复盘 · '+String(cursor).padStart(2,'0')+' 手';
  $('turn').textContent=f.result?resultTitle(f.result):sideName[f.side]+(human()?'行棋':latest()?'思考中':'行棋');
  $('turnStone').className='stone '+(f.result&&!f.result.winner?'none':(f.result?.winner||f.side)==='J'?'jade':'red');
  $('advice').textContent=f.result?f.result.text:!latest()?'复盘中。选择最后一手可返回当前棋局。':doc.mode==='solo'?(f.side==='J'?'你执青子，电脑执朱子。':'电脑正在比较你的应手。'):'双方轮流执子，每手移动或吃一子。';
  $('jc').textContent=f.board.filter(x=>x==='J').length;$('rc').textContent=f.board.filter(x=>x==='R').length;
  $('draw').hidden=doc.mode!=='local'||!latest()||!!f.result;
  syncRouteInspector(); paintBoard(); showRoute();showHistory();
  if(latest()&&!f.result&&doc.mode==='solo'&&f.side==='R'&&!$('dialog').open) {
    const epoch=serial;
    timer=setTimeout(()=>{if(serial!==epoch||frame()!==f||!latest()||$('dialog').open)return; const m=choose(f.board,'R',frames);if(m)add(m)},280);
  }
}
$('board').addEventListener('click',e=>{const point=e.target.closest('[data-cell]');if(point){focusCell=Number(point.dataset.cell);activate(focusCell)}});
$('board').addEventListener('keydown',e=>{
  const p=e.target.closest('[data-cell]');if(!p)return;
  const n=Number(p.dataset.cell),k=e.key;
  if(k===' '||k==='Enter'){e.preventDefault(); activate(n);$('board').querySelector('[data-cell="'+n+'"]').focus();return}
  const d=['ArrowUp','ArrowRight','ArrowDown','ArrowLeft'].indexOf(k);
  if(d<0)return;e.preventDefault();
  const [x,y]=xy(n),[dx,dy]=directions[d];
  focusCell=Math.max(0,Math.min(5,y+dy))*6+Math.max(0,Math.min(5,x+dx));
  p.tabIndex=-1;const dest=$('board').querySelector('[data-cell="'+focusCell+'"]');dest.setAttribute('tabindex','0');dest.focus();
});
$('swap').onclick=()=>{choice=(choice+1)%candidates.length;render()};
$('confirm').onclick=()=>{if(human()&&candidates[choice])add(candidates[choice])};
$('history').onclick=e=>{const b=e.target.closest('[data-ply]');if(b)setView(Number(b.dataset.ply))};
$('first').onclick=()=>setView(0);$('prev').onclick=()=>setView(Math.max(0,cursor-1));
$('next').onclick=()=>setView(Math.min(frames.length-1,cursor+1));$('last').onclick=()=>setView(frames.length-1);
function modal(title,body,accept,action,cancel=true) {
  clearTimeout(timer);dialogAction=action;
  $('dialogTitle').textContent=title;$('dialogBody').innerHTML=body;$('accept').textContent=accept;
  $('cancel').hidden=!cancel;$('dialog').returnValue='';$('dialog').showModal();
}
$('dialog').querySelector('.close').onclick=()=>$('dialog').close('cancel');
$('dialog').addEventListener('close',()=>{const fn=dialogAction;dialogAction=null;if($('dialog').returnValue==='accept'&&fn)fn();render()});
$('rules').onclick=()=>modal('苏拉卡尔塔棋规','<p><b>移步</b>　沿直线或斜线走向相邻的一个空点。</p><p><b>吃子</b>　横行或竖行出发，沿切线至少经过一环。经过空交点保持直行，可以穿过已经腾空的起点。第一个遇到的棋子须为敌子，落在对方的位置。吃子由棋手选择。</p><p><b>结束</b>　吃光对手或使对手无合法走法即胜。本机约定同局面同走方第三次出现，或连续 80 手无吃子时和棋。同屏双人也可和议。</p><p><b>键盘</b>　Tab 进入棋盘，方向键定位，回车或空格选点。</p>','回到棋盘',null,false);
$('newgame').onclick=()=>modal('开一盘新棋','<label class="field">开局<select id="start">'+Object.entries(setups).map(([k,s])=>'<option value="'+k+'" '+(k===doc.setup?'selected':'')+'>'+s.title+' · '+s.subtitle+'</option>').join('')+'</select></label><label class="field">对手<select id="opponent"><option value="local">同屏双人</option><option value="solo" '+(doc.mode==='solo'?'selected':'')+'>电脑 · 执朱</option></select></label><p>新局会替换当前自动存档。想保留本局，可先导出棋谱。</p>','开始棋局',()=>{
  serial++;doc=game($('start').value,$('opponent').value);frames=[initial(doc.setup)];cursor=0;forSetup();note('');persist();
});
$('draw').onclick=()=>modal('提出和议','<p>'+sideName[frame().side]+'提议和棋。请另一位棋手决定是否接受。</p>','同意和棋',()=>{
  doc.agreement=true;frames=replay(doc);resetSelection();persist();
});
$('save').onclick=()=>{
  const data=JSON.stringify(doc,null,2),a=document.createElement('a');
  const url=URL.createObjectURL(new Blob([data],{type:'application/json'}));
  a.href=url;a.download='loopward-'+doc.setup+'-'+doc.moves.length+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);note('已导出 '+doc.moves.length+' 手棋谱。');
};
$('open').onclick=()=>$('file').click();
$('file').onchange=async e=>{
  const f=e.target.files[0];e.target.value='';if(!f)return;
  try {
    if(f.size>180000)throw Error('文件超过棋谱大小限制。');
    const next=JSON.parse(await f.text()), restored=replay(next);
    serial++;doc=game(next.setup,next.mode);doc.moves=restored.slice(1).map(f=>compact(f.last));doc.agreement=next.agreement;
    frames=restored;cursor=frames.length-1;resetSelection();persist();render();note('已导入并复核 '+doc.moves.length+' 手。');
  }catch(err){note('导入失败。'+err.message)}
};
forSetup();render();note(initialNotice);

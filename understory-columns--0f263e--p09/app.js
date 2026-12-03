'use strict';
const R=Rules,L=Ledger,$=id=>document.getElementById(id);
const names={F:'冷杉',A:'琥珀',draw:'和局'};
const faces={
  F:'<path d="M20 4 9 16h6L6 25h11v5h6v-5h11l-9-9h6z"/>',
  A:'<circle cx="20" cy="17" r="7"/><path d="M20 2v4m0 22v4M4 17h5m22 0h5M9 6l3 3m16 16 4 4m0-23-4 4M8 29l4-4"/>'
};
const fresh=(mode='study',id=0)=>({mode,id,start:mode==='study'?R.arrangement(Studies[id].setup):R.start.slice(),first:'F',moves:[],partial:[]});
let game=fresh(),inspected=R.index('D4'),cursor=R.index('E3'),replay=null,variation=null,timer,completed=[],storageError='';
const localKey='understory-columns-v1';
function save(){
  try{localStorage.setItem(localKey,JSON.stringify({mode:game.mode,id:game.id,partial:game.partial,position:L.encode(game),completed}));}
  catch{storageError='浏览器未允许保存，棋谱仍可导出。';}
}
try{
  const stored=JSON.parse(localStorage.getItem(localKey));
  if(stored){
    const p=L.decode(stored.position);
    if(!['study','cpu','local','record'].includes(stored.mode)||!Number.isInteger(stored.id)||!Studies[stored.id])throw Error();
    if(stored.mode==='study'&&(R.key(p.start,p.first)!==R.key(R.arrangement(Studies[stored.id].setup),'F')))throw Error();
    game={...p,mode:stored.mode,id:stored.id,partial:[]};
    const base=L.state(p.start,p.first,p.moves),partial=stored.partial;
    if(Array.isArray(partial)&&R.legal(base.b,base.s).some(m=>matches(m,partial)&&partial.length<m.length))game.partial=partial;
    completed=Array.isArray(stored.completed)?stored.completed.filter(i=>Number.isInteger(i)&&Studies[i]):[];
    cursor=game.partial.at(-1)??cursor;inspected=cursor;
  }
}catch{storageError='旧存档无法读取，已打开第一题。';}
function matches(m,p){return m.length>=p.length&&p.every((n,k)=>m[k]===n);}
function live(){
  const base=L.state(game.start,game.first,game.moves);
  const end=R.result(base.b,base.s,base.seen),study=game.mode==='study',limit=study?Studies[game.id].plies:Infinity;
  const missed=study&&(game.moves.length>=limit&&end!=='F'||end&&end!=='F');
  return {...base,shown:game.partial.length>1?R.apply(base.b,game.partial):base.b,end,missed,done:Boolean(end||missed),paths:R.legal(base.b,base.s)};
}
const activeCpu=x=>!x.done&&x.s==='A'&&['cpu','study'].includes(game.mode);
function stack(s){
  const n=Math.min(4,s.length);
  let inner='';
  for(let i=n-1;i>=0;i--)inner+='<span class="disc '+s[i]+'" style="--layer:'+i+'">'+(i===0?'<svg class="sigil" viewBox="0 0 40 34" aria-hidden="true">'+faces[s[0]]+'</svg>':'')+'</span>';
  return '<span class="stack" aria-hidden="true">'+inner+(s.length>1?'<span class="count">'+s.length+'</span>':'')+'</span>';
}
function inspect(b){
  const s=b[inspected];
  for(const button of $('board').querySelectorAll('.cell'))button.classList.toggle('inspected',Number(button.dataset.cell)===inspected);
  $('site').textContent=R.coord(inspected)+' / '+(s.length?s.length+' 层':'空格');
  $('layers').innerHTML=s?'<div class="sample-stack">'+stack(s)+'</div><ol class="level-list">'+[...s].map((f,j)=>'<li><i class="mark '+f+'"></i>'+names[f]+'<small>'+(j===0?'冠片 · 控制方':j===s.length-1?'底片':'第 '+(j+1)+' 层')+'</small></li>').join('')+'</ol>':'<p>此格为空。选择一根棋柱查看各层。</p>';
}
function action(container,label,fn,primary=false){
  const b=document.createElement('button');b.textContent=label;if(primary)b.className='primary';b.onclick=fn;container.append(b);return b;
}
const narrow=window.matchMedia('(max-width:700px)');
function placeCapture(){
  $(narrow.matches?'mobile-capture':'desktop-capture').append($('capture'));
}
narrow.addEventListener('change',placeCapture);placeCapture();
function showCapture(frame){
  const box=$('capture');box.hidden=!frame||frame.over==null;box.replaceChildren();
  if(box.hidden)return;
  const over=frame.over,prior=frame.before[over],now=frame.b[over];
  const head=document.createElement('div');head.className='sectionhead';
  const title=document.createElement('h3');title.textContent=R.coord(over)+' · '+(frame.changed?'原柱易主':now?'原柱留守':'原柱移空');
  const route=document.createElement('small');route.textContent=R.coord(frame.from)+' × '+R.coord(frame.to);
  head.append(title,route);box.append(head);
  const info=document.createElement('p');
  info.textContent='取下'+names[prior[0]]+'冠片，垫入 '+R.coord(frame.to)+' 柱底。'+(now?'原地露出'+names[now[0]]+'。':'原格已空。');box.append(info);
  function row(label,stack){
    const line=document.createElement('div');line.className='layer-row';
    const name=document.createElement('span');name.textContent=label;line.append(name);
    const seq=document.createElement('div');seq.className='chipseq';seq.setAttribute('aria-label',label+'，从顶到底：'+([...stack].map(f=>names[f]).join('、')||'空柱'));
    for(const f of stack){const mark=document.createElement('i');mark.className='mark '+f;mark.title=names[f];seq.append(mark);}
    if(!stack)seq.textContent='空格';line.append(seq);box.append(line);
  }
  const key=document.createElement('small');key.className='orientation';key.textContent='冠片 → 底片';box.append(key);
  row(R.coord(over)+' 取前',prior);row(R.coord(over)+' 取后',now);row(R.coord(frame.to)+' 落柱',frame.b[frame.to]);
}
function startReplay(){variation=null;replay=0;render();}
function replayMenus(a,x,frame){
  if(!game.moves.length)return;
  const turn=variation?.turn||Math.max(1,frame.turn);
  const first=x.frames.findIndex(f=>f.turn===turn);
  function menu(label,opts,value,onchange){
    const group=document.createElement('label');group.className='replay-select';group.textContent=label;
    const select=document.createElement('select');
    opts.forEach(([v,t])=>select.add(new Option(t,String(v))));select.value=String(value);
    select.onchange=()=>onchange(Number(select.value));group.append(select);a.append(group);
  }
  menu('跳到手数',[[0,'开局'],...game.moves.map((m,i)=>[i+1,'第 '+(i+1)+' 手 · '+L.pathId(m)])],variation?turn:frame.turn,n=>{
    variation=null;replay=n?x.frames.findIndex(f=>f.turn===n):0;render();
  });
  const base=x.frames[first-1],actual=game.moves[turn-1];
  const legal=R.legal(base.b,base.s);
  const chosen=variation?.path||actual;
  const ix=legal.findIndex(m=>L.pathId(m)===L.pathId(chosen));
  menu('比较第 '+turn+' 手的合法路径',legal.map((m,i)=>[i,(L.pathId(m)===L.pathId(actual)?'实战 · ':'变化 · ')+L.pathId(m)]),ix,i=>{
    const next=legal[i];
    variation=L.pathId(next)===L.pathId(actual)?null:{turn,path:next};
    replay=first;render();
  });
  if(variation)action(a,'返回实战走法',()=>{variation=null;replay=first;render();});
}
function render(restoreFocus=false){
  clearTimeout(timer);
  const x=live(),review=replay!==null;
  const viewed=review&&variation?L.state(game.start,game.first,[...game.moves.slice(0,variation.turn-1),variation.path]):x;
  const frame=review?viewed.frames[replay]:null,b=frame?frame.b:x.shown,p=game.partial;
  const last=frame||(p.length>1?L.segment(R.apply(x.b,p.slice(0,-1)),p.at(-2),p.at(-1),x.s,game.moves.length+1,p.length-1,null):x.frames.at(-1));
  const options=x.paths.filter(m=>matches(m,p)),locked=review||x.done||activeCpu(x)||game.mode==='record',
    targets=p.length?new Set(options.map(m=>m[p.length])):new Set(),
    sources=new Set(x.paths.map(m=>m[0])),jump=x.paths.some(m=>Math.abs(m[0]%5-m[1]%5)===2);
  $('studies').classList.toggle('current',game.mode==='study'&&!review);
  $('matches').classList.toggle('current',['cpu','local'].includes(game.mode)&&!review);
  $('records').classList.toggle('current',review||game.mode==='record');
  const root=$('board');root.replaceChildren();
  b.forEach((s,i)=>{
    const cell=document.createElement(i%2?'div':'button');
    if(i%2){cell.className='pale';root.append(cell);return;}
    cell.className='cell';cell.dataset.cell=i;cell.tabIndex=i===cursor?0:-1;
    if(!locked){
      if(!p.length&&sources.has(i))cell.classList.add('source');
      if(targets.has(i))cell.classList.add('target');
      if(p.at(-1)===i)cell.classList.add('selected');
    }
    if(frame?.to===i)cell.classList.add('last');
    cell.setAttribute('aria-label',R.coord(i)+'，'+(s?[...s].map(f=>names[f]).join('、'):'空格')+(cell.classList.contains('target')?'，可落子':''));
    cell.innerHTML=(s?stack(s):'')+'<span class="inspect-tag" aria-hidden="true">'+R.coord(i)+'</span>';
    if(last?.over===i){
      cell.classList.add('crossed');
      const flag=document.createElement('span');flag.className='capture-tag';flag.textContent=last.changed?'易主':'取顶';cell.append(flag);
    }
    cell.onfocus=()=>{cursor=i;inspected=i;inspect(b);for(const q of root.querySelectorAll('button'))q.tabIndex=q===cell?0:-1;};
    cell.onkeydown=e=>{
      const row=Math.floor(i/5),col=i%5;
      let n=i;
      if(e.key==='ArrowRight'||e.key==='ArrowLeft'){
        const v=i+(e.key==='ArrowRight'?2:-2);if(Math.floor(v/5)===row)n=v;
      }else if(e.key==='ArrowDown'||e.key==='ArrowUp'){
        const r=row+(e.key==='ArrowDown'?1:-1);
        if(r>=0&&r<5)n=5*r+(col===4?col-1:col+1);
      }else if(e.key==='Escape'&&p.length===1){game.partial=[];save();render(true);return;}else return;
      e.preventDefault();root.querySelector('[data-cell="'+n+'"]')?.focus();
    };
    cell.onclick=()=>{inspected=cursor=i;
      if(!locked&&targets.has(i)){
        game.partial.push(i);
        const done=x.paths.find(path=>matches(path,game.partial)&&path.length===game.partial.length);
        if(done){game.moves.push(done);game.partial=[];}
      }else if(!locked&&p.length<=1&&sources.has(i)){game.partial=p.length===1&&p[0]===i?[]:[i];}
      save();render(true);
    };
    root.append(cell);
  });
  const study=Studies[game.id],a=$('actions');a.replaceChildren();
  const playback=$('playback');playback.replaceChildren();playback.hidden=!review;
  showCapture(last);
  if(review){
    $('chapter').textContent=variation?'变化回放 / VARIATION':'棋谱回放 / REPLAY';$('progress').textContent=replay+' / '+(viewed.frames.length-1);
    $('name').textContent='逐跳复盘';$('en').textContent='Move Ledger';$('tip').textContent=frame.turn?'第 '+frame.turn+' 手 · 第 '+frame.part+' / '+frame.length+' 段 · '+frame.text:'开局 · 选择下一步或直接跳到指定手数。';
    $('objective').textContent='第 '+frame.turn+' 手 · '+names[frame.s]+'执棋';
    const floor=variation?x.frames.findIndex(f=>f.turn===variation.turn):0;
    action(playback,'← 上一步',()=>{replay--;render();}).disabled=replay<=floor;
    action(playback,'下一步 →',()=>{replay++;render();},true).disabled=replay===viewed.frames.length-1;
    action(playback,'返回棋局',()=>{replay=null;variation=null;render();});
    replayMenus(a,x,frame);
  }else{
    const isStudy=game.mode==='study';
    $('chapter').textContent=isStudy?'残局手册 / FIELD STUDY':game.mode==='cpu'?'人机对弈 / MATCH':game.mode==='record'?'导入棋谱 / ARCHIVE':'双人对弈 / MATCH';
    $('progress').textContent=isStudy?String(game.id+1).padStart(2,'0')+' / 06':(x.done||game.mode==='record'?'已走 '+game.moves.length:'第 '+(game.moves.length+1))+' 手';
    $('name').textContent=isStudy?study.name:game.mode==='record'?'棋谱终盘':'林间对局';
    $('en').textContent=isStudy?study.en:game.mode==='record'?'Imported Match':'Open Woodland';
    $('tip').textContent=isStudy?study.tip:game.mode==='cpu'?'你执冷杉。琥珀由搜索三手的电脑执棋。':game.mode==='local'?names[game.first]+'先行，双方轮流执棋。困住对手即可获胜。':'此处显示棋谱最后的局面。可从开局逐跳查看。';
    $('objective').textContent=isStudy?'目标 · 冷杉在 '+Math.ceil(study.plies/2)+' 个自己的回合内取胜。':'同一柱序及执棋方已出现 '+(x.seen.get(R.key(x.b,x.s))||1)+' 次，第三次即和局。';
    if(x.done&&isStudy){
      if(x.end==='F'&&!x.missed){if(!completed.includes(game.id)){completed.push(game.id);save();}
        if(game.id<5)action(a,'下一题 →',()=>begin('study',game.id+1),true);else action(a,'查看手册',studies,true);
      }else action(a,'重试这题',()=>begin('study',game.id),true);
    }
    if(game.mode==='record'&&!x.done)action(a,'接续双人对局',()=>{game.mode='local';save();render();});
  }
  $('board-review').hidden=review||!(x.done||game.mode==='record');
  $('turn').textContent=review?'回放 · 第 '+frame.turn+' 手':x.missed?'未达残局目标':x.end?x.end==='draw'?'三次重复 · 和局':names[x.end]+'获胜':names[x.s]+(activeCpu(x)?'思考中…':'执棋');
  const note=review?frame.text:x.missed?'回合用尽或冷杉失势，可以重试这题。':x.end?x.end==='draw'?'相同局面第三次出现，本局和棋。':names[R.other(x.end)]+'已无合法走法，'+names[x.end]+'胜出。':game.mode==='record'?'选择“逐跳回放”读谱。':activeCpu(x)?'琥珀正在选择应手。':p.length>1?'必须续跳 · 选择圆环落点，继续同一根柱。':p.length?'已选 '+R.coord(p[0])+' · 点击圆环落点。':(jump?'有吃必吃':'斜向移动')+' · 选择虚线框内的'+names[x.s]+'柱。';
  $('guide').textContent=note+(storageError?' '+storageError:'');
  $('undo').disabled=review||game.mode==='record'||(!p.length&&!game.moves.length);
  $('restart').disabled=review||game.mode==='record';
  inspect(b);
  if(restoreFocus)root.querySelector('[data-cell="'+cursor+'"]')?.focus({preventScroll:true});
  if(!review&&activeCpu(x))timer=setTimeout(()=>{
    const depth=game.mode==='study'?Math.max(1,Studies[game.id].plies-game.moves.length):3;
    const m=R.choice(x.b,x.s,x.seen,depth);game.moves.push(m);inspected=m.at(-1);save();render();
  },380);
}
function begin(mode,id=0){
  game=fresh(mode,id);replay=null;variation=null;cursor=R.legal(game.start,game.first)[0][0];inspected=mode==='study'&&id===0?R.index('D4'):cursor;
  $('dialog').close();save();render();
}
function modal(title){
  const content=$('content');content.replaceChildren();$('dialog-title').textContent=title;
  if(!$('dialog').open)$('dialog').showModal();return content;
}
function simpleMenu(title){const el=document.createElement('div');el.className='menu';modal(title).append(el);return el;}
function studies(){
  const m=simpleMenu('残局手册 · '+completed.length+' / 6');
  Studies.forEach((p,i)=>{
    const b=document.createElement('button');b.className='menubtn';b.innerHTML='<i>'+String(i+1).padStart(2,'0')+'</i><strong>'+p.name+'</strong><em>'+(completed.includes(i)?'已解 ✓':Math.ceil(p.plies/2)+' 回合')+'</em>';b.onclick=()=>begin('study',i);m.append(b);
  });
}
$('studies').onclick=studies;
$('matches').onclick=()=>{const m=simpleMenu('开始自由对弈');action(m,'双人同屏 · 轮流落子',()=>begin('local'),true);action(m,'挑战电脑 · 你执冷杉',()=>begin('cpu'));};
$('rules').onclick=()=>{
  const c=modal('林间棋规');c.className='dtext';c.innerHTML='<p><b>胜负</b>　轮到对手时，若对手没有合法走法，你便获胜。冷杉先行。</p><p><b>棋柱</b>　冠片决定整根柱的归属。树形是冷杉，日纹是琥珀。斜向相邻的空深格都可以落子，双方始终可朝四个斜向移动。</p><p><b>跳吃</b>　隔着敌柱有空格时必须跳过去，只拿走它的冠片，垫到自己柱的最底下。余柱原地立即按新冠片归属。</p><p><b>续跳</b>　同一根柱还有跳法就必须继续，在分岔处自己选路。一手内每根敌柱最多跳过一次，无升变。</p><p><b>和局</b>　每手结束，若同一方执棋且全盘所有层序第三次相同，立即和棋。开局算第一次。</p><p><b>键盘</b>　Tab 进入棋盘，方向键逐格检查柱序，回车或空格选柱与落点。Esc 取消尚未起跳的选择。</p>';
};
$('close').onclick=()=>$('dialog').close();
$('board-review').onclick=startReplay;
$('restart').onclick=()=>{
  game.moves=[];game.partial=[];replay=null;
  cursor=R.legal(game.start,game.first)[0]?.[0]??R.cells[0];
  inspected=game.mode==='study'&&game.id===0?R.index('D4'):cursor;
  save();render();
};
$('undo').onclick=()=>{
  if(game.partial.length)game.partial=[];
  else{game.moves.pop();if(['cpu','study'].includes(game.mode)&&game.moves.length%2)game.moves.pop();}
  save();render();
};
function loadRecord(data){
  const g=L.decode(data);game={...g,mode:'record',id:0,partial:[]};replay=0;variation=null;inspected=cursor=g.moves[0]?.[0]??R.cells[0];save();$('dialog').close();render();
}
$('records').onclick=()=>{
  const c=simpleMenu('棋谱');
  action(c,'回放当前棋局',()=>{$('dialog').close();startReplay();});
  action(c,'读入新手棋谱 · 林间第一局（20 手）',()=>loadRecord(SampleMatch));
  const desc=document.createElement('small');desc.textContent='导出包含初始层序及所有完整回合。';c.append(desc);
  action(c,'下载当前棋谱 JSON',()=>{
    const blob=new Blob([JSON.stringify(L.encode(game),null,2)],{type:'application/json'}),url=URL.createObjectURL(blob);
    const a=document.createElement('a');a.href=url;a.download='understory-match.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  });
  const area=document.createElement('textarea');area.setAttribute('aria-label','粘贴棋谱 JSON');area.placeholder='粘贴 understory/1 棋谱 JSON';c.append(area);
  const err=document.createElement('div');err.id='record-error';err.setAttribute('role','alert');
  action(c,'导入粘贴的棋谱',()=>{try{loadRecord(JSON.parse(area.value));}catch(e){err.textContent=e instanceof SyntaxError?'无法解析 JSON，请检查棋谱。':e.message;}});
  const label=document.createElement('label');label.textContent='或打开本地 JSON 文件 ';const file=document.createElement('input');file.type='file';file.accept='.json,application/json';label.append(file);c.append(label,err);
  file.onchange=async()=>{try{if(!file.files[0])return;if(file.files[0].size>131072)throw Error('文件超过 128 KiB。');loadRecord(JSON.parse(await file.files[0].text()));}catch(e){err.textContent=e instanceof SyntaxError?'文件不是有效 JSON。':e.message;}};
};
render();

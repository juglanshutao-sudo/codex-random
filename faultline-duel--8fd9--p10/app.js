'use strict';
const E=Faultline, $=id=>document.getElementById(id);
const names=['砂岩','页岩','玄武岩'], materials=['sandstone','shale','basalt'];
const letter=r=>String.fromCharCode(65+r), pad=n=>String(n).padStart(2,'0');
const SAVE='faultline.duel.session.v1', MARK='faultline.duel.campaign.v1';
let game=E.create(), selected=null, cursor=null, timer=0, stamp=[], message='';
try {
  const raw=localStorage.getItem(SAVE);
  if(raw) game=E.validate(JSON.parse(raw));
} catch {message='旧存档无法校验，已打开初始勘区。可在棋谱中导入备份。';}
try {
  const data=JSON.parse(localStorage.getItem(MARK));
  if(Array.isArray(data)) stamp=data.filter(n=>[0,1,2].includes(n));
} catch {}
function save() {
  try {localStorage.setItem(SAVE,JSON.stringify(game)); $('saveState').textContent='已在本机保存';}
  catch {$('saveState').textContent='本机存储不可用，可导出棋谱';}
}
function who(turn) {return game.mode==='duo' ? ['甲方','乙方'][turn%2] : ['你','岩相棋手'][turn%2];}
function resetView() {selected=null;cursor=null;message='';clearTimeout(timer);}
function visible() {return cursor===null ? game : {...game,moves:game.moves.slice(0,cursor)};}
function aiTurn() {return game.mode==='solo' && game.moves.length%2===1;}
function rec(move,i) {
  const prev={...game,moves:game.moves.slice(0,i)};
  const match=E.moves(prev).find(m=>m.r===move.r && m.x===move.x);
  return {label:letter(move.r)+'·'+pad(move.x), split:(move.x-match.lo)+' + '+(match.hi-move.x)};
}
function buildRow(row,legal,canPlay) {
  const sample=row[0], r=sample.r, n=sample.n;
  const section=document.createElement('section');
  section.className='specimen';
  const segments=row.map(s=>s.hi-s.lo).join(' + ');
  section.innerHTML='<div class="spec-head"><b><span class="letter">'+letter(r)+'</span>'+names[r]+'岩芯</b><small>'+segments+' 格</small></div>';
  const rock=document.createElement('div'); rock.className='rock'; rock.setAttribute('role','group'); rock.setAttribute('aria-label',letter(r)+'号岩芯切口');
  for(const seg of row) {
    const piece=document.createElement('div'), span=seg.hi-seg.lo;
    piece.className='piece';piece.style.left='calc('+seg.lo/n*100+'% + '+(seg.lo?3:0)+'px)';
    piece.style.width='calc('+span/n*100+'% - '+((seg.lo?3:0)+(seg.hi<n?3:0))+'px)';
    piece.style.backgroundImage='url(assets/'+materials[r]+'.webp)';
    piece.style.backgroundSize=(n/span*100)+'% 100%';
    piece.style.backgroundPosition=(n===span?0:seg.lo/(n-span)*100)+'% center';
    rock.append(piece);
  }
  const tag=(x,v)=>{const e=document.createElement('span');e.className='rockend';e.textContent=v;e.style.left=x/n*100+'%';rock.append(e);};
  tag(0,'0');tag(n,n);
  for(let x=1;x<n;x++) {
    const match=legal.find(m=>m.r===r && m.x===x);
    const used=row.some(s=>s.lo===x);
    const type=match?'open':used?'used':sample.locks.includes(x)?'lock':'short';
    const button=document.createElement('button');
    button.className='marker '+type;button.style.left=x/n*100+'%';
    button.style.setProperty('--hit','min(44px, '+(98/n)+'%)');
    button.disabled=!match || !canPlay;
    button.dataset.r=r;button.dataset.x=x;
    const description=match?'可切，分为 '+(x-match.lo)+' 和 '+(match.hi-x)+' 格':used?'已断开':type==='lock'?'固结禁切':'子段长度不足';
    button.setAttribute('aria-label',letter(r)+' 岩缝 '+x+'，'+description);
    button.title=letter(r)+'·'+pad(x)+' '+description;
    button.innerHTML='<i class="scratch"></i><span class="num">'+(type==='lock'?'×':used?'∥':x)+'</span>';
    if(match) button.addEventListener('click',()=>select(match,true));
    rock.append(button);
  }
  section.append(rock);return section;
}
function select(move,focus=false) {
  selected=move; message='';selectionView();
  if(focus) document.querySelector('.marker.selected')?.focus({preventScroll:true});
}
function selectionView() {
  const v=visible(), legal=E.moves(v), ended=!legal.length, waiting=aiTurn() && cursor===null && !ended;
  document.querySelectorAll('.marker.open').forEach(b=>{
    const active=!!selected && Number(b.dataset.r)===selected.r && Number(b.dataset.x)===selected.x;
    b.classList.toggle('selected',active);b.setAttribute('aria-pressed',active);
  });
  const player=who(v.moves.length), winner=who(Math.max(0,v.moves.length-1));
  $('turn').textContent=cursor!==null?'棋谱复盘':ended?'对局结束':waiting?'棋手思考中':player==='你'?'轮到你落子':'轮到'+player;
  $('selection').textContent=ended?winner+'获胜':waiting?'岩相棋手正在选缝':selected?letter(selected.r)+'·'+pad(selected.x)+'　'+(selected.x-selected.lo)+' 格 + '+(selected.hi-selected.x)+' 格':'选择一条可切岩缝';
  $('instruction').textContent=ended?'已无合法切口，最后切割者获胜。':waiting?'对手会优先留下必败局面。':selected?'确认后，双方交换回合。':'点选标有下划线的编号，预览分裂。';
  const nextArea=ended && game.mode==='solo' && game.moves.length%2===1 && game.level<2;
  $('commit').innerHTML=ended?(nextArea?'进入下一勘区 →':'再来一局 ↗'):'确认切割 <span aria-hidden="true">↗</span>';
  $('commit').disabled=!(ended || (selected && !waiting));$('hint').disabled=ended || waiting;
  $('message').textContent=message;$('message').hidden=!message;
}
function render() {
  const v=visible(), legal=E.moves(v), canPlay=cursor===null && !aiTurn(), s=E.sections[game.level];
  $('sampleid').textContent='勘区 '+pad(game.level+1)+' / '+s.name;
  $('site').textContent=s.name+' · #'+game.seed;
  $('opponent').textContent=game.mode==='solo'?'岩相棋手（最优）':'同屏双人';
  $('minsize').textContent='两侧各 ≥ '+s.min+' 格';
  const rows=$('rows');rows.replaceChildren(...E.segments(v).map(row=>buildRow(row,legal,canPlay)));
  $('count').textContent='共 '+v.moves.length+' 手';
  const log=$('log');log.replaceChildren();
  if(!v.moves.length) {const li=document.createElement('li');li.className='empty';li.textContent='岩芯完整，等待第一手切割。';log.append(li);}
  v.moves.slice(-3).forEach((m,j,list)=>{
    const i=v.moves.length-list.length+j,entry=rec(m,i),li=document.createElement('li');
    li.innerHTML='<span>'+pad(i+1)+'　'+who(i)+'　'+entry.label+'</span><b>'+entry.split+'</b>';
    log.append(li);
  });
  $('review').disabled=!game.moves.length;
  $('control').hidden=cursor!==null;$('replayBar').hidden=cursor===null;
  if(cursor!==null) {
    $('replayState').textContent='复盘 · 第 '+cursor+' / '+game.moves.length+' 手';
    const last=v.moves.at(-1);
    const moveLabel=last?rec(last,cursor-1).label:'';
    $('replayCaption').textContent=!legal.length && last
      ? who(cursor-1)+'在 '+moveLabel+' 切下最后一刀。'+who(cursor)+'没有合法切口，'+who(cursor-1)+'获胜。'
      : last?who(cursor-1)+'切开 '+moveLabel+'。还有 '+legal.length+' 个合法切口。':'初始剖面，共 '+legal.length+' 个合法切口。';
    $('prev').disabled=cursor===0;$('next').disabled=cursor===game.moves.length;
  }
  $('studyEntry').hidden=legal.length!==0;
  selectionView();
}
function markWin() {
  if(E.moves(game).length || game.mode!=='solo' || game.moves.length%2!==1 || game.seed!==E.sections[game.level].seed || stamp.includes(game.level)) return;
  stamp.push(game.level);
  try {localStorage.setItem(MARK,JSON.stringify(stamp));} catch {}
}
function doMove(move) {
  game=E.play(game,move.r,move.x);selected=null;message='';save();markWin();render();scheduleAI();
}
function scheduleAI() {
  clearTimeout(timer);
  if(cursor!==null || !aiTurn() || !E.moves(game).length || $('dialog').open) return;
  timer=setTimeout(()=>{if(cursor===null && aiTurn() && !$('dialog').open){const move=E.best(game);if(move) doMove(move);}},520);
}
function newGame(level,seed,mode) {
  resetView();game=E.create(level,seed,mode);save();render();scheduleAI();
}
$('commit').onclick=()=>{
  if(!E.moves(game).length) {
    const advance=game.mode==='solo' && game.moves.length%2===1 && game.level<2;
    newGame(advance?game.level+1:game.level,advance?E.sections[game.level+1].seed:game.seed,game.mode);return;
  }
  if(selected && !aiTurn() && cursor===null) doMove(selected);
};
$('hint').onclick=()=>{
  const score=E.value(game), move=E.best(game);
  if(!move || aiTurn() || cursor!==null)return;
  select(move);
  message=score?'策略提示：此刀使全局 SG 异或值从 '+score+' 变为 0，对手无法强制获胜。':'策略提示：当前异或值为 0，对方最优应对即可取胜。已选中一种合法切法。';
  selectionView();
};
document.addEventListener('keydown',event=>{
  if(!event.target.classList.contains('marker') || !['ArrowLeft','ArrowRight','ArrowDown','ArrowUp'].includes(event.key)) return;
  event.preventDefault();
  const all=[...document.querySelectorAll('.marker.open:not(:disabled)')], i=all.indexOf(event.target);
  if(i<0)return;
  const n=all[(i+(['ArrowLeft','ArrowUp'].includes(event.key)?-1:1)+all.length)%all.length];
  n.focus();
});
function modal(title,html) {
  clearTimeout(timer);$('dialog').classList.remove('study-dialog');$('dialogTitle').textContent=title;$('dialogBody').innerHTML=html;
  if(!$('dialog').open) $('dialog').showModal();
}
$('dismiss').onclick=()=>$('dialog').close();
$('dialog').addEventListener('close',scheduleAI);
$('rules').onclick=()=>{
  const min=E.sections[game.level].min;
  modal('玩法手册','<ol class="guide"><li><b>先选一条缝。</b> 两人轮流从任一岩芯下方选择带下划线的编号。× 表示固结，不能切。</li><li><b>检查两侧长度。</b> 刀口两侧的新岩段都要至少 '+min+' 格。选缝后会显示两段长度，确认才算落子。</li><li><b>留下最后一刀。</b> 轮到对方时，如果所有岩段都无法切割，你就获胜。</li></ol><p class="note">键盘操作：Tab 切换控件，方向键浏览岩缝，Enter 或空格选择。然后移至「确认切割」。</p><div class="modal-actions"><button class="primary" id="try">试选一条岩缝</button></div>');
  $('try').onclick=()=>{ $('dialog').close();if(cursor===null && !aiTurn() && E.moves(game).length) select(E.moves(game)[0],true); };
};
$('choose').onclick=()=>{
  modal('选择勘区','<form id="setup" class="fields"><label>勘区<select id="level">'+E.sections.map((s,i)=>'<option value="'+i+'">'+pad(i+1)+' · '+s.name+(stamp.includes(i)?'　已勘毕':'')+'</option>').join('')+'</select></label><label>对弈模式<select id="mode"><option value="solo">单人 · 最优棋手</option><option value="duo">双人 · 同屏轮流</option></select></label><label>局号<input id="seed" type="number" inputmode="numeric" required min="0" max="999999" step="1"></label><p class="note" id="setupnote"></p><div class="modal-actions"><button type="button" id="random">随机局号</button><button type="submit" class="primary">开始新局 ↗</button></div></form>');
  $('level').value=game.level;$('mode').value=game.mode;$('seed').value=game.seed;
  const describe=()=>{const s=E.sections[Number($('level').value)];$('setupnote').textContent='标准局号 '+s.seed+'，'+s.sizes.length+' 条岩芯，子段至少 '+s.min+' 格。单人赢得标准局即可留下勘毕记录。新局将替换当前对局。';};
  describe();$('level').onchange=()=>{$('seed').value=E.sections[Number($('level').value)].seed;describe();};
  $('random').onclick=()=>{$('seed').value=Math.floor(Math.random()*1000000);};
  $('setup').onsubmit=event=>{event.preventDefault();const level=Number($('level').value),seed=$('seed').valueAsNumber,mode=$('mode').value;$('dialog').close();newGame(level,seed,mode);};
};
function enterReplay() {resetView();cursor=0;if($('dialog').open)$('dialog').close();render();$('next').focus({preventScroll:true});}
$('prev').onclick=()=>{if(cursor>0){cursor--;render();}};
$('next').onclick=()=>{if(cursor<game.moves.length){cursor++;render();}};
$('live').onclick=()=>{cursor=null;message='';render();scheduleAI();};
$('review').onclick=enterReplay;
$('replays').onclick=()=>{
  const lines=game.moves.map((m,i)=>{const t=rec(m,i);return '<li>'+who(i)+'　'+t.label+'　→　'+t.split+' 格</li>';}).join('');
  modal('对局棋谱','<p class="note">'+E.sections[game.level].name+' · 局号 '+game.seed+' · 共 '+game.moves.length+' 手</p>'+(lines?'<ol class="entrylist">'+lines+'</ol>':'<p>还没有切割记录。</p>')+'<div class="modal-actions"><button id="playback" class="primary">从头复盘</button><button id="export">导出棋谱</button><button id="import">导入棋谱</button><input hidden type="file" id="file" accept=".json,application/json"></div><p id="ioState" class="note" role="status">导入后会替换当前对局；每一手都将重新验证。</p>');
  $('playback').disabled=!game.moves.length;$('playback').onclick=enterReplay;
  $('export').onclick=()=>{
    const blob=new Blob([JSON.stringify(game,null,2)],{type:'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');
    a.href=url;a.download='faultline-'+game.seed+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),5000);$('ioState').textContent='棋谱已导出。';
  };
  $('import').onclick=()=>$('file').click();
  $('file').onchange=async event=>{
    const file=event.target.files[0]; if(!file)return;
    try {
      if(file.size>65536) throw Error('文件大于 64 KiB');
      const loaded=E.validate(JSON.parse(await file.text()));
      resetView();game=loaded;save();markWin();$('dialog').close();
      message='已逐手校验并载入 '+game.moves.length+' 手棋谱。';render();scheduleAI();
    } catch(error) {$('ioState').textContent='导入失败：'+error.message+'。当前对局已保留。';event.target.value='';}
  };
};
function moveName(m) {return letter(m.r)+'·'+pad(m.x);}
function studyFrame(sample,variant) {
  const {before,actual,alternative,index,startValue}=sample;
  const move=variant==='actual'?actual:alternative;
  const after=E.play(before,move.r,move.x);
  const score=E.value(after), replies=E.moves(after);
  const actor=who(index), opponent=who(index+1);
  const left=move.x-move.lo, right=move.hi-move.x;
  $('studyFrame').innerHTML='<div class="study-move"><b>'+moveName(move)+'　'+left+' 格 + '+right+' 格</b><span>局面值 '+startValue+' → '+score+'</span></div><div id="studyRock"></div><p id="studyReason"></p><div id="studyReplies"></div>';
  const illustration=buildRow(E.segments(after)[move.r],replies,false);
  illustration.querySelector('[data-x="'+move.x+'"]').classList.add('study-cut');
  $('studyRock').append(illustration);
  const proof=$('studyReplies');
  if (score!==0) {
    const counter=E.best(after);
    $('studyReason').textContent='这刀把必胜局面交给了'+opponent+'。对方可以切 '+moveName(counter)+'，将局面值从 '+score+' 变为 0。';
  } else if (!replies.length) {
    $('studyReason').textContent='这刀之后，'+opponent+'没有合法切口。'+actor+'切下最后一刀，立即获胜。';
  } else {
    $('studyReason').textContent='这刀保住了胜机。'+opponent+'还有 '+replies.length+' 种应对，每一种都让'+actor+'有办法继续控制最后一刀。';
    proof.innerHTML='<label for="studyReply">试算对方的下一手</label><select id="studyReply"></select><p id="studyAnswer" aria-live="polite"></p>';
    for (const [i,reply] of replies.entries()) $('studyReply').add(new Option(moveName(reply)+'　'+(reply.x-reply.lo)+' + '+(reply.hi-reply.x)+' 格',String(i)));
    const explain=()=>{
      const reply=replies[Number($('studyReply').value)], response=E.play(after,reply.r,reply.x), answer=E.best(response);
      const retained=E.play(response,answer.r,answer.x);
      $('studyAnswer').textContent=opponent+'切 '+moveName(reply)+' 后，'+actor+'可回切 '+moveName(answer)+'。'+(E.moves(retained).length?'局面值再次归零。':'对方再无合法切口，这就是最后一刀。');
    };
    $('studyReply').onchange=explain;explain();
  }
  for(const button of document.querySelectorAll('[data-variant]')) button.setAttribute('aria-pressed',String(button.dataset.variant===variant));
}
$('studyOpen').onclick=()=>{
  const sample=E.lesson(game);if(!sample)return;
  const number=sample.index+1, actor=who(sample.index);
  const summary=sample.missed?'首次错过胜机':'双方都守住了已有胜机';
  const detail=sample.missed?'当时'+actor+'可以控制最后一刀。切换下方两种走法，观察给对方留下的局面。':'第 '+number+' 手是本局首次成功保胜的切割，看看对方接下来能怎么走。';
  modal('本局胜机','<div class="study-head"><span class="kicker">'+E.sections[game.level].name+' · 第 '+number+' 手 · '+actor+'</span><h3>'+summary+'</h3><p>'+detail+'</p></div><div class="variants" aria-label="走法对照"><button data-variant="actual">实战切法</button>'+(sample.missed?'<button data-variant="alternative">保胜切法</button>':'')+'</div><div id="studyFrame"></div><p class="study-foot">局面值为 0 时，轮到落子的一方无法保证获胜。推演只用于复盘，原棋谱保留所有实战着手。</p>');
  $('dialog').classList.add('study-dialog');
  for(const button of document.querySelectorAll('[data-variant]')) button.onclick=()=>studyFrame(sample,button.dataset.variant);
  studyFrame(sample,'actual');
};
render();scheduleAI();

(() => {
  'use strict';
  const Q = window.Quorum;
  const $ = s => document.querySelector(s);
  const names = ['平票','朱席','青席'];
  const color = ['','red','blue'], key = 'shadow-quorum.v1';
  let moves = [], mode = 'cpu', cursor = 0, selected = -1, region = -1, focusCell = 0;
  let showLines = true, timer = 0;
  const rect = (i,w) => [(i%w+.5)*100,(Math.floor(i/w)+.5)*100];
  const fmt = n => String(n).padStart(2,'0');
  const live = () => cursor === moves.length;
  const finished = () => cursor === Q.LIMIT;
  const computer = () => live() && !finished() && mode === 'cpu' && Q.player(cursor) === Q.BLUE;
  function notify(text) { $('#announce').textContent=text; }
  function storageMessage(text) { $('#storage').hidden=false; $('#storage').textContent=text; }
  function save() {
    try { localStorage.setItem(key,JSON.stringify({moves,mode})); }
    catch { storageMessage('本次仍可继续对局。浏览器未允许保存，关闭页面后棋谱可能丢失。'); }
  }
  try {
    const saved = localStorage.getItem(key);
    if (saved) {
      const data = JSON.parse(saved);
      if (!['cpu','local'].includes(data.mode)) throw Error();
      Q.position(data.moves);
      moves = data.moves; mode=data.mode; cursor=moves.length;
    }
  } catch { storageMessage('未能读取有效棋谱，已从标准开局开始。'); }
  $('.letters').innerHTML='ABCDEFG'.split('').map(x=>'<span>'+x+'</span>').join('');
  $('.numbers').innerHTML='1234567'.split('').map(x=>'<span>'+x+'</span>').join('');
  const buttons=Array.from({length:49},(_,i)=>{
    const b=document.createElement('button');
    b.type='button'; b.dataset.cell=i;
    b.addEventListener('click',()=>select(i));
    b.addEventListener('keydown',e=>{
      const offset={ArrowRight:1,ArrowLeft:-1,ArrowUp:-7,ArrowDown:7}[e.key];
      if (offset===undefined) return;
      e.preventDefault();
      if ((offset===1 && i%7===6)||(offset===-1 && i%7===0)) return;
      const next=i+offset;
      if (next<0 || next>=49) return;
      b.tabIndex=-1; focusCell=next; buttons[next].tabIndex=0; buttons[next].focus();
    });
    $('#board').append(b); return b;
  });
  function select(i) {
    if (selected===i && !$('#place').disabled) { place(); return; }
    region=-1; selected=i; focusCell=i; render();
    notify($('#preview').textContent || $('#hint').textContent);
  }
  function beamMarkup(board) {
    if (!showLines) return '';
    const hypothetical=selected>=0 && board[selected]===Q.OPEN && live() && !finished() && !computer();
    const view=board.slice();
    if (hypothetical) view[selected]=Q.player(cursor);
    const tags=[];
    view.forEach((side,i)=>{
      if (side<=0) return;
      for (const cells of Q.rays(view,i)) {
        if (!cells.length) continue;
        const [x,y]=rect(i,7),[x2,y2]=rect(cells.at(-1),7);
        const cls='beam beam-'+side+(selected===i?' highlight-beam':'');
        tags.push('<line class="'+cls+'" x1="'+x+'" y1="'+y+'" x2="'+x2+'" y2="'+y2+'"/>');
        tags.push('<circle class="'+cls+' enddot" cx="'+x2+'" cy="'+y2+'" r="3"/>');
      }
    });
    return tags.join('');
  }
  function render() {
    const board=Q.position(moves,cursor), a=Q.audit(board);
    const side=Q.player(cursor), inPlay=live()&&!finished()&&!computer();
    const canPlace=inPlay && selected>=0 && board[selected]===Q.OPEN;
    $('#beams').innerHTML=beamMarkup(board);
    buttons.forEach((b,i)=>{
      const v=board[i], rid=a.regionAt[i], owner=rid>=0 ? a.regions[rid].winner : 0;
      b.tabIndex=focusCell===i?0:-1;
      b.className='cell'+(v===Q.WALL?' wall':'')+(i===selected?' selected':'')+(region>=0 && rid!==region?' masked':'');
      b.dataset.owner=owner;
      const desc=v===Q.WALL?'石墙':v>0?names[v]+'棋子':'空格，'+(rid+1)+'区，朱'+a.votes[i][1]+'票、青'+a.votes[i][2]+'票';
      b.setAttribute('aria-label',Q.label(i)+' '+desc);
      b.title=Q.label(i)+' · '+desc;
      const ghost=i===selected && canPlace;
      if (v>0 || ghost) {
        b.innerHTML='<span aria-hidden="true" class="stone '+color[ghost?side:v]+(ghost?' ghost':'')+
          (cursor && moves[cursor-1]===i?' last':'')+'"></span>';
      } else b.innerHTML=v===Q.WALL && i===24?'<i class="wall-glyph" aria-hidden="true">✧</i>':'';
    });
    $('#mode').textContent=mode==='cpu'?'人与电脑':'同屏双人';
    $('#red-score').textContent=a.score[1]; $('#blue-score').textContent=a.score[2]; $('#neutral').textContent='未分配 '+a.score[0]+' 格';
    const total=a.score.reduce((s,n)=>s+n,0)||1;
    document.querySelectorAll('.scorebar i').forEach((el,k)=>el.style.width=(100*a.score[[1,0,2][k]]/total)+'%');
    $('#zones').innerHTML=a.regions.map(r=>{
      const result=r.winner?names[r.winner]+' +'+r.cells.length:'平票 · 0 分';
      return '<button class="zone" data-zone="'+r.id+'" aria-pressed="'+(r.id===region)+'"><span>'+fmt(r.id+1)+' 区 · '+r.cells.length+' 格</span><span>朱 '+r.votes[1]+' ／ 青 '+r.votes[2]+'</span><span>'+result+'</span></button>';
    }).join('');
    let heading,hint;
    if (!live()) { heading='棋谱回放'; hint='逐手查看当时的视线、票数和区域归属。'; }
    else if (finished()) {
      heading=a.score[1]===a.score[2]?'双方和棋':names[a.score[1]>a.score[2]?1:2]+'胜';
      hint='十二手已落定。可展开逐区验票，或翻阅棋谱。';
    } else if (computer()) { heading='青席推演中'; hint='电脑正在比较落点与朱席下一手反击。'; }
    else { heading=names[side]+'落子'; hint='选空格预览，再确认落子。区域票数较多的一方得全区。'; }
    let detail='';
    if (selected>=0) {
      const name=Q.label(selected),v=board[selected];
      if (v===Q.WALL) detail=name+' 是石墙，阻断视线与空区。';
      else if (v>0) detail=name+' · '+names[v]+'棋子，当前可向 '+Q.rays(board,selected).flat().length+' 个空格投票。';
      else {
        const ballot=a.votes[selected],rid=a.regionAt[selected];
        detail=name+' 属于 '+fmt(rid+1)+' 区，本格现收朱 '+ballot[1]+'、青 '+ballot[2]+' 票。';
        if (canPlace) {
          const trial=board.slice(); trial[selected]=side;
          const next=Q.audit(trial);
          detail+=' 若落子，领地将为朱 '+next.score[1]+' ／ 青 '+next.score[2]+'。';
        }
      }
    }
    $('#turn').textContent=heading;
    $('#turn-mark').className=(!live()||finished())?'done':color[side];
    $('#hint').textContent=hint; $('#preview').textContent=detail;
    $('#place').disabled=!canPlace;
    $('#place').hidden=!live() || finished();
    $('#place').textContent=canPlace?'落子 '+Q.label(selected):computer()?'等待电脑落子':'请先选择空格';
    $('#progress').innerHTML=Array.from({length:Q.LIMIT},(_,j)=>'<i class="'+(j<cursor?(j%2?'b':'r'):'')+'"></i>').join('')+'<span>'+fmt(cursor)+' / 12 手</span>';
    $('#undo').disabled=!moves.length || !live();
    $('#prev').disabled=cursor===0; $('#next').disabled=live(); $('#live').hidden=live();
    $('#time').textContent=cursor?'第 '+fmt(cursor)+' 手 · '+names[Q.player(cursor-1)]+' '+Q.label(moves[cursor-1]):'初始局面 · 两枚驻子';
    $('#lines').setAttribute('aria-pressed',showLines);
  }
  function advance(i) {
    if (!live() || finished() || Q.position(moves)[i]!==Q.OPEN) return;
    const side=Q.player(cursor);
    moves.push(i); cursor++; selected=-1; region=-1; save(); render();
    notify(names[side]+'落在 '+Q.label(i)+'。'+$('#turn').textContent);
    schedule();
  }
  function place() { if (!$('#place').disabled && live() && !computer() && !finished()) advance(selected); }
  function schedule() {
    clearTimeout(timer);
    if (!computer() || document.querySelector('dialog[open]')) return;
    timer=setTimeout(()=>{
      if (!computer() || document.querySelector('dialog[open]')) return;
      const i=Q.choose(Q.position(moves),cursor);
      if (i>=0) advance(i);
    },230);
  }
  function seek(n) {
    cursor=Math.min(moves.length,Math.max(0,n)); selected=-1;region=-1;
    render(); notify($('#time').textContent); schedule();
  }
  $('#zones').addEventListener('click',e=>{
    const row=e.target.closest('[data-zone]'); if (!row) return;
    const id=Number(row.dataset.zone); region=region===id?-1:id; selected=-1;
    render(); $('#zones [data-zone="'+id+'"]').focus();
  });
  $('#audit').addEventListener('toggle',()=>{if (!$('#audit').open && region>=0) {region=-1;render();}});
  $('#place').addEventListener('click',place);
  $('#lines').addEventListener('click',()=>{showLines=!showLines;render();});
  $('#prev').addEventListener('click',()=>seek(cursor-1)); $('#next').addEventListener('click',()=>seek(cursor+1));
  $('#live').addEventListener('click',()=>seek(moves.length));
  $('#undo').addEventListener('click',()=>{
    if (!live() || moves.length===0) return;
    const count=mode==='cpu' && cursor%2===0?2:1;
    moves.splice(-count); save(); seek(moves.length);
    notify('已撤回 '+count+' 手。'+$('#turn').textContent);
  });
  function openDialog(id) {
    clearTimeout(timer);
    if (id==='new-dialog') document.querySelector('input[value="'+mode+'"]').checked=true;
    document.getElementById(id).showModal();
  }
  $('#rules').addEventListener('click',()=>openDialog('rules-dialog'));
  $('#new').addEventListener('click',()=>openDialog('new-dialog'));
  document.querySelectorAll('[data-close]').forEach(b=>b.addEventListener('click',()=>b.closest('dialog').close()));
  document.querySelectorAll('dialog').forEach(d=>d.addEventListener('close',schedule));
  $('#start').addEventListener('click',()=>{
    mode=document.querySelector('input[name=opponent]:checked').value;
    moves=[]; cursor=0; selected=region=-1; focusCell=0;
    $('#new-dialog').close(); $('#audit').open=false; save(); render(); notify('已开局，朱席先行。');
  });
  render(); schedule();
})();

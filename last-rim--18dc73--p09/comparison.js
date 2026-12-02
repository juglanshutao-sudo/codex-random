'use strict';
// Enumerate one exact continuation at a time. Passes are frames even though their boards agree.
function continuation(before, initialSide, first) {
  const frames=[];
  let board=before, side=initialSide, at=first;
  for (;;) {
    const flips=at===null?[]:E.captures(board,side,at).flatMap(g=>g.flips);
    if(at!==null)board=E.place(board,side,at);
    const next=E.other(side), replies=E.rank(board,next);
    frames.push({side,at,flips,board,replies:replies.map(move=>move.at)});
    if(!replies.length && !E.moves(board,side).length)break;
    at=replies[0]?.at??null;
    side=next;
  }
  return frames;
}
function openComparison(event) {
  const lines=[event.at,event.best.at].map(at=>continuation(event.before,event.side,at));
  const labels=['本手','最佳'];
  let branch=0, step=0;
  modal('<h2>两着对照</h2><div id="branches" class="branches"></div><div id="lineBoard" class="line-board" aria-hidden="true"></div><div id="lineInfo" aria-live="polite"></div><div id="steps" class="line-steps" aria-label="查看推演中的一手"></div>');
  function draw(focus) {
    const line=lines[branch],frame=line[step],ends=step===line.length-1;
    const value=branch===0?event.score:event.best.score;
    const label=side=>side==='B'?'黑':'白';
    $('branches').replaceChildren();
    lines.forEach((frames,i)=>{
      const button=document.createElement('button');
      button.dataset.branch=i;button.setAttribute('aria-pressed',String(branch===i));
      const first=frames[0], score=i===0?event.score:event.best.score;
      button.innerHTML='<span>'+labels[i]+' '+E.coord(first.at)+'</span><b>'+signed(score)+'</b><small>翻 '+first.flips.length+' 枚 · 对方 '+first.replies.length+' 手</small>';
      button.onclick=()=>{branch=i;step=0;draw('[data-branch="'+i+'"]');};
      $('branches').append(button);
    });
    const mini=$('lineBoard');mini.replaceChildren();
    for(let row=-1;row<8;row++)for(let col=-1;col<8;col++){
      const node=document.createElement('span');
      if(row<0||col<0){
        node.className='axis';node.textContent=row<0?(col<0?'':'ABCDEFGH'[col]):row+1;
      }else{
        const i=row*8+col;
        node.className='mini-cell'+(i===frame.at?' origin':'')+(frame.flips.includes(i)?' flipped':'');
        if(frame.board[i]!=='.')node.innerHTML='<i class="disc '+(frame.board[i]==='B'?'black':'white')+'"></i>';
      }
      mini.append(node);
    }
    const info=$('lineInfo');
    const title='第 '+(step+1)+' 手 · '+label(frame.side)+(frame.at===null?'方跳过':' '+E.coord(frame.at));
    const countText='黑 '+E.count(frame.board,'B')+' · 白 '+E.count(frame.board,'W');
    const next=frame.replies.length?'可选 '+frame.replies.map(E.coord).join('、'):'无合法步，须跳过';
    const body=ends?'终局 '+countText+'，'+label(event.side)+'方净差 '+signed(value)+'。':
      label(E.other(frame.side))+'方'+next+'。';
    info.innerHTML='<strong>'+title+'</strong><p>'+body+'</p>';
    info.setAttribute('aria-label',title+'。'+body+(frame.flips.length?' 翻子 '+frame.flips.map(E.coord).join('、')+'。':''));
    $('steps').replaceChildren();
    line.forEach((f,i)=>{
      const btn=document.createElement('button');
      btn.dataset.step=i;
      btn.textContent=f.at===null?'跳过':E.coord(f.at);
      btn.setAttribute('aria-label','第 '+(i+1)+' 手 '+label(f.side)+' '+btn.textContent);
      btn.setAttribute('aria-pressed',String(step===i));
      btn.onclick=()=>{step=i;draw('[data-step="'+i+'"]');};
      $('steps').append(btn);
    });
    if(focus)$('modal').querySelector(focus).focus({preventScroll:true});
  }
  draw();
}

// Each frame is a preview. The caller retains the live game history.
(function (root) {
  const E=root.Terrace;
  const $=id=>document.getElementById(id);
  const caption=m=>E.coord(m.from)+' → '+E.coord(m.to)+(m.over>=0?'（跳吃 '+E.coord(m.over)+'）':'');
  function options(moves) {
    return moves.map((m,i)=>'<option value="'+i+'">'+caption(m)+'</option>').join('');
  }
  function controller(pane, redraw, exit) {
    let initial, tree, firstIndex=0, replyIndex=0, finalIndex=0, step=0;
    const first=()=>tree.first[firstIndex];
    const reply=()=>first().replies[replyIndex];
    pane.innerHTML='<div class="guide-head"><h3>残局拆解</h3><button id="guide-exit">返回棋局</button></div>'
      +'<p id="guide-summary" aria-live="polite"></p><div class="guide-selects">'
      +'<label>比较第一手<select id="guide-first"></select></label>'
      +'<label id="defence-label">对手应手<select id="guide-reply"></select></label>'
      +'<label id="finish-label">制胜续着<select id="guide-finish"></select></label></div>'
      +'<div class="replay-row guide-steps"><button id="guide-prev">上一步</button><strong id="guide-count"></strong><button id="guide-next">下一步</button></div>';
    function line() {
      const a=first(), b=reply();
      const moves=[a.move];
      if(b){moves.push(b.move);if(b.finishes.length)moves.push(b.finishes[finalIndex]);}
      return moves;
    }
    function chooseDefence() {
      const q=first().replies;
      const saving=q.findIndex(r=>!r.wins);
      replyIndex=Math.max(0,saving);
      finalIndex=0;
      $('guide-reply').innerHTML=options(q.map(r=>r.move));$('guide-reply').value=replyIndex;
      updateFinishes();
    }
    function updateFinishes() {
      const r=reply();
      $('guide-finish').innerHTML=options(r?.finishes||[]);$('guide-finish').value=finalIndex;
    }
    function update() {
      const a=first(), b=reply(), actions=line(), max=actions.length;
      step=Math.min(step,max);
      $('defence-label').hidden=!a.replies.length;
      $('finish-label').hidden=!b?.finishes.length;
      const won=a.replies.filter(r=>r.wins).length;
      let summary;
      if(a.immediate) summary='这一手直接获胜。';
      else if(tree.limit===1) summary='这一手未能立即获胜。换一条第一手，比较终局。';
      else if(a.forced) summary='对手共有 '+a.replies.length+' 种应手，每一种都会留下制胜续着。';
      else summary='对手有 '+(a.replies.length-won)+' 种应手能避开下一手的败局。';
      if(b)summary+=b.finishes.length?' 所选应手留下 '+b.finishes.length+' 条胜着。':' 所选应手后没有一步胜着。';
      $('guide-summary').textContent=summary;
      $('guide-count').textContent='第 '+step+' / '+max+' 手';
      const active=document.activeElement;
      $('guide-prev').disabled=step===0;$('guide-next').disabled=step===max;
      redraw();
      if(active.disabled && (active.id==='guide-prev'||active.id==='guide-next')) {
        $(step===0?'guide-next':'guide-prev').focus({preventScroll:true});
      }
    }
    $('guide-first').onchange=()=>{firstIndex=+$('guide-first').value;chooseDefence();step=1;update();};
    $('guide-reply').onchange=()=>{replyIndex=+$('guide-reply').value;finalIndex=0;updateFinishes();step=2;update();};
    $('guide-finish').onchange=()=>{finalIndex=+$('guide-finish').value;step=3;update();};
    $('guide-prev').onclick=()=>{step--;update();};
    $('guide-next').onclick=()=>{step++;update();};
    $('guide-exit').onclick=exit;
    return {
      start(position,limit) {
        initial=position;tree=root.analyzeTerraceStudy(initial,limit);
        firstIndex=Math.max(0,tree.first.findIndex(x=>x.forced)); step=0;
        $('guide-first').innerHTML=options(tree.first.map(x=>x.move));$('guide-first').value=firstIndex;
        chooseDefence();pane.hidden=false;update();$('guide-first').focus({preventScroll:true});
      },
      frame() {
        const actions=line().slice(0,step);
        const state=actions.reduce(E.next, initial);
        const last=actions.at(-1);
        return {step,state,last,description:last?caption(last):'残局原始题面'};
      }
    };
  }
  root.TerraceStudyGuide=controller;
})(globalThis);

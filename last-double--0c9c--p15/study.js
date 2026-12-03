/* A detached exact-play study. The two projected histories never mutate the match. */
'use strict';
function showStudy(key, moves) {
  const base=G.replay(key,moves), ranked=G.rank(base);
  if(!ranked.exact || ranked.options.length<2)return;
  const first=ranked.options[0];
  const rival=ranked.options.slice(1).sort((a,b)=>b.score-a.score||b.value-a.value)[0];
  let ply=0;
  const slots=[];
  modal('Compare two lines','<p>Choose each first edge. Both players then take a best reply at every step.</p><div id="studies"></div><div class="study-nav"><button id="study-back" aria-label="Previous comparison step">←</button><output id="study-step" aria-live="polite"></output><button id="study-next" aria-label="Next comparison step">→</button></div>');
  $('dialog').classList.add('study-dialog');
  for(const [i,choice] of [first,rival].entries()){
    const section=newElement('section','study-card');
    const label=newElement('label','',i?'Line B':'Line A');
    const selector=newElement('select');
    selector.setAttribute('aria-label',i?'Line B first edge':'Line A first edge');
    ranked.options.forEach(({id})=>selector.add(new Option(G.label(base.edges[id]),String(id))));
    selector.value=String(choice.id);
    label.append(selector);section.append(label);
    const projection=newElement('div','projection');
    const diagram=newElement('canvas','miniature');
    diagram.setAttribute('role','img');
    const caption=newElement('p','step-caption');
    section.append(projection,diagram,caption);$('studies').append(section);
    const slot={selector,projection,diagram,caption};
    slots.push(slot);
    function solve(){
      const board=G.replay(key,moves),line=[];
      let id=Number(selector.value);
      while(board.open){
        const event=G.place(board,id);
        line.push(event);
        if(board.open)id=G.rank(board).options[0].id;
      }
      slot.line=line;
      projection.textContent='Final  '+board.scores.join(' – ');
    }
    solve();
    selector.onchange=()=>{solve();update()};
  }
  function update(){
    for(const slot of slots){
      const position=G.replay(key,moves.concat(slot.line.slice(0,ply).map(m=>m.id)));
      const m=slot.line[ply-1];
      miniature(slot.diagram,position,m?.id);
      slot.diagram.setAttribute('aria-label','Position after '+ply+' moves. Moss '+position.scores[0]+', Clay '+position.scores[1]);
      slot.caption.textContent=!m?'Start · '+names[position.turn]+' to move.':names[m.who]+' drew '+G.label(position.edges[m.id])+'. '+
        (m.taken.length?'Scored '+m.taken.length+'. ':'')+
        (position.open?names[position.turn]+' to move.':'Match complete.');
    }
    $('study-step').textContent='Move '+ply+' / '+base.open;
    $('study-back').disabled=ply===0;$('study-next').disabled=ply===base.open;
  }
  $('study-back').onclick=()=>{ply--;update()};
  $('study-next').onclick=()=>{ply++;update()};
  update();
}
function miniature(canvas,b,last){
  const gap=84,margin=20;
  canvas.width=2*margin+gap*b.w;canvas.height=2*margin+gap*b.h;
  const ctx=canvas.getContext('2d');
  const point=(x,y)=>[margin+x*gap,margin+y*gap];
  ctx.fillStyle='#f4f1df';ctx.fillRect(0,0,canvas.width,canvas.height);
  for(const {x,y,owner} of b.boxes){
    if(owner<0)continue;
    const [left,top]=point(x,y),cx=left+gap/2,cy=top+gap/2;
    ctx.fillStyle=owner?'#f3baa5':'#b7d396';ctx.fillRect(left,top,gap,gap);
    ctx.strokeStyle=owner?'#8a3c2b':'#345c43';ctx.lineWidth=5;ctx.beginPath();
    if(owner){ctx.moveTo(cx,cy-13);ctx.lineTo(cx+13,cy);ctx.lineTo(cx,cy+13);ctx.lineTo(cx-13,cy);ctx.closePath()}
    else ctx.arc(cx,cy,12,0,Math.PI*2);
    ctx.stroke();
  }
  b.edges.forEach((e,id)=>{
    const made=e.owner>=0;
    ctx.setLineDash(made?[]:[5,5]);ctx.lineWidth=made?4:2;
    ctx.strokeStyle=id===last?'#a45b21':made?'#18352d':'#6e7b66';
    ctx.beginPath();ctx.moveTo(...point(e.x,e.y));ctx.lineTo(...point(e.x+(e.axis==='H'),e.y+(e.axis==='V')));ctx.stroke();
  });
  ctx.setLineDash([]);ctx.fillStyle='#18352d';
  for(let y=0;y<=b.h;y++)for(let x=0;x<=b.w;x++){
    ctx.beginPath();ctx.arc(...point(x,y),4,0,Math.PI*2);ctx.fill();
  }
}

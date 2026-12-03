/* A detached line of analysis. Every displayed move uses the same move validator as live play. */
(function(){
  'use strict';
  const g=window.Curfew, points=window.MapPoints, colors=['朱方','青方'];
  const $=id=>document.getElementById(id), dialog=$('study');
  let origin, choices, selected, step;
  function outcome(line){
    if(line.line.length===1)return '当手闭合';
    return line.win?'可保胜':'最终落败';
  }
  function draw(state){
    const polygons=state.triangles.map(triangle=>`<polygon points="${[...triangle].map(k=>points[k].join(',')).join(' ')}" fill="${state.lost===0?'#ff856b':'#8ee0d5'}" opacity=".3"/>`);
    const lines=state.moves.map((edge,i)=>{
      const [a,b]=[...edge].map(k=>points[k]);
      const where=`x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}"`;
      const highlight=step && i===state.moves.length-1?`<line ${where} class="inspected"/>`:'';
      return highlight+`<line ${where} class="wire${i%2}"/>`;
    });
    const nodes=g.lamps.map(k=>`<g transform="translate(${points[k].join(' ')})"><circle r="25" fill="#25464c" stroke="#cfbd8e" stroke-width="2"/><text dominant-baseline="central" text-anchor="middle" fill="#ffedbd" font-family="monospace" font-weight="bold" font-size="29">${k}</text></g>`);
    $('studyMap').innerHTML=[...polygons,...lines,...nodes].join('');
  }
  function render(){
    const variation=choices.get(selected), moves=variation.line;
    const s=g.replay([...origin.moves,...moves.slice(0,step)]), turn=origin.moves.length%2;
    $('studyOutcome').textContent=`${selected} · ${colors[turn]}${outcome(variation)} · ${moves.length} 手后封盘`;
    $('studyLine').textContent=moves.join(' → ');
    $('studyStep').textContent=`第 ${step} / ${moves.length} 手`;
    $('studyPrev').disabled=step===0;$('studyNext').disabled=step===moves.length;
    let explanation=`起点已有 ${origin.moves.length} 手。下一手由${colors[turn]}接通 ${moves[0]}。`;
    if(step){
      const p=(s.moves.length-1)%2, edge=s.moves.at(-1);
      if(s.lost!==null){explanation=`${colors[p]}接通 ${edge}，闭合 ${s.triangles.join('、')}，${colors[1-p]}获胜。`;}
      else{
        const nextPlayer=1-p;
        const safe=g.free(s).filter(e=>!g.closures(s.masks[nextPlayer],e).length);
        explanation=`${colors[p]}接通 ${edge}。${colors[nextPlayer]}${safe.length?`还有 ${safe.length} 条当手安全的线`:'下一手无论接哪条线都会闭合'}。`;
      }
    }
    $('studyExplain').textContent=explanation;draw(s);
  }
  window.openCurfewStudy=function(s){
    const free=g.free(s); if(s.lost!==null||free.length>8)return;
    origin=s;choices=new Map(free.map(edge=>[edge,g.variation(s,edge)]));
    const select=$('studyChoice');select.replaceChildren();
    const sorted=[...choices].sort(([,a],[,b])=>g.rank(b)-g.rank(a));
    for(const [edge,result] of sorted){const opt=document.createElement('option');opt.value=edge;opt.textContent=`${edge} · ${outcome(result)} · ${result.line.length} 手`;select.append(opt);}
    selected=sorted[0][0];step=0;
    const safe=sorted.filter(([,v])=>v.line.length>1).length;
    const wins=sorted.filter(([,v])=>v.win).length;
    $('studySummary').textContent=`${colors[s.moves.length%2]}可接 ${free.length} 条线，当手安全 ${safe} 条，可保胜 ${wins} 条。选定首手，逐手核对双方最佳应对。`;
    render();dialog.showModal();select.focus();
  };
  $('studyChoice').onchange=e=>{selected=e.target.value;step=0;render();};
  $('studyPrev').onclick=()=>{step--;render();};$('studyNext').onclick=()=>{step++;render();};
})();

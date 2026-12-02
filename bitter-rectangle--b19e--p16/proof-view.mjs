// The viewer follows the same certificate that a player can download.
// Each branch is read-only. Backtracking edits the proof path, never the match.
import {coord} from './engine.mjs';

export function patternNote(rows){
  if(rows.length>1&&rows[0]===rows.length&&rows.slice(1).every(x=>x===1)){
    return 'Mirror arms. The two arms are equally long. Mirror a bite on one arm at the same distance along the other.';
  }
  if(rows.length===2&&rows[0]===rows[1]+1){
    return 'Two-row staircase. The bottom row is one square shorter than the top. Every safe bite breaks that losing shape.';
  }
  return '';
}

export function explore(proof,showDialog){
  const path=[{id:proof.root,move:null}];
  function draw(){
    const {id}=path.at(-1),node=proof.nodes[id],rows=[...id].map(Number);
    const H=proof.rows.length,W=proof.rows[0];
    let cells='';
    for(let r=0;r<H;r++)for(let c=0;c<W;c++){
      const kind=r===0&&c===0?'poison':c<(rows[r]||0)?'filled':'empty';
      cells+='<i class="'+kind+'">'+(kind==='poison'?'×':'')+'</i>';
    }
    const who=path.length%2?'You':'Chocolatier';
    const status=node.edges.length?who+' to move · '+(node.win?'forced win':'forced loss'):'Only poison remains';
    const note=patternNote(rows);
    const options=node.edges.map((edge,i)=>'<button class="proof-edge" data-edge="'+i+'">'+coord(edge.move)+'</button>').join('');
    const trail=path.slice(1).map(step=>coord(step.move)).join(' → ');
    const html='<div class="proof-diagram" aria-label="Remaining row lengths '+rows.join(', ')+'" role="img" style="--w:'+W+'">'+cells+'</div>'+
      '<p class="proof-status" tabindex="-1">'+status+'</p>'+
      (note?'<p class="pattern">'+note+'</p>':'')+
      (options?'<p class="proof-instruction">'+(node.win?'Follow the certified winning bite.':'Every safe bite is covered. Choose a reply.')+'</p><div class="proof-options">'+options+'</div>':'<p>The player to move must take A1 and loses.</p>')+
      '<p class="proof-path">Opening'+(trail?' → '+trail:'')+'</p><button class="outline" id="proof-back" '+(path.length===1?'disabled':'')+'>← Back one bite</button>';
    showDialog('STRATEGY TREE','Explore the proof',html);
    document.querySelectorAll('.proof-edge').forEach(button=>button.onclick=()=>{
      const edge=node.edges[Number(button.dataset.edge)];path.push({id:edge.to,move:edge.move});draw();
    });
    document.getElementById('proof-back').onclick=()=>{path.pop();draw();};
    document.querySelector('.proof-status').focus({preventScroll:true});
  }
  draw();
}

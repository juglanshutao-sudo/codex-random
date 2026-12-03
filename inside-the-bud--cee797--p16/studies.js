// These helpers resolve identifiers at click time, after ui.js initializes the board.
function sameMove(a,b){return a&&b&&a.f===b.f&&a.mask===b.mask&&eq(a.a,b.a)&&eq(a.b,b.b);}
function matchStudy(){
 for(const [id,p] of Object.entries(PUZZLES)){
   const depth=p.moves.length;
   if(book.n!==p.n||cursor<depth||cursor>depth+1)continue;
   if(p.moves.every((m,k)=>sameMove(m,book.moves[k])))return {id,move:cursor===depth+1?book.moves[depth]:null};
 }
 return null;
}
function loadStudy(id,index){
 const p=PUZZLES[id],line=STUDIES[id][index];
 book={format:'bud-1',n:p.n,moves:[...structuredClone(p.moves),...structuredClone(line.moves)]};
 puzzle=id;cursor=p.moves.length+1;
 if($('dialog').open)$('dialog').close();
 const before=E.replay(makeBook(id)).at(-1),a=Ink.describe(before,line.moves[0]);
 updateState(a.focus);message('已打开完整推演谱，可逐手前进或点击终局手数。');
}
function showIsolation(s){
 const rows=s.faces.map((_,i)=>{const v=Ink.faceLife(s,i);return '<tr><td>'+faceName(i)+'</td><td>'+(v.buds.join(' · ')||'无')+'</td><td>'+v.lives+'</td></tr>';}).join('');
 modal('终局余命分布','<p>一笔需要同一面上的两点余命。沿每个面查找可接的芽，同字母只计一次。现在每面最多还有一笔。</p><table class="audit"><thead><tr><th>面</th><th>仍有余命的芽</th><th>可接笔数</th></tr></thead><tbody>'+rows+'</tbody></table>');
}
function openStudy(id,preferred){
 const p=PUZZLES[id],lines=STUDIES[id],s=E.replay(makeBook(id)).at(-1);
 const meta=lines.map(l=>Ink.describe(s,l.moves[0]));
 let selected=lines.findIndex(l=>sameMove(l.moves[0],preferred));
 if(selected<0){
   const fav={divide:{f:0,a:[0,1],b:[0,2],mask:1},corner:{f:0,a:[0,4],b:[0,8],mask:0},last:{f:3,a:[0,0],b:[0,1],mask:0}};
   selected=lines.findIndex(l=>sameMove(l.moves[0],fav[id]));
 }
 function counterpart(i){
   const l=lines[i],m=l.moves[0],ids=[m.a,m.b].map(([c,j])=>s.faces[m.f][c][j]).sort().join();
   const rank=x=>{
     const other=x.moves[0];
     if(other.f!==m.f)return 0;
     if(eq(other.a,m.a)&&eq(other.b,m.b))return 3;
     if([other.a,other.b].map(([c,j])=>s.faces[m.f][c][j]).sort().join()===ids)return 2;
     return 1;
   };
   return lines.map((line,k)=>({line,k})).filter(x=>x.line.winner!==l.winner).sort((a,b)=>rank(b.line)-rank(a.line))[0].k;
 }
 function contents(i){
   const a=meta[i];return faceName(a.from)+' · '+a.pair+' · '+a.label;
 }
 function card(i,title){
   const l=lines[i],a=meta[i],next=a.result,options=E.moves(next).length;
   // Visible successor regions provide the local explanation, independent of minimax.
   const side=[a.from,...(a.split?[a.next]:[])].map(f=>{
      const v=Ink.faceLife(next,f);return faceName(f)+'　'+(v.buds.join(' · ')||'无活芽')+'　('+v.lives+' 笔余命)';
   }).join('<br>');
   return '<section class="lineCard"><small>'+title+'</small><h3>'+player(l.winner)+'方可胜</h3><b>'+contents(i)+'</b><p>'+side+'</p><p>对手有 '+options+' 个合法选项。最佳应对下，第 '+l.finish+' 手终局。</p><button data-line="'+i+'">打开此完整棋谱 →</button></section>';
 }
 function paint(i){
   const j=counterpart(i);
   modal(p.title+' · 对照推演','<label class="studySelect">选择要分析的一手<select id="studyMove">'+lines.map((_,k)=>'<option value="'+k+'" '+(i===k?'selected':'')+'>'+contents(k)+'</option>').join('')+'</select></label><div class="lineGrid">'+card(i,'所选落笔')+card(j,'相反胜负的对照手')+'</div><p class="method">固定这一手后穷尽后继。胜方尽早收局，败方尽量延长；打开棋谱可查看其中一条完整变化。</p>');
   $('studyMove').onchange=e=>{paint(+e.target.value);$('studyMove').focus();};
   $('dialogBody').querySelectorAll('[data-line]').forEach(b=>b.onclick=()=>loadStudy(id,+b.dataset.line));
 }
 paint(selected);
}

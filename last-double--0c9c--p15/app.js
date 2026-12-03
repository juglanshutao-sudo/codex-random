'use strict';
const G=LastDouble, $=id=>document.getElementById(id), names=['Moss','Clay'];
const titles={handout:'The double handout',small:'Pocket board',classic:'Club board',wide:'Long board'};
const KEY='last-double.game.1';
let game, pos, cursor, b, log, timer, suggestion;
function initial(key='handout',mode='cpu'){return {key,mode,moves:[],lines:[]};}
function load(){
  try{
    const p=JSON.parse(localStorage.getItem(KEY));
    if(p && ['cpu','local'].includes(p.mode) && Array.isArray(p.moves)){
      G.replay(p.key,p.moves);
      p.lines=Array.isArray(p.lines)?p.lines.filter(line=>{
        if(!Array.isArray(line)||!line.length)return false;
        try{G.replay(p.key,line);return true}catch{return false}
      }):[];

      return p;
    }
  }catch{}
  return initial();
}
function persist(){try{localStorage.setItem(KEY,JSON.stringify(game))}catch{}}
function setup(data){
  clearTimeout(timer);game=data;pos=data.key;cursor=data.moves.length;suggestion=null;
  show();schedule();
}
function rebuild(){
  b=G.make(pos);log=game.moves.slice(0,cursor).map(id=>G.place(b,id));
}
function addEdge(id) {
  if (cursor!==game.moves.length || b.edges[id].owner>=0) return;
  game.moves.push(id);cursor++;suggestion=null;persist();show();schedule();
}
function thinking(){return cursor===game.moves.length&&game.mode==='cpu'&&b.turn===1&&b.open>0}
function schedule(){
  clearTimeout(timer);
  if(thinking()&&!$('dialog').open)timer=setTimeout(()=>addEdge(G.rank(b).options[0].id),620);
}
function newElement(tag,cls,content){
  const el=document.createElement(tag);
  if(cls)el.className=cls;
  if(content!=null)el.textContent=content;
  return el;
}
function xy(el,x,y){el.style.left=(100*x/b.w)+'%';el.style.top=(100*y/b.h)+'%'}
function icon(who){const el=newElement('i','token '+(who===0?'circle':'diamond'));el.setAttribute('aria-hidden','true');return el}
function draw(){
  const board=$('board');board.replaceChildren();board.style.setProperty('--w',b.w);board.style.setProperty('--h',b.h);
  const last=log.at(-1)?.id;
  for(const box of b.boxes){
    if(box.owner<0)continue;
    const cell=newElement('span','cell owned'+box.owner);xy(cell,box.x,box.y);cell.style.width=100/b.w+'%';cell.style.height=100/b.h+'%';
    cell.setAttribute('aria-label',names[box.owner]+' box '+G.coord(box.x,box.y));cell.append(icon(box.owner));board.append(cell);
  }
  for(let x=0;x<=b.w;x++){
    const label=newElement('span','gridlabel x',String.fromCharCode(65+x));label.style.left=100*x/b.w+'%';board.append(label);
  }
  for(let y=0;y<=b.h;y++){
    const label=newElement('span','gridlabel y',y+1);label.style.top=100*y/b.h+'%';board.append(label);
    for(let x=0;x<=b.w;x++){const d=newElement('i','dot');xy(d,x,y);board.append(d)}
  }
  b.edges.forEach((e,id)=>{
    const hor=e.axis==='H',made=e.owner>=0;
    const el=newElement(made?'span':'button','edge '+(hor?'h':'v')+(made?' made':'')+(last===id?' last':'')+(suggestion?.id===id?' suggest':''));
    xy(el,e.x+(hor?.5:0),e.y+(hor?0:.5));
    if(!made){
      el.disabled=thinking()||cursor<game.moves.length;
      el.dataset.id=id;const label='Draw '+G.label(e);el.setAttribute('aria-label',label);el.title=label;
      el.onclick=()=>{if(el.disabled)return;const key=el.matches(':focus-visible');addEdge(id);if(key)focusEdge()};
    }
    board.append(el);
  });
}
function focusEdge(){const el=$('board').querySelector('.edge:not(:disabled)[data-id]');if(el)el.focus();else $('prev').focus()}
function history(){
  $('log').replaceChildren();
  if(!game.moves.length){$('log').append(newElement('p','muted',pos==='handout'?'Opening position · Moss has already claimed two boxes.':'Your first edge starts the record.'));return}
  const all=G.make(pos);
  game.moves.forEach((id,index)=>{
    const m=G.place(all,id);const el=newElement('button','record'+(index+1===cursor?' current':''),(index+1)+'. '+G.label(all.edges[id])+(m.taken.length?' +'+m.taken.length:''));
    el.title=names[m.who]+(m.taken.length?' scores '+m.taken.length:' draws');el.onclick=()=>jump(index+1);$('log').append(el);
  });
}
function show(){
  rebuild();draw();history();variations();
  const replay=cursor<game.moves.length, score=b.scores,last=log.at(-1);
  $('kind').textContent=(pos==='handout'?'Endgame study':'Match')+'  /  '+b.w+' × '+b.h;
  $('position').textContent=titles[pos];$('counter').textContent=b.open+' open edge'+(b.open===1?'':'s');
  names.forEach((n,i)=>{$('s'+i).textContent=String(score[i]).padStart(2,'0');$('team'+i).classList.toggle('active',!!b.open&&i===b.turn)});
  const engine=b.open<=G.LIMIT?'exact':'heuristic';
  $('mode').textContent=replay?'Reviewing position':game.mode==='cpu'?'Vs computer · '+engine:'Local two-player';
  $('turn').textContent=!b.open?(score[0]===score[1]?'Drawn match':names[score[1]>score[0]?1:0]+' wins'):names[b.turn]+(last?.taken.length?' plays again':' to move');
  $('detail').textContent=!b.open?'Final score '+score.join(' – ')+'. Review any move below.':replay?'Step through the record, or play a new line from here.':thinking()?'Clay is choosing an edge.':last?.taken.length?'Closed '+last.taken.length+' box'+(last.taken.length===1?'':'es')+'. Choose another open edge.':pos==='handout'&&!cursor?'Two boxes lie open on the top row. Which edge keeps control?':'Choose a dashed edge between two dots.';
  $('undo').disabled=!game.moves.length||replay;
  $('hint').disabled=!b.open||thinking()||replay;
  $('compare').hidden=b.open<2||b.open>G.LIMIT;
  $('compare').disabled=thinking();
  $('prev').disabled=!cursor;$('next').disabled=cursor===game.moves.length;
  $('step').textContent=cursor+' / '+game.moves.length;$('branch').hidden=!replay;
  $('advice').textContent=suggestion?.text||'';
}
function jump(n){
  clearTimeout(timer);cursor=Math.max(0,Math.min(n,game.moves.length));suggestion=null;show();schedule();
}
$('prev').onclick=()=>jump(cursor-1);$('next').onclick=()=>jump(cursor+1);
function keepLine(moves){
  if(moves.length && !game.lines.some(line=>line.join(',')===moves.join(',')))game.lines.push(moves.slice());
}
function variations(){
  $('variations').hidden=!game.lines.length;
  $('saved').replaceChildren();
  game.lines.forEach((line,i)=>{
    const ending=G.replay(pos,line),first=G.label(ending.edges[line[0]]);
    const button=newElement('button','savedline',(ending.open?'In play ':'Final ')+ending.scores.join('–')+' · '+first+' · '+line.length+' moves');
    button.onclick=()=>{
      const [chosen]=game.lines.splice(i,1);
      keepLine(game.moves);
      game.moves=chosen;cursor=chosen.length;suggestion=null;persist();show();schedule();
    };
    $('saved').append(button);
  });
}
$('branch').onclick=()=>{keepLine(game.moves);game.moves.splice(cursor);persist();show();schedule()};
$('undo').onclick=()=>{
  let n=game.moves.length-1;
  if(game.mode==='cpu'){while(n>0&&log[n].who===1)n--;}
  game.moves.splice(n);cursor=n;clearTimeout(timer);suggestion=null;persist();show();schedule();
};
$('hint').onclick=()=>{
  const r=G.rank(b),o=r.options[0],coef=o.value>=0?'+':'';
  suggestion={id:o.id,text:(r.exact?'Exact':'Heuristic')+' · '+G.label(b.edges[o.id])+'. '+(r.exact?'Best play from here gives '+names[b.turn]+' a remaining-box margin of '+coef+o.value+'.':'Prioritizes captures, then avoids opening three-sided boxes.')};show();
};
function modal(title,html){
  clearTimeout(timer);$('dialog').classList.remove('study-dialog');$('dialogTitle').textContent=title;$('body').innerHTML=html;$('dialog').showModal();
}
$('close').onclick=()=>$('dialog').close();$('dialog').addEventListener('close',schedule);
$('rules').onclick=()=>modal('How to play','<p>Choose a dashed horizontal or vertical edge between neighboring dots. A move that closes the fourth side claims the box and scores one point. Completing two boxes at once scores two.</p><p>After a capture, the same player must draw again. Otherwise play passes. Claim the most boxes to win. Equal scores draw.</p><p>In a study, the first position is already set. Use the arrows in Move record to replay your choices. Branch &amp; keep line saves the previous record under Saved lines. Select it to restore the full route, including its score.</p><p>Tab to an open edge and press Enter or Space. Moss uses a ring and Clay a diamond. A rust-colored line marks the latest move.</p><p>The computer searches every continuation with 14 or fewer open edges. On larger positions it uses a capture-and-risk heuristic.</p>');
$('new').onclick=()=>{
  modal('Set up a match','<label>Starting position<select id="setting">'+Object.entries(titles).map(([k,v])=>'<option value="'+k+'">'+v+' · '+G.positions[k].w+' × '+G.positions[k].h+'</option>').join('')+'</select></label><label>Players<select id="players"><option value="cpu">Moss vs computer (Clay)</option><option value="local">Two players on this board</option></select></label><p>Starting a match replaces the current record.</p><button class="start" id="start">Start match</button>');
  $('setting').value=pos;$('players').value=game.mode;
  $('start').onclick=()=>{const data=initial($('setting').value,$('players').value);$('dialog').close();setup(data);persist()};
};
$('compare').onclick=()=>showStudy(pos,game.moves.slice(0,cursor));
setup(load());

'use strict';
const {maps,coord,dist,score,legal,advance,create,replay,search}=Colony;
const $=id=>document.getElementById(id),key='crater-colony-game-v1';
let rec=create(),history=replay(rec),selected=null,focused=8,cursor=null,timer;
let saveNote='落子后自动保存',loadToken=0;
const countSign=n=>n>0?'+'+n:String(n);
function save(){
  try{localStorage.setItem(key,JSON.stringify(rec));saveNote='已保存到此浏览器';}
  catch{saveNote='浏览器存储不可用，可在「棋谱」导出';}
}
function replace(record,write=true){
  const trace=replay(record);
  clearTimeout(timer);rec=record;history=trace;selected=null;cursor=null;
  focused=Math.max(0,history.states.at(-1).board.indexOf('A'));
  if(write)save();
  $('panel').close();draw();schedule();
}
function submit(move){
  const {state,effect}=advance(history.states.at(-1),move);
  history.states.push(state);history.effects.push(effect);rec.moves.push(move);
  selected=null;save();draw();schedule();
}
function schedule(){
  clearTimeout(timer);
  if(cursor!==null||$('panel').open)return;
  const s=history.states.at(-1);
  if(s.reason)return;
  const locked=!legal(s.board,s.side).length;
  if(s.side==='B'||locked)timer=setTimeout(()=>{
    if(cursor!==null||$('panel').open)return;
    submit(locked?null:search(s,rec.seed).move);
  },270);
}
function nameSide(s){return s==='A'?'青礁':'琥珀';}
function summary(i){
  const m=rec.moves[i],effect=history.effects[i],before=history.states[i],after=history.states[i+1];
  const id=before.side==='A'?0:1, delta=score(after.board)[id]-score(before.board)[id];
  return {side:before.side,text:m?(effect.type==='clone'?'复制 ':'跳步 ')+coord(m[0])+' → '+coord(m[1])+' · 同化 '+effect.flips.length+(effect.flips.length?'（'+effect.flips.map(coord).join('、')+'）':'')+' · 领地 '+countSign(delta):'无合法落点 · 强制停着'};
}
function convertedCells(shown){
  const cells=new Map();
  const start=shown-1-((shown-1)%2);
  for(let i=Math.max(0,start);i<shown;i++){
    for(const square of history.effects[i].flips)cells.set(square,history.states[i].side);
  }
  return cells;
}
function drawBoard(s,moves,shown){
  const active=cursor===null&&!s.reason&&s.side==='A';
  const dests=new Map(moves.filter(m=>m[0]===selected).map(m=>[m[1],dist(...m)===1?'clone':'jump']));
  const last=rec.moves[shown-1],activeFocus=document.activeElement?.closest('#board button')!==null&&$('board').contains(document.activeElement);
  const changed=convertedCells(shown);
  const buttons=[...s.board].map((v,i)=>{
    const button=document.createElement('button');
    button.className='cell';button.type='button';button.dataset.i=i;
    button.tabIndex=i===focused?0:-1;
    if(v==='#')button.classList.add('pit');
    if(selected===i)button.classList.add('selected');
    if(last&&last[1]===i)button.classList.add('last');
    if(dests.has(i))button.classList.add(dests.get(i));
    let description=v==='#'?'裂谷':v==='.'?'空地':nameSide(v)+'棋子';
    if(dests.has(i))description=dests.get(i)==='clone'?'复制落点':'跳步落点';
    if(changed.has(i)){
      const side=changed.get(i);
      const marker=document.createElement('span');marker.className='flip-marker '+side.toLowerCase();
      marker.setAttribute('aria-hidden','true');marker.textContent='↺';button.append(marker);
      description+='，本轮被'+nameSide(side)+'同化';
    }
    button.setAttribute('aria-label',coord(i)+' '+description);
    if(v==='A'||v==='B'){
      const piece=document.createElement('i');piece.className='token '+v.toLowerCase();button.append(piece);
    }
    button.onclick=()=>{
      focused=i;
      if(!active)return;
      if(v==='A'){selected=selected===i?null:i;draw();return;}
      if(dests.has(i)){submit([selected,i]);return;}
      if(v==='.'){selected=null;draw();}
    };
    return button;
  });
  $('board').replaceChildren(...buttons);
  if(activeFocus)buttons[focused]?.focus({preventScroll:true});
}
function draw(){
  const shown=cursor??rec.moves.length,s=history.states[shown],m=maps.find(m=>m.id===rec.map);
  const moves=legal(s.board,s.side),totals=score(s.board);
  $('mapname').textContent=m.name;$('mapen').textContent=m.en;
  $('scoreA').textContent=String(totals[0]).padStart(2,'0');$('scoreB').textContent=String(totals[1]).padStart(2,'0');
  $('openCount').textContent=[...s.board].filter(c=>c==='.').length+' 格空地';
  $('ply').textContent=cursor===null?'已走 '+shown+' 手':shown+' / '+rec.moves.length+' 手';
  let title,hint;
  if(cursor!==null){title='棋谱回看';hint=shown?nameSide(history.states[shown-1].side)+' · '+summary(shown-1).text:'开局位置';}
  else if(s.reason){
    title=totals[0]===totals[1]?'平局':totals[0]>totals[1]?'青礁获胜':'琥珀获胜';
    hint=s.reason+' · 最终比分 '+totals.join(' ∶ ');
  }else if(!moves.length){title=nameSide(s.side)+'停着';hint='没有可达空地，自动交给对方。';}
  else if(s.side==='B'){title='琥珀正在计算';hint='电脑比较落子与下一手反击。';}
  else if(selected!==null){
    const opts=moves.filter(m=>m[0]===selected);title='已选 '+coord(selected);
    hint=opts.length?'选择圆环复制，或选择十字跳步。':'这枚棋子无处可走，请换一枚青礁。';
  }else{title='轮到青礁';hint='选一枚青色圆棋，再点它能到达的空格。';}
  $('phase').textContent=title;$('hint').textContent=hint;
  drawBoard(s,moves,shown);
  const list=$('entries');list.replaceChildren();
  if(shown===0){const li=document.createElement('li');li.textContent='开局 · 青礁先行';list.append(li);}
  for(let i=shown-1;i>=Math.max(0,shown-3);i--){
    const row=document.createElement('li'),num=document.createElement('small'),side=document.createElement('b'),txt=document.createElement('span'),step=summary(i);
    num.textContent=String(i+1).padStart(2,'0');side.textContent=nameSide(step.side);side.className=step.side.toLowerCase();txt.textContent=step.text;
    row.append(num,side,txt);list.append(row);
  }
  $('review').hidden=cursor!==null;$('review').disabled=!rec.moves.length;
  $('replay').hidden=cursor===null;
  $('trial').hidden=cursor===null||s.side!=='A'||!rec.moves[shown]||!moves.length;
  $('slider').max=rec.moves.length;$('slider').value=shown;$('prev').disabled=shown===0;$('next').disabled=shown===rec.moves.length;
  $('flipKey').hidden=!convertedCells(shown).size;
  $('saved').textContent=saveNote;
}
function jump(n){clearTimeout(timer);selected=null;cursor=Math.min(rec.moves.length,Math.max(0,n));draw();}
$('review').onclick=()=>jump(0);$('slider').oninput=e=>jump(+e.target.value);
$('prev').onclick=()=>jump(cursor-1);$('next').onclick=()=>jump(cursor+1);$('live').onclick=()=>{cursor=null;draw();schedule();};
$('board').onkeydown=e=>{
  const dirs={ArrowLeft:-1,ArrowRight:1,ArrowUp:-7,ArrowDown:7};
  if(!(e.key in dirs))return;
  e.preventDefault();
  const from=Number(e.target.closest('button')?.dataset.i),to=from+dirs[e.key];
  if(to<0||to>48||(Math.abs(dirs[e.key])===1&&Math.floor(to/7)!==Math.floor(from/7)))return;
  focused=to;$('board').children[from].tabIndex=-1;$('board').children[to].tabIndex=0;$('board').children[to].focus();
};
for(const [cls,labels] of [['top','ABCDEFG'],['left','1234567']]){
  const el=document.querySelector('.coords.'+cls);
  for(const c of labels){const t=document.createElement('span');t.textContent=c;el.append(t);}
}
function modal(title,markup){loadToken++;clearTimeout(timer);$('panelTitle').textContent=title;$('panelBody').innerHTML=markup;$('panel').showModal();}
$('panel').onclose=()=>{loadToken++;schedule();};
$('close').onclick=()=>$('panel').close();
$('rules').onclick=()=>modal('如何占领裂谷','<p>青礁先行。选一枚自己的棋，移到横、竖或斜向最多两格内的空地。距离按纵横坐标差的较大值计算。</p><p><b>一格复制。</b>原棋保留，空地新增一枚。<br><b>两格跳步。</b>原棋移走，可越过棋子和裂谷。<br><b>同化。</b>落子后，紧邻落点的八格敌棋全部变色。只有这一圈被翻转。</p><p>无棋可走自动停着。棋盘填满、一方清空、双方连续停着，或同一棋面与行棋方出现三次时结算。占领格多者胜，同数平局。</p><p>键盘用方向键移至棋格，Enter 或空格选择。</p>');
$('new').onclick=()=>{
  modal('开新对局','<label for="map">地形</label><select id="map"></select><label for="seed">测绘种子（0 至 4294967295）</label><input id="seed" type="text" inputmode="numeric"><p>种子决定地图朝向和电脑同分走法。开始会替换当前对局，可先从「棋谱」导出。</p><p class="error" role="alert" id="problem"></p><button class="primary" id="start">开始对局</button>');
  for(const m of maps)$('map').add(new Option(m.name+' · '+m.en,m.id));
  $('map').value=rec.map;$('seed').value=rec.seed;
  $('start').onclick=()=>{const v=$('seed').value.trim();if(!/^\d{1,10}$/.test(v)||+v>4294967295){$('problem').textContent='请输入范围内的整数。';return;}replace(create($('map').value,+v));};
};
$('files').onclick=()=>{
  modal('棋谱文件','<p>导出含地形、种子和双方每一步的 JSON。打开文件将替换当前对局。复盘时也可导出完整棋谱。</p><div class="controls"><button id="download" class="primary">导出棋谱</button><button id="upload">打开棋谱</button><input hidden id="file" type="file" accept=".json,application/json"></div><p class="error" id="problem" role="status"></p>');
  $('download').onclick=()=>{const data=new Blob([JSON.stringify(rec)],{type:'application/json'}),url=URL.createObjectURL(data),a=document.createElement('a');a.href=url;a.download='crater-'+rec.map+'-'+rec.seed+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),10000);$('problem').textContent='已生成棋谱文件。';};
  $('upload').onclick=()=>$('file').click();
  $('file').onchange=async e=>{const f=e.target.files[0],token=++loadToken;if(!f)return;
    try{if(f.size>1000000)throw Error('文件超过 1 MB');const raw=JSON.parse(await f.text());if(token!==loadToken)return;replace(raw);}
    catch(err){if(token===loadToken)$('problem').textContent='未载入 · '+err.message;}};
};
try{const text=localStorage.getItem(key);if(text){const saved=JSON.parse(text);history=replay(saved);rec=saved;saveNote='已恢复本地对局';}}
catch{saveNote='旧存档无法恢复，可从棋谱文件载入';}
focused=Math.max(0,history.states.at(-1).board.indexOf('A'));draw();schedule();

// Compare one player move and one deterministic reply with the recorded timeline.
function trialDialog(){
  const at=cursor,state=history.states[at],original=rec.moves[at];
  const options=legal(state.board,'A');
  const notation=move=>move?coord(move[0])+' → '+coord(move[1]):'停着';
  const coords=xs=>xs.length?xs.map(coord).join('、'):'无';
  modal('替代落点推演','<p id="originMove"></p><label for="trialMove">试走着法</label><select id="trialMove"></select><div class="compare-controls"><button id="immediate">青礁落子后</button><button id="answered">琥珀应手后</button></div><div class="trial-scores"><span>原谱 <b id="actualScore"></b></span><span>试走 <b id="testScore"></b></span></div><p id="trialDesc"></p><figure class="trial-figure"><div id="trialBoard" role="img" aria-label="试走棋面，方框标示与原谱不同的格位"></div><figcaption>方框为与原谱不同的格位 · A–G 从左到右，1–7 从上到下</figcaption></figure><p id="difference" aria-live="polite"></p>');
  $('originMove').textContent='第 '+(at+1)+' 手，原谱青礁 '+notation(original)+'。';
  for(const m of options){
    const label=notation(m)+' · '+(dist(...m)===1?'复制':'跳步')+(String(m)===String(original)?'（原谱）':'');
    $('trialMove').add(new Option(label,m.join(',')));
  }
  // Start at an alternative from the same source; the complete list stays accessible.
  const choice=options.find(m=>m[0]===original[0]&&m[1]!==original[1])||options[0];
  $('trialMove').value=choice.join(',');
  let variation,stage='first';
  function renderTrial(){
    const first=variation.first,reply=variation.reply,after=stage==='reply';
    const alternate=after&&reply?reply.state:first.state;
    // A recorded terminal ends at its last state even when the variation continues.
    const actual=history.states[after?Math.min(at+2,history.states.length-1):at+1];
    const differences=[];
    const cells=[...alternate.board].map((v,i)=>{
      const cell=document.createElement('span');cell.className='cell';
      if(v==='#')cell.classList.add('pit');
      if(v==='A'||v==='B'){
        const piece=document.createElement('i');piece.className='token '+v.toLowerCase();cell.append(piece);
      }
      if(v!==actual.board[i]){cell.classList.add('difference');differences.push(i);}
      cell.title=coord(i);return cell;
    });
    $('trialBoard').replaceChildren(...cells);
    $('actualScore').textContent=score(actual.board).join(' ∶ ');
    $('testScore').textContent=score(alternate.board).join(' ∶ ');
    $('immediate').setAttribute('aria-pressed',String(!after));
    $('answered').setAttribute('aria-pressed',String(after));
    $('answered').disabled=!history.states[at+2]&&!history.states[at+1].reason;
    const report='青礁同化 '+coords(first.effect.flips)+'。';
    $('trialDesc').textContent=after?(reply?report+' 琥珀 '+notation(variation.answer)+'，同化 '+coords(reply.effect.flips)+'。':report+' 试走已终局。'):report;
    $('difference').textContent='与原谱不同 '+differences.length+' 格'+(differences.length?' · '+coords(differences):'')+'。';
  }
  function calculate(){
    const m=$('trialMove').value.split(',').map(Number);
    variation=Colony.trial(state,m,rec.seed);
    if(!history.states[at+2]&&!history.states[at+1].reason)stage='first';
    renderTrial();
  }
  $('trialMove').onchange=calculate;
  $('immediate').onclick=()=>{stage='first';renderTrial();};
  $('answered').onclick=()=>{stage='reply';renderTrial();};calculate();
}
$('trial').onclick=trialDialog;

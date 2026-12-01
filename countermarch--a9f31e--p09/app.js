(() => {
  'use strict';
  const E=Tide, $=id=>document.getElementById(id);
  const levels={2:'入门搜索',3:'标准搜索',4:'深度搜索'};
  const codeOf=line=>E.encode(line.layout,line.depth,line.moves);
  const fresh=(layout='strait',depth=3)=>({layout,depth,moves:[],states:[E.initial(layout)]});
  const load=()=>{try {return TideStore.load()||fresh();} catch {return fresh();}};
  let game=load(), review=null, cursor=0, focusCell=game.states.at(-1).pos[0], timer=null;
  let lastSearch=null, study=null;
  const state=()=>review?review.states[cursor]:game.states.at(-1);
  const active=()=>review||game;
  const sheet=$('sheet'), body=$('sheet-body'), board=$('board');
  const buttons=[], piece=(side)=> {
    const img=document.createElement('img');
    img.src=side===0?'assets/beacon.png':'assets/buoy.png';img.alt='';return img;
  };
  for(let c=0;c<7;c++) {
    for(const [parent,text] of [['cols','ABCDEFG'[c]],['rows',7-c]]) {
      const span=document.createElement('span');span.textContent=text;$(parent).append(span);
    }
  }
  for(let i=0;i<49;i++) {
    const button=document.createElement('button');
    button.className='cell';button.dataset.cell=E.names[i];
    button.addEventListener('click',()=>play(i));
    button.addEventListener('keydown',event=>{
      const offsets={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]};
      if(!Object.hasOwn(offsets,event.key))return;
      event.preventDefault();
      const [dx,dy]=offsets[event.key], x=Math.max(0,Math.min(6,i%7+dx));
      const y=Math.max(0,Math.min(6,Math.floor(i/7)+dy));
      focusCell=y*7+x;buttons.forEach((el,j)=>el.tabIndex=j===focusCell?0:-1);buttons[focusCell].focus();
    });
    buttons.push(button);board.append(button);
  }
  function savedLines() {
    try {return TideStore.lines();} catch {return [];}
  }
  function saveNote() {
    const count=savedLines().length;
    $('save-note').textContent=count>1?'本机保有 '+count+' 条棋谱，可在「棋谱」中续弈':'对局自动保存在此浏览器';
  }
  function persist(parent) {
    try {TideStore.save(codeOf(game),parent);saveNote();}
    catch {$('save-note').textContent='存储不可用，请在棋谱中复制当前记录';}
  }
  function fillSaved() {
    const select=$('saved-games');
    if(!select)return;
    const saved=savedLines(), selected=select.value||codeOf(game);
    $('saved-panel').hidden=saved.length<2;
    select.replaceChildren();
    for(const {code,parsed} of saved) {
      const seq=parsed.moves, ends=seq.length?E.names[seq[0]]+' → '+E.names[seq.at(-1)]:'开局';
      const label=E.layouts[parsed.layout].name+' · '+ends+' · '+seq.length+' 手 · '+code.slice(-4);
      select.add(new Option(label,code));
    }
    if(saved.some(item=>item.code===selected))select.value=selected;
  }
  window.addEventListener('storage',event=>{
    if(TideStore.changed(event.key)){saveNote();fillSaved();}
  });
  function render(changed=false) {
    const s=state(), moves=E.legal(s), a=active();
    const previous=review?review.states[cursor-1]:game.states.at(-2);
    const over=!moves.length, human=s.turn===0;
    const priorSquare=previous?.pos[1-s.turn];
    const last=previous?s.pos[1-s.turn]:-1;
    buttons.forEach((btn,i)=>{
      const side=s.pos.indexOf(i), target=moves.includes(i)&&((!review&&human)||Boolean(review&&study));
      const water=!!s.water[i];
      btn.className=['cell',water?'water':'',target?'target':'',i===last?'last':'',
        changed&&i===last?'arrive':'',changed&&i===priorSquare?'flooded':'',
        review&&study&&i===review.moves[cursor]?'in-book':'',review&&study&&i===study.pick?'candidate':''].filter(Boolean).join(' ');
      btn.replaceChildren();if(side>=0)btn.append(piece(side));
      btn.setAttribute('aria-label',E.names[i]+' '+(side===0?'赤灯，你的棋子':side===1?'青标，电脑棋子':water?'已淹没':target?'可走格':'浅滩'));
      btn.setAttribute('aria-disabled',String(!target));
      btn.tabIndex=i===focusCell?0:-1;
    });
    $('chart-no').textContent='CHART 0'+(Object.keys(E.layouts).indexOf(a.layout)+1);
    $('map-name').textContent=E.layouts[a.layout].name;
    $('p0loc').textContent=E.names[s.pos[0]];$('p1loc').textContent=E.names[s.pos[1]];
    $('ai-name').textContent=levels[a.depth];
    const water=s.water.reduce((sum,value)=>sum+value,0);
    $('flood-n').textContent=water;$('meter-fill').style.width=(water/49*100)+'%';
    document.querySelector('.meter').setAttribute('aria-valuenow',water);
    $('watch').textContent=review?'棋谱回放 · 已逐手校验':'第 '+String(Math.floor(s.ply/2)+1).padStart(2,'0')+' 回合';
    const title=over?(human?'青标获胜':'赤灯获胜'):review?(human?'赤灯待行':'青标待行'):(human?'轮到你行棋':'青标推演中');
    $('turn').textContent=title;
    $('cue').textContent=over?(human?'赤灯已无路可走。':'青标已无路可走。')+'双方共行 '+s.ply+' 手。':
      review?(s.ply?'上一手走至 '+E.names[last]+'，原格已被潮水淹没。':'初始布局，赤灯先行。'):
      human?'点选橙色圆环，可走 '+moves.length+' 格。':'电脑正在搜索双方的后续走法。';
    if(review&&study) {
      $('turn').textContent=(human?'赤灯':'青标')+'变着研习';
      $('cue').textContent='点选棋盘上的橙环，比较这一步与原谱。';
    }
    $('board-status').textContent=review?(study?'点橙环比较':'棋谱回放'):title;
    $('replay-controls').hidden=!review;
    if(review){$('frame').textContent=cursor+' / '+review.moves.length+' 手';$('prev').disabled=!cursor;$('next').disabled=cursor===review.moves.length;}
    $('study-panel').hidden=!(review&&study);
    document.body.classList.toggle('is-study',Boolean(review&&study));
    if(review) {
      $('study-toggle').disabled=over;
      $('study-toggle').textContent=study?'结束比较':'比较走法';
      if(study)drawStudy();
    }
    $('new').innerHTML=over&&!review?'<span aria-hidden="true">↻</span> 再来一局':'<span aria-hidden="true">＋</span> 新对局';
  }
  function play(i) {
    const s=state();
    if(review) {
      if(study&&study.lines.some(line=>line.move===i)){study.pick=i;focusCell=i;render();}
      return;
    }
    if(s.turn!==0||!E.legal(s).includes(i))return;
    focusCell=i;apply(i);scheduleAI();
  }
  function apply(to) {
    const parent=codeOf(game);game.states.push(E.step(game.states.at(-1),to));game.moves.push(to);persist(parent);render(true);
  }
  function cancelAI() {clearTimeout(timer);timer=null;}
  function scheduleAI() {
    cancelAI();
    const s=game.states.at(-1);
    if(review||sheet.open||s.turn!==1||!E.legal(s).length)return;
    timer=setTimeout(()=>{
      if(game.states.at(-1)!==s||review||sheet.open)return;
      lastSearch=E.search(s,game.depth);
      if(lastSearch.move!==null)apply(lastSearch.move);
    },290);
  }
  function dialog(title) {
    cancelAI();$('sheet-title').textContent=title;body.replaceChildren();
    if(!sheet.open)sheet.showModal();
  }
  $('close').onclick=()=>sheet.close();
  sheet.addEventListener('close',scheduleAI);
  sheet.addEventListener('click',e=>{if(e.target===sheet){const r=sheet.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)sheet.close();}});
  function newGame() {
    dialog('新对局');
    body.innerHTML='<p>选择海图与对手。赤灯先行，双方各走一格。</p><label for="layout-choice">海图布局</label><select id="layout-choice"></select><label for="level-choice">对手棋力</label><select id="level-choice"></select><p id="replace-note"></p><button class="primary" id="start">开始对局</button>';
    for(const [id,config] of Object.entries(E.layouts))$('layout-choice').add(new Option(config.name+' · '+config.english,id));
    for(const [depth,label] of Object.entries(levels))$('level-choice').add(new Option(label+' · '+depth+' 层',depth));
    $('layout-choice').value=game.layout;$('level-choice').value=String(game.depth);
    $('replace-note').textContent=game.moves.length?'本局会留在本机，可从「棋谱」继续。':'';
    $('start').onclick=()=>{
      game=fresh($('layout-choice').value,Number($('level-choice').value));review=null;lastSearch=null;
      focusCell=game.states[0].pos[0];persist();sheet.close();render();buttons[focusCell].focus({preventScroll:true});
    };
  }
  $('new').onclick=newGame;
  function showRecord() {
    dialog('航行棋谱');
    const a=active(), code=E.encode(a.layout,a.depth,a.moves);
    body.innerHTML='<h3 id="log-name"></h3><p id="log-summary"></p><div class="record-list" id="moves"></div><p id="search-info"></p><label for="record-code">棋谱码</label><textarea spellcheck="false" id="record-code" aria-describedby="import-note"></textarea><p id="import-note">可复制保存，或粘贴另一段棋谱码后校验回放。</p><div class="error" id="record-error" role="status"></div><div class="dialog-actions"><button class="primary" id="verify">校验并回放</button><button class="flat" id="copy">复制棋谱</button></div>';
    $('log-name').textContent=E.layouts[a.layout].name;
    const final=a.states.at(-1);
    $('log-summary').textContent='共 '+a.moves.length+' 手 · '+(E.legal(final).length?'对弈中':final.turn===0?'青标获胜':'赤灯获胜');
    if(!a.moves.length)$('moves').textContent='开局尚未走子。';
    a.moves.forEach((to,i)=>{
      const span=document.createElement('button');span.className='jump-move';
      span.title='回放至第 '+(i+1)+' 手';span.onclick=()=>openReview(code,i+1);
      span.textContent=(i+1)+'. '+(i%2?'青':'赤')+' '+E.names[a.states[i].pos[i%2]]+'→'+E.names[to];
      $('moves').append(span);
    });
    body.insertAdjacentHTML('beforeend','<section id="saved-panel" class="saved-panel" hidden><label for="saved-games">本机保存的棋谱</label><div class="archive-row"><select id="saved-games"></select><button class="flat" id="resume-save">继续此局</button></div></section>');
    fillSaved();
    $('resume-save').onclick=()=>{
      try {
        game=E.decode($('saved-games').value);review=null;lastSearch=null;
        focusCell=state().pos[0];persist();sheet.close();render();scheduleAI();
      }catch(err){$('record-error').textContent=err.message;}
    };
    $('record-code').value=code;
    if(lastSearch&&!review)$('search-info').textContent='上次青标搜索 '+lastSearch.depth+' 层，检查 '+lastSearch.nodes+' 个节点。';
    $('copy').onclick=async()=>{
      const value=$('record-code').value;
      try{await navigator.clipboard.writeText(value);$('record-error').textContent='已复制棋谱码。';}
      catch{$('record-code').focus();$('record-code').select();$('record-error').textContent='已选中棋谱码，可用设备的复制命令保存。';}
    };
    $('verify').onclick=()=>{
      try{
        openReview($('record-code').value,0);
      }catch(err){$('record-error').textContent=err.message;}
    };
  }
  function openReview(code,ply) {
    review=E.decode(code);cursor=ply;study=null;
    focusCell=state().pos[state().turn];sheet.close();render();
    $('map-name').scrollIntoView({block:'nearest'});
  }
  function beginStudy() {
    const lines=E.alternatives(state());
    if(!lines.length){study=null;return;}
    const book=review.moves[cursor], alternative=lines.find(line=>line.move!==book);
    study={lines,pick:(alternative||lines[0]).move};
  }
  function drawStudy() {
    $('study-title').textContent=(state().turn?'青标':'赤灯')+' · 走法对照';
    const trial=study.lines.find(line=>line.move===study.pick);
    const book=study.lines.find(line=>line.move===review.moves[cursor]);
    function row(id,label,line) {
      const el=$(id);el.replaceChildren();
      const score=line?(Math.abs(line.score)>9000?(line.score>0?'可逼胜':'遇败势'):String(line.score)):'—';
      for(const value of [label,line?E.names[line.move]:'—',line?.reply!=null?E.names[line.reply]:'—',score]){
        const cell=document.createElement('span');cell.setAttribute('role','cell');cell.textContent=value;el.append(cell);
      }
    }
    row('book-line','原谱',book);row('trial-line','试走',trial);
    const own=state().turn?'青标':'赤灯',other=state().turn?'赤灯':'青标';
    $('study-explain').textContent=trial.reply===null?
      '走至 '+E.names[trial.move]+' 后，'+other+' 无路可走。':
      '按预计应对，'+own+'有 '+trial.ownExits+' 个出口，'+other+'有 '+trial.theirExits+' 个。评分越高越有利。';
    $('fork-error').textContent='';
  }
  function travel(index) {
    if(!review||index<0||index>review.moves.length)return;
    cursor=index;
    if(study)beginStudy();
    render(true);
  }
  $('record').onclick=$('open-log').onclick=showRecord;
  $('prev').onclick=()=>travel(cursor-1);
  $('next').onclick=()=>travel(cursor+1);
  $('study-toggle').onclick=()=>{
    if(study)study=null;else beginStudy();
    render();
    if(study)$('study-panel').scrollIntoView({block:'nearest'});
  };
  $('fork').onclick=()=>{
    if(!review||!study)return;
    const parent=review;
    const moves=parent.moves.slice(0,cursor).concat(study.pick);
    const branch=E.decode(E.encode(parent.layout,parent.depth,moves));
    try {
      TideStore.archive(codeOf(game));TideStore.archive(codeOf(parent));
      TideStore.save(codeOf(branch));
    }catch{
      $('fork-error').textContent='存储空间不可用，请先复制原棋谱。';return;
    }
    game=branch;review=null;study=null;lastSearch=null;focusCell=state().pos[0];
    saveNote();render(true);scheduleAI();
  };
  $('exit-review').onclick=()=>{review=null;study=null;focusCell=state().pos[0];render();scheduleAI();};
  function training(lesson) {
    if(!lesson){
      lesson=E.initial();lesson.pos=[7,0];lesson.water.fill(1);
      for(const square of [0,7,8])lesson.water[square]=0;
    }
    const available=E.legal(lesson),done=!available.length;
    dialog('玩法 · 一步封路');
    body.innerHTML='<h3>'+(done?'青标无路可走，赤灯获胜。':'试着封住青标的出口')+'</h3><p>向相邻八方向移动一格。棋子离开的格点立即淹没，双方都不能再进入。轮到自己时无路可走，就输了。</p><div class="training" id="lesson-board" aria-label="三乘三练习局"></div><p id="lesson-message" aria-live="polite"></p><div class="dialog-actions"><button class="primary" id="lesson-done">返回对局</button></div>';
    [0,1,2,7,8,9,14,15,16].forEach((square,i)=>{
      const side=lesson.pos.indexOf(square);
      const type=side===0?'red':side===1?'blue':available.includes(square)?'target':'water';
      const b=document.createElement('button');b.className='cell '+(type==='water'?'water':type==='target'?'target':'');
      b.setAttribute('aria-label',['左上','上中','右上','左中','中央','右中','左下','下中','右下'][i]+' '+({blue:'青标',red:'赤灯',target:'可走格',water:'海水'}[type]));
      if(type==='red'||type==='blue')b.append(piece(type==='red'?0:1));
      if(!done&&type==='target')b.onclick=()=>{training(E.step(lesson,square));$('lesson-done').focus();};
      else {b.tabIndex=-1;b.onclick=()=>{if(!done)$('lesson-message').textContent='青标和海水都不能进入。试试中央的橙环。';};}
      $('lesson-board').append(b);
    });
    $('lesson-message').textContent=done?'中央格被赤灯占据，原来的左中格已经淹没。':'点击中央的橙环，让赤灯移入青标的最后一条出路。';
    $('lesson-done').onclick=()=>sheet.close();
    if(!done)body.querySelector('.target').focus();
  }
  $('rules').onclick=()=>training();
  saveNote();render();scheduleAI();
})();

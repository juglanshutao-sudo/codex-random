(() => {
  const E=SeedCircuit, $=id=>document.getElementById(id), key='seed-circuit.a93e6c.v1';
  let game=E.start(), selected=0, pending=null, anim=null, running=false, epoch=0, expanded=false;
  let liveMessage='';
  const reduce=()=>matchMedia('(prefers-reduced-motion: reduce)').matches;
  const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
  const who=p=>p===0?'你':'园丁';
  function save(){
    try{localStorage.setItem(key,JSON.stringify({seed:game.seed,actions:game.log.map(e=>[e.pit,e.slot]),pending:pending?.pit??null}));}
    catch {liveMessage='当前浏览器无法保存棋局。';}
  }
  function restore(){
    try{
      const v=JSON.parse(localStorage.getItem(key));
      if (!v) return;
      const s=E.replay(v.seed,v.actions);
      const a=(v.pending!==null && s.turn%2===0)?E.sow(s,v.pending):null;
      game=s;pending=a;selected=a?.pit??E.pits(s)[0];
    }catch{liveMessage='旧棋谱无法读取，已开启新季。';}
  }
  const seedIcon=c=>'<i aria-hidden="true" class="seed '+(c?'millet':'')+'"></i>';
  const count=(a,c)=>seedIcon(c)+E.crops[c]+' '+a[c];
  function makePits(){
    for(let i=0;i<8;i++){
      const el=document.createElement('button'), angle=(-112.5+45*i)*Math.PI/180;
      el.className='pit';el.dataset.pit=i;
      el.style.left=(50+37*Math.cos(angle))+'%';el.style.top=(50+38.5*Math.sin(angle))+'%';
      el.onclick=()=>{selected=i;draw();el.focus({preventScroll:true});};
      el.onkeydown=e=>{
        if(!['ArrowLeft','ArrowRight','ArrowDown','ArrowUp'].includes(e.key))return;
        e.preventDefault();
        const list=E.pits(game), pos=list.indexOf(i);
        const next=list[(pos+(['ArrowLeft','ArrowUp'].includes(e.key)?-1:1)+list.length)%list.length];
        selected=next; draw();document.querySelector('[data-pit="'+next+'"]').focus();
      };
      $('pits').append(el);
    }
  }
  function draw(){
    const done=game.turn>=16, human=game.turn%2===0 && !done, picking=human&&!pending&&!running;
    const preview=anim?.result??pending??(picking&&selected!=null?E.sow(game,selected):null);
    const board=anim?.board??pending?.board??game.board;
    $('round').textContent=String(Math.min(8,Math.floor(game.turn/2)+1)).padStart(2,'0');
    $('turnTag').textContent=done?'本季结束':human?'你的回合':'园丁的回合';
    $('study').disabled=(!human&&!done)||running;
    $('study').textContent=done?'复盘棋局':'推演这手';
    $('lot').textContent='LOT '+String(game.seed).padStart(3,'0');
    document.querySelectorAll('.pit').forEach((el,i)=>{
      el.disabled=!picking||board[i]===0;
      el.className='pit';
      if(board[i]===0)el.classList.add('empty');
      if(preview){
        if(i===preview.pit)el.classList.add('sel');
        if(preview.path.includes(i)&&i!==preview.pit)el.classList.add('route');
        if(i===preview.end)el.classList.add('land');
      }
      if(anim?.at===i)el.classList.add('live');
      el.setAttribute('aria-label',E.label(i)+' 苗床，'+E.crops[i%2]+'，现有 '+board[i]+' 粒');
      el.setAttribute('aria-pressed',String(preview?.pit===i));
      el.innerHTML='<span class="pithead">'+E.label(i)+' · '+E.crops[i%2]+'</span><span class="amount">'+seedIcon(i%2)+board[i]+'</span>';
    });
    const wallet=pending?.stock??game.stock;
    $('ledger').innerHTML=wallet.map((w,p)=>'<div class="score"><div class="scorehead"><span>'+who(p)+'</span><b>'+ (game.vp[p]+w[0]+w[1])+'</b></div><div class="wallet"><span>'+count(w,0)+'</span><span>'+count(w,1)+'</span><span>合约 '+game.vp[p]+' 分</span></div></div>').join('');
    const ready=pending?E.choices(game,pending):[-1];
    $('orders').innerHTML='';
    game.market.forEach((id,i)=>{
      const o=E.orders[id], can=ready.includes(i)&&!running;
      const card=document.createElement('button');card.className='order'+(can?' ready':'');card.disabled=!can;
      card.dataset.slot=i;card.innerHTML='<div><b>'+o.name+'</b><div class="cost">'+o.cost.map((n,c)=>n?count(o.cost,c):'').filter(Boolean).join('　')+'</div></div><div class="pay">+'+o.vp+'<small>'+(can?'交付订单':'合约分')+'</small></div>';
      card.onclick=()=>deliver(i);$('orders').append(card);
    });
    const jump=$('jump');
    jump.hidden=!pending||ready.length<=1||running;
    jump.textContent='查看 '+(ready.length-1)+' 份可交合约 ↓';
    const act=$('act');act.disabled=running||!human&&!done;
    const set=(stage,hint,action)=>{$('stage').textContent=stage;$('hint').textContent=hint;act.textContent=action;};
    if(done){
      const you=E.score(game,0), gardener=E.score(game,1);
      set('本季结算',you===gardener?'双方同分 · '+you+' 比 '+gardener:(you>gardener?'你赢得本季':'园丁赢得本季')+' · '+you+' 比 '+gardener,'再开一季');
    }else if(anim){
      set(human?'正在播种':'园丁正在播种',E.label(preview.pit)+' 出发，正向 '+E.label(preview.end)+' 苗床播种。','播种中');
    }else if(pending){
      const income=pending.take?'收获 '+pending.take+' '+E.crops[pending.crop]:'本手无收成';
      set('② 交货或留仓',income+'。'+(ready.length>1?'可点合约交货。':'库存尚不足以交货。'),'留仓过手');
    }else if(!human||running){set('园丁回合','园丁正在选择苗床与合约。','请稍候');}
    else if(preview){
      set('① 选苗床 · 预览落点',E.label(selected)+' → '+E.label(preview.end)+'，末坑落成 '+preview.count+' 粒，'+(preview.take?'留 1 收 '+preview.take+' '+E.crops[preview.crop]:'不在 2–4 粒内，无收成')+'。','确认播种');
    }
    if(liveMessage){$('hint').textContent+=' '+liveMessage;liveMessage='';}
    $('logToggle').hidden=game.log.length<=2;$('logToggle').textContent=expanded?'收起记录':'展开全部';$('logToggle').setAttribute('aria-expanded',String(expanded));
    const seen=game.log.map((r,i)=>({...r,i})).reverse().slice(0,expanded?16:2);
    $('history').innerHTML=seen.length?seen.map(r=>'<div class="entry"><small>'+String(Math.floor(r.i/2)+1).padStart(2,'0')+' 轮</small><span>'+who(r.i%2)+'从 '+E.label(r.pit)+' 播到 '+E.label(r.end)+'，'+(r.take?'收 '+r.take+' '+E.crops[r.crop]:'无收成')+'。'+(r.id!=null?'交付「'+E.orders[r.id].name+'」得 '+E.orders[r.id].vp+' 合约分。':'留仓。')+'</span></div>').join(''):'<p class="quiet">本季尚未落子。</p>';
  }
  async function animate(a,token){
    if(reduce())return;
    const board=game.board.slice();board[a.pit]=0;
    for(const point of a.path){
      if(epoch!==token)return;
      board[point]++;anim={board,at:point,result:a};draw();await sleep(Math.max(35,Math.min(150,820/a.path.length)));
    }
    if(epoch===token)anim=null;
  }
  async function humanSow(){
    if(running||pending||game.turn%2||game.turn>=16)return;
    running=true;const token=epoch,a=E.sow(game,selected);
    await animate(a,token);if(token!==epoch)return;
    pending=a;running=false;save();draw();
    ($('jump').hidden?$('act'):$('jump')).focus({preventScroll:true});
  }
  async function gardener(){
    if(running||game.turn>=16||game.turn%2!==1)return;
    const token=epoch;running=true;draw();
    await sleep(reduce()?0:400);if(epoch!==token)return;
    const m=E.bot(game), a=E.sow(game,m.pit);
    await animate(a,token);if(epoch!==token)return;
    game=E.finish(game,a,m.slot);running=false;selected=E.pits(game)[0];save();draw();
    if(!$('modal').open){
      returnToBoard();
      (game.turn===16?$('act'):document.querySelector('.pit.sel')).focus({preventScroll:true});
    }
  }
  function returnToBoard(){
    if(!matchMedia('(max-width:760px)').matches)return;
    const play=document.querySelector('.play');
    const top=play.getBoundingClientRect().top, bottom=$('act').getBoundingClientRect().bottom;
    if(top<0||bottom>innerHeight)play.scrollIntoView({block:'start'});
  }
  function deliver(slot){
    if(!pending||running)return;
    if(slot>=0)returnToBoard();
    game=E.finish(game,pending,slot);pending=null;selected=null;save();draw();gardener();
  }
  function modal(html){
    $('modalBody').innerHTML=html;
    $('modalBody').querySelector('h2').id='modalTitle';
    if(!$('modal').open)$('modal').showModal();
  }
  function restart(seed){
    epoch++;running=false;anim=null;game=E.start(seed);pending=null;selected=0;expanded=false;
    $('modal').close();save();draw();document.querySelector('.pit.sel').focus({preventScroll:true});
  }
  function season(){
    modal('<h2>开启播种季</h2><p>同一块地保留开局与订单顺序。换地会重排种子与合约。开始后将替换当前棋谱。</p><div class="dialog-actions"><button id="same" class="secondary">重玩同一块地</button><button id="next" class="primary">换一块地</button></div>');
    $('same').onclick=()=>restart(game.seed);$('next').onclick=()=>restart(game.seed===0xffffffff?1:game.seed+1);
  }
  function openStudy(){
    const finished=game.turn===16, positionLog=game.log.map(m=>[m.pit,m.slot]);
    let at=finished?14:game.turn, pit=finished?game.log[at].pit:pending?.pit??selected;
    modal('<h2>'+(finished?'棋局复盘':'田边推演')+'</h2><div class="study-controls">'+
      (finished?'<label>你的回合<select id="studyTurn"></select></label>':'')+
      '<label>试算苗床<select id="studyPit"></select></label></div><div id="studyResult" aria-live="polite"></div>'+
      '<p class="study-note">试算只使用公开合约。可能回应按园丁眼前的得分与凑单距离估计，未翻出的补牌暂为空位。</p>');
    const turnMenu=$('studyTurn');
    if(turnMenu){
      for(let t=0;t<16;t+=2)turnMenu.add(new Option('第 '+(t/2+1)+' 轮',t));
      turnMenu.value=String(at);
      turnMenu.onchange=()=>{at=Number(turnMenu.value);pit=game.log[at].pit;updateChoices();};
    }
    function state(){return finished?E.replay(game.seed,positionLog.slice(0,at)):game;}
    function updateChoices(){
      const st=state(), menu=$('studyPit');menu.replaceChildren();
      for(const i of E.pits(st))menu.add(new Option(E.label(i)+' · '+E.crops[i%2]+' · '+st.board[i]+' 粒',i));
      menu.value=String(pit);menu.onchange=()=>{pit=Number(menu.value);renderStudy();};
      renderStudy();
    }
    function renderStudy(){
      const st=state(), a=E.sow(st,pit), rows=E.study(st,pit), actual=finished?game.log[at]:null;
      const paid=id=>id===null?'留仓':'交「'+E.orders[id].name+'」';
      const result=$('studyResult');
      const prior=actual?'<p class="actual">实战从 '+E.label(actual.pit)+' 起手，'+paid(actual.id)+'。现在可试其他走法。</p>':'';
      const path=[pit,...a.path].map(E.label).join(' → ');
      result.innerHTML=prior+'<p class="trace"><b>'+path+'</b><br>末坑落成 '+a.count+' 粒，'+
        (a.take?'留 1 粒，收 '+a.take+' '+E.crops[a.crop]:'不在 2–4 粒内，本手无收成')+'。</p>'+
        '<h3>收成后的选择</h3>'+rows.map(r=>{
          const o=r.id===null?null:E.orders[r.id], reply=r.response;
          const cost=o?'付 '+o.cost.reduce((sum,n)=>sum+n,0)+' 粒换 '+o.vp+' 分，净增 '+r.net+' 分':'保留全部库存';
          const replyText=reply?'可能回应 · '+E.label(reply.pit)+' → '+E.label(reply.end)+'，'+
            (reply.take?'收 '+reply.take+' '+E.crops[reply.crop]:'无收成')+'，'+paid(reply.order)+'。':'本季在此结算。';
          return '<section class="study-option"><div><b>'+paid(r.id)+'</b><strong>总分 '+r.afterScore+'</strong></div>'+
            '<p>'+cost+'。余 '+r.stock[0]+' 青豆、'+r.stock[1]+' 金粟。</p><small>'+replyText+'</small></section>';
        }).join('')+
        (!finished&&!pending?'<button class="secondary" id="usePit">选用 '+E.label(pit)+' 苗床</button>':'');
      const use=$('usePit');
      if(use)use.onclick=()=>{selected=pit;$('modal').close();draw();document.querySelector('.pit.sel').focus({preventScroll:true});};
    }
    updateChoices();
  }
  $('study').onclick=openStudy;
  $('season').onclick=season;$('rules').onclick=()=>modal('<h2>玩法手册</h2><ol><li><b>选地播种。</b>双方共享八块苗床。取走一坑全部种子，顺时针依次各落一粒。点击苗床预览，再确认播种。</li><li><b>末粒收成。</b>最后的苗床落成 2、3 或 4 粒时，留 1 粒，其余按该地的作物入仓。其他数量不收。</li><li><b>交货或留仓。</b>用库存支付一张公用合约的标价，得到合约分并补牌；也可留仓过手。每手限一单。</li><li><b>本季结算。</b>你与园丁各走八手。合约分加未交库存（每粒 1 分），高分获胜，同分平局。剩余盘面不计分。</li></ol><p>Tab 移动焦点，方向键选地，Enter 或空格执行。浏览器自动保存已确认的进度。</p>');
  $('jump').onclick=()=>{
    const first=document.querySelector('.order.ready');
    if(first){first.scrollIntoView({block:'center'});first.focus({preventScroll:true});}
  };
  $('close').onclick=()=>$('modal').close();
  $('act').onclick=()=>{if(game.turn>=16)season();else if(pending)deliver(-1);else humanSow();};
  $('logToggle').onclick=()=>{expanded=!expanded;draw();};
  restore();makePits();draw();if(game.turn%2===1)gardener();
})();

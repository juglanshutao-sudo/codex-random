const E=Induction, $=id=>document.getElementById(id);
const storage='orrery.induction.line.1', roman=['I','II','III'], sig=['☼','☾','✧'];
const numSeed=n=>String(n).padStart(6,'0');
let game=E.create(417), selected=4, cursor=0;
let savedTurn=null;
// A draft belongs to one saved position. A rule picker never writes the game record.
const draftKey=turn=>storage+'.rule.'+(turn ?? 'opening');
try {
  savedTurn=localStorage.getItem(storage);
  const saved=JSON.parse(savedTurn);
  if(saved && saved.format===1){game=E.replay(saved.seed,saved.actions); if(E.all.includes(saved.selected))selected=saved.selected;}
  const draft=JSON.parse(localStorage.getItem(draftKey(savedTurn)));
  if(E.all.includes(draft))selected=draft;
} catch {}
function save(){
  const next=JSON.stringify({format:1,seed:game.seed,actions:game.actions,selected});
  try {
    // An explicit deal may return to exactly the same seed and empty history.
    localStorage.removeItem(draftKey(next));
    localStorage.setItem(storage,next);
    if(next!==savedTurn)localStorage.removeItem(draftKey(savedTurn));
    savedTurn=next;
  } catch {}
}
function chooseRule(rule){
  try {
    if(localStorage.getItem(storage)!==savedTurn){
      location.reload();
      return;
    }
    localStorage.setItem(draftKey(savedTurn),String(rule));
  } catch {}
  selected=rule;
  $('rule').value=selected;
  $('ruletext').textContent=E.rules[selected][1];
}
function card(c){
  return '<div class="card s'+E.suit(c)+'"><div class="frame"><span class="roman">'+roman[E.rank(c)-1]+'</span><canvas class="art" data-suit="'+E.suit(c)+'" aria-hidden="true"></canvas><span class="cardname">'+E.name(c)+'</span></div></div>';
}
function draw() {
  $('case').textContent='局号 '+numSeed(game.seed);
  $('trials').textContent=game.trials;
  $('seals').textContent=game.seals;
  $('tablecount').textContent='已接受 '+game.line.length+' 张';
  $('rail').innerHTML=game.line.map((c,i)=>{
    const current=i===game.line.length-1;
    const failures=game.evidence.filter(e=>!e.yes&&e.at===i&&e.source!=='judge');
    return '<div class="node '+(current?'current':'')+'">'+card(c)+'<div class="tag">'+(current?'当前前驱':(i===0?'起始牌':'已通过'))+'</div>'+failures.map(e=>'<div class="reject">× 拒 '+E.name(e.b)+'</div>').join('')+'</div>';
  }).join('');
  document.querySelectorAll('.art').forEach(c=>engrave(c,Number(c.dataset.suit)));
  $('rail').scrollLeft=$('rail').scrollWidth;
  $('rule').value=selected;$('ruletext').textContent=E.rules[selected][1];
  $('message').replaceChildren();
  if(game.status==='open'){
    const msg=document.createElement('span');
    msg.textContent=game.lastMessage||'观察开局牌例，再从下方选一张试牌。';
    $('message').append(msg);
    if(!game.trials)$('message').append(' 试牌已用尽，请在手册盖印。');
  } else {
    $('message').innerHTML='<div class="statusline"><b>'+ (game.status==='won'?'已破译':'封印耗尽')+' · '+E.rules[game.secret][0]+'</b><button id="result">查看结案</button></div>';
    $('result').onclick=outcome;
  }
  const done=game.status!=='open';
  document.querySelectorAll('.handcard').forEach(b=>b.disabled=done||!game.trials);
  $('claim').disabled=done;$('rule').disabled=done;
  $('plan').disabled=done || !game.trials;
  celestial($('sky'));
}
function show(title,body){
  $('modal').innerHTML='<h2>'+title+'</h2>'+body;
  if(!$('dialog').open)$('dialog').showModal();
  $('dialog').scrollTop=0;
}
function finishMove(kind,value,compare){
  E.move(game,{kind,value,compare});save();draw();
  if(game.status!=='open')outcome();
  else if(kind==='claim'){
    const e=game.evidence.at(-1);
    show('裁判给出了反例','<p>「'+E.rules[value][0]+'」与下面的裁定冲突。这对牌可在当前前驱直接验证。</p><div class="tape"><strong>'+E.name(e.a)+' → '+E.name(e.b)+'</strong><br>假说预测'+(e.yes?'拒绝':'通过')+'，实际应'+(e.yes?'通过':'拒绝')+'。</div><p>反例已存入局谱，主线仍止于 '+E.name(E.last(game))+'。你还有 '+game.seals+' 枚裁定印。</p><button class="action" id="revise">修正假说</button>');
    $('revise').onclick=()=>{$('dialog').close();$('rule').focus();};
  }
}
function outcome(){
  const choices=E.possible(game), won=game.status==='won';
  show(won?'规则已破译':'裁定印已用尽','<div class="tape">本局规则 <strong>'+E.rules[game.secret][0]+'</strong><br>'+E.rules[game.secret][1]+'</div><p>'+game.lastMessage+'</p><p>使用 '+(6-game.trials)+' 次试牌和 '+(2-game.seals)+' 枚印。结案时证据'+(choices.length===1?'已唯一锁定这条规则。':'仍与 '+choices.length+' 种规则相容。')+'</p><button class="action" id="read">逐步复盘</button><button class="action" id="again">再开一局</button>');
  $('read').onclick=()=>openJournal(0);$('again').onclick=openDeal;
}
function desc(e){return E.name(e.a)+' → '+E.name(e.b)+' · '+(e.yes?'通过':'拒绝');}
const verdict=yes=>yes?'通过':'拒绝';
function claimEvidence(rule) {
  const conflicts=game.evidence.filter(e=>!E.agrees(rule,e));
  const e=conflicts.filter(e=>e.source==='judge' && e.guess===rule).at(-1) || conflicts.at(-1);
  if(!e) return '';
  const origin={opening:'开局牌例',test:'你的试牌',judge:'裁判反例'}[e.source];
  return '<div class="tape" id="known-conflict"><strong>已有反证 · '+origin+'</strong><br>主线第 '+(e.at+1)+' 张 '+E.name(e.a)+' → '+E.name(e.b)+'<br>这条假说预测'+verdict(!e.yes)+'，记录为'+verdict(e.yes)+'。</div>';
}
function openLedger(){
  show('规则对照册','<p>十条规则中恰有一条为真。展开条目可核对证据，或把它记为待检验的假说。</p>'+E.rules.map((r,i)=>{
    const bad=game.evidence.find(e=>!E.agrees(i,e));
    return '<details><summary>'+r[0]+' <small>· '+(bad?'已见反证':'与记录相容')+'</small></summary><p>'+r[1]+'</p><p>'+(bad?'反证：'+desc(bad):'目前观测皆符合。')+'</p>'+(game.status==='open'?'<button class="action choose" data-r="'+i+'">记为我的假说</button>':'')+'</details>';
  }).join(''));
  document.querySelectorAll('.choose').forEach(b=>b.onclick=()=>{$('dialog').close();chooseRule(Number(b.dataset.r));$('claim').focus();});
}
const names=pool=>pool.map(r=>E.rules[r][0]).join('、')||'无';
function splitView(groups) {
  return '<div class="splitgroups">'+[['预测通过',groups.pass],['预测拒绝',groups.reject]].map(([label,pool])=>
    '<div><strong>'+label+' · '+pool.length+'</strong><p>'+names(pool)+'</p></div>').join('')+'</div>';
}
function openPlanner() {
  const candidates=E.possible(game), predecessor=E.last(game);
  const options=candidates.map(r=>'<option value="'+r+'">'+E.rules[r][0]+'</option>').join('');
  const paired=candidates.length>1;
  const pickers=paired?'<div class="pairpick"><label>假说甲<select id="hyp-a">'+options+'</select></label><label>假说乙<select id="hyp-b">'+options+'</select></label></div>':
    '<p>桌上证据只与「'+names(candidates)+'」相容。</p>';
  show('比较试牌预测','<p>当前前驱是 <strong>'+E.name(predecessor)+'</strong>。选牌查看相容假说的预测；确认试出时才消耗试牌。</p>'+pickers+
    '<label class="cardpick">实验牌<select id="probe"><option value="">选择一张牌</option>'+E.cards.map(c=>'<option value="'+c+'">'+E.name(c)+'</option>').join('')+'</select></label>'+
    '<div id="forecast" aria-live="polite"></div><button class="action" id="run-probe" disabled>试出这张牌 · 1 次</button>');
  let pair=paired?[candidates.includes(selected)?selected:candidates[0],null]:[];
  if(paired) pair[1]=candidates.find(r=>r!==pair[0]);
  function update() {
    if(paired){$('hyp-a').value=pair[0];$('hyp-b').value=pair[1];}
    const value=$('probe').value;
    $('run-probe').disabled=value==='';
    if(value===''){$('forecast').replaceChildren();return;}
    const card=Number(value),groups=E.partition(candidates,predecessor,card);
    let explanation='';
    if(paired) {
      const [a,b]=pair.map(r=>E.predicts(r,predecessor,card));
      explanation='<div class="tape"><strong>'+(a===b?'这张牌无法区分甲、乙':'这张牌能区分甲、乙')+'</strong><br>甲预测'+verdict(a)+'，乙预测'+verdict(b)+'。</div>';
    }
    $('forecast').innerHTML=explanation+splitView(groups);
  }
  if(paired) ['hyp-a','hyp-b'].forEach((id,i)=>$(id).onchange=()=>{
    const other=1-i, value=Number($(id).value);
    if(value===pair[other]) pair[other]=pair[i];
    pair[i]=value;update();
  });
  $('probe').onchange=update;
  $('run-probe').onclick=()=>{
    const card=Number($('probe').value);
    $('dialog').close();
    finishMove('test',card,paired?pair:undefined);
    $('message').focus();
  };
  update();
}
function openJournal(index=game.actions.length){
  cursor=index;
  const s=E.replay(game.seed,game.actions.slice(0,cursor)),act=s.actions.at(-1);
  const title=act?(act.kind==='test'?'试出 '+E.name(act.value):'提交「'+E.rules[act.value][0]+'」'):'开局牌例';
  let beforeTrial='';
  if(act?.kind==='test'){
    const prior=E.replay(game.seed,game.actions.slice(0,cursor-1));
    const groups=E.partition(E.possible(prior),E.last(prior),act.value);
    beforeTrial='<details><summary>试出前的预测分组</summary><p>当时前驱 '+E.name(E.last(prior))+' → '+E.name(act.value)+'</p>'+
      (act.compare?'<p>当时比较了 '+names(act.compare)+'。</p>':'')+splitView(groups)+'</details>';
  }
  show('逐步局谱','<div class="series" style="color:#765c35">局号 '+numSeed(game.seed)+'　·　步骤 '+cursor+' / '+game.actions.length+'</div><h3>'+title+'</h3><div class="tape">'+(s.lastMessage||'裁判给出一张起始牌、一个拒绝旁例和两张通过牌。')+'</div><p class="sequence">主线　'+s.line.map(E.name).join(' → ')+'</p><p>剩余试牌 '+s.trials+'　·　裁定印 '+s.seals+'　·　相容规则 '+E.possible(s).length+'</p><p>当步相容：'+names(E.possible(s))+'</p>'+beforeTrial+'<details><summary>查看本步以前的全部证据</summary>'+s.evidence.map(e=>'<p>'+({opening:'开局',test:'试牌',judge:'反例'}[e.source])+' · '+desc(e)+'</p>').join('')+'</details><nav><button class="action" id="prev">← 上一步</button><button class="action" id="next">下一步 →</button></nav>');
  $('prev').disabled=cursor===0;$('next').disabled=cursor===game.actions.length;
  $('prev').onclick=()=>openJournal(cursor-1);$('next').onclick=()=>openJournal(cursor+1);
}
function openDeal(){
  const seed=crypto.getRandomValues(new Uint32Array(1))[0]%1000000;
  show('开启新牌局','<p>使用同一个局号，会得到相同的秘密规则和开局牌例。开始后会替换当前保存的牌局。</p><form id="deal"><label for="seed">局号（0–999999）</label><p><input type="number" inputmode="numeric" required min="0" max="999999" step="1" id="seed" value="'+seed+'"> <button type="button" class="action" id="same">使用本局号</button></p><button class="action">开始牌局</button></form>');
  $('same').onclick=()=>{$('seed').value=game.seed;};$('deal').onsubmit=e=>{
    e.preventDefault();if(!$('deal').reportValidity())return;
    game=E.create(Number($('seed').value));selected=4;save();$('dialog').close();draw();window.scrollTo(0,0);
  };
}
$('rule').innerHTML=E.rules.map((r,i)=>'<option value="'+i+'">'+r[0]+'</option>').join('');
$('rule').onchange=()=>chooseRule(Number($('rule').value));
$('hand').innerHTML=E.suits.map((s,i)=>'<div class="house">'+[1,2,3].map(n=>'<button class="handcard s'+i+'" data-card="'+(i*3+n-1)+'" aria-label="试出 '+s+' '+n+'"><span aria-hidden="true" class="sig">'+sig[i]+'</span><strong>'+n+'</strong><small>'+s+'</small></button>').join('')+'</div>').join('');
document.querySelectorAll('.handcard').forEach(b=>b.onclick=()=>finishMove('test',Number(b.dataset.card)));
$('close').onclick=()=>$('dialog').close();
$('claim').onclick=()=>{
  show('提交「'+E.rules[selected][0]+'」','<p>'+E.rules[selected][1]+'</p>'+claimEvidence(selected)+'<p>提交将使用 1 枚裁定印。猜中即结案，猜错会得到裁判的反例。你还有 '+game.seals+' 枚印。</p><button class="action" id="confirm">确认盖印</button><button class="action" id="back">继续试牌</button>');
  $('confirm').onclick=()=>finishMove('claim',selected);$('back').onclick=()=>$('dialog').close();
};
$('plan').onclick=openPlanner;
$('ledger').onclick=openLedger;$('new').onclick=openDeal;$('journal').onclick=$('replay').onclick=()=>openJournal();
$('help').onclick=()=>show('玩法','<ol><li>每张牌有星纹（日、月、星）和点数（1、2、3）。当前前驱是主线最右侧的牌。</li><li>先读开局牌例。点下方一张试牌，裁判根据它与当前前驱的关系裁定。通过则加入主线；拒绝则挂在原前驱下。九张牌均可重复试。</li><li>在手册核对十条规则。优先试出一张各候选预测不同的牌，就能排除一部分候选。</li><li>每局有六次试牌、两枚印。猜中立即获胜，错误盖印给出反例，两印皆错即败。试牌用尽后仍可盖印。</li></ol><p>进度自动保存在本浏览器。局谱可逐步复盘。</p>');
draw();
new ResizeObserver(()=>celestial($('sky'))).observe($('sky'));

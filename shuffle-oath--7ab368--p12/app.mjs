import {SIGNS,prepare,trace,groups,check,counter,nearestFailure} from './engine.mjs'
const $=s=>document.querySelector(s)
const blank=()=>({format:'shuffle-oath/1',k:3,cut:0,dealt:0,rule:'deal',moves:'',prediction:''})
let rec=blank(),stage='deal',viewRule='deal',step=null,messageTimer
let search=null,origin=null
const phase=['deal','mix','predict','show']
const ruleNames={deal:'逐张反发',lift:'整叠搬起',swap:'先交换顶上两张',offset:'分组起点移一张'}
const symbols=[
'<circle cx="12" cy="12" r="5"/><path d="M12 1v4m0 14v4M1 12h4m14 0h4M4 4l3 3m10 10 3 3M4 20l3-3M17 7l3-3"/>',
'<path d="M18 3a10 10 0 1 0 3 15A10 10 0 0 1 18 3Z"/><path d="m18 5 .8 2 2.2.3-1.7 1.4.6 2.1-1.9-1.2-1.9 1.2.6-2.1L15 7.3l2.2-.3Z" fill="currentColor" stroke="none"/>',
'<path d="m12 1 2.8 7.9 7.8 3.1-7.8 2.8L12 23l-2.8-8.2L1 12l8.2-3.1Z"/><path d="m5 4 2 2m10 12 2 2M4 20l2-2M18 6l2-2"/>',
'<path d="M1 12Q12-3 23 12 12 27 1 12Z"/><circle cx="12" cy="12" r="4"/>']
function icon(i){return '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">'+symbols[i]+'</svg>'}
function sign(i){return '<span class="sign">'+icon(i)+SIGNS[i]+'</span>'}
function note(msg){$('#notice').textContent=msg;clearTimeout(messageTimer);messageTimer=setTimeout(()=>$('#notice').textContent='',3200)}
function action(key,label,cls='secondary',disabled=false){return '<button data-a="'+key+'" class="'+cls+'" '+(disabled?'disabled':'')+'>'+label+(cls==='primary'?'<span aria-hidden="true">→</span>':'')+'</button>'}
function modal(content){$('#dialogbody').innerHTML=content;$('#dialog').showModal()}
function disk(){try{return check(JSON.parse(localStorage.getItem('shuffle-oath-last')))}catch{return null}}
function stash(){try{localStorage.setItem('shuffle-oath-last',JSON.stringify(rec))}catch{}}
function start(){search=null;origin=null;rec=blank();stage='deal';step=null;viewRule='deal';render()}
function pile(side,n,clickable,operation){
  const which=side==='left'?'左':'右'
  return '<button class="pile '+side+'" '+(clickable?'data-a="'+operation+'"':'disabled')+' aria-label="'+which+'叠，'+n+' 张'+(clickable?'，'+(operation==='give'?'发一张至左叠':'取一张'):'')+'"><span class="'+(n?'cardback':'emptycard')+'">'+(n?'':'<b>◇</b>空叠')+'</span><span class="pilelabel">'+which+'叠 · <b>'+n+'</b> 张</span></button>'
}
function legend(){return '<div class="legend"><div class="legendleft"><strong>本场符印</strong><div class="signs">'+SIGNS.slice(0,rec.k).map((_,i)=>sign(i)).join('')+'</div></div><span class="deckmeta">'+rec.k+' 种符印 × 4 轮 · '+rec.k*4+' 张牌</span></div>'}
function miniface(id){const s=id%rec.k;return '<span class="mini s'+s+'" title="'+SIGNS[s]+' · 原牌 '+(id+1)+'" aria-label="'+SIGNS[s]+'，原牌 '+(id+1)+'">'+icon(s)+'<small>#'+String(id+1).padStart(2,'0')+'</small></span>'}
function spread(gs){return '<div class="spread">'+gs.map(({ids,good},i)=>'<div class="cluster '+(good?'':'bad')+'"><small>第 '+(i+1)+' 组 · '+(good?'集齐':'有重复')+'</small><div class="cards">'+ids.map(miniface).join('')+'</div></div>').join('')+'</div>'}
function progress(text,index){return '<div class="steps" aria-hidden="true">'+phase.map((_,i)=>'<i class="'+(i<=index?'on':'')+'"></i>').join('')+'</div><div class="eng">ACT '+['I','II','III','IV'][index]+' &nbsp;/&nbsp; '+text+'</div>'}
function side(text,title,p,buttons){return progress(text,phase.indexOf(stage))+'<h2>'+title+'</h2><p>'+p+'</p><div class="actions">'+buttons+'</div>'}
function label(s){return '<div class="tablelabel">'+s+'</div>'}
function track(){return '<div class="track" aria-hidden="true">'+Array.from({length:rec.k*4},(_,i)=>'<i class="'+(rec.moves[i]||'').toLowerCase()+'"></i>').join('')+'</div>'}
function restoreFocus(id){if(id){const q=document.querySelector('[data-a="'+id+'"]:not(:disabled)');if(q)q.focus({preventScroll:true})}}
function replayTable(examine,n){
  const at=trace(examine,step)
      $('#table').innerHTML=label('逐手复演 · REPLAY')+'<div class="spread">'+(at.out.length?'<div class="cards" style="flex-wrap:wrap">'+at.out.map(miniface).join('')+'</div>':'尚未取牌')+'</div><div class="tablefoot">第 '+step+' / '+n+' 手 · 左余 '+at.left.length+' · 右余 '+at.right.length+'</div>'
}
function render(){
  const keyboard=document.activeElement?.matches(':focus-visible'),active=keyboard&&document.activeElement?.dataset.a
  const desk=$('#desk'),table=$('#table'),below=$('#below'),n=4*rec.k
  let state=trace(rec)
  below.innerHTML=legend()
  if(stage==='deal'){
    desk.innerHTML=side('THE DEAL','亲手分牌','从右叠顶上取牌，一张张盖到左叠。发多少张，由你决定。',action('give','发一张到左叠','primary',!state.right.length)+action('startmix','开始交织')+action('settings','调整符印与切点','minor',rec.dealt>0))
    table.innerHTML=label('分牌台 · THE DEAL')+'<div class="piles">'+pile('left',rec.dealt,false)+pile('right',n-rec.dealt,n>rec.dealt,'give')+'</div><div class="tablefoot">已发 '+rec.dealt+' / '+n+' 张 · 切点 '+rec.cut+'</div>'
  } else if(stage==='mix'){
    desk.innerHTML=side('THE WEAVE','两叠交织','每次任选一叠，放出它的顶牌。连续从同一边取也可以。',action('L','取左叠一张','secondary',!state.left.length)+action('R','取右叠一张','secondary',!state.right.length)+action('undo','撤回上一手','minor',!rec.moves.length))
    table.innerHTML=label('交织台 · THE WEAVE')+'<div class="piles">'+pile('left',state.left.length,!!state.left.length,'L')+pile('right',state.right.length,!!state.right.length,'R')+'</div><div class="tablefoot">'+track()+'已入列 '+rec.moves.length+' / '+n+' 张'+(rec.moves?' · 上手取'+(rec.moves.at(-1)==='L'?'左':'右')+'叠':'')+'</div>'
  } else if(stage==='predict'){
    desk.innerHTML=side('THE OATH','签下预测','即将每 '+rec.k+' 张分成一组。你猜，这四组暗牌会出现什么？签下后才能翻面。',action('all','每组都能集齐符印','primary')+action('repeat','至少一组有重复'))
    table.innerHTML=label('封签台 · THE OATH')+'<div class="seal" aria-hidden="true">✧</div><div class="lt">Face down.</div><div class="tablefoot">'+n+' 张牌已封好 · 等待你的预测</div>'
  } else {
    const examine={...rec,rule:viewRule}, gs=groups(examine),bad=gs.findIndex(g=>!g.good)
    const predicted=rec.prediction==='all'?'每组集齐':'至少一组重复'
    const hit=(groups(rec).every(g=>g.good))===(rec.prediction==='all')
    desk.innerHTML=side('THE REVEAL',viewRule===rec.rule?(hit?'预测命中':'预言之外'):'重做准备','你签下「'+predicted+'」。原局'+(groups(rec).every(g=>g.good)?'四组都集齐了符印。':'出现了重复符印。')+(viewRule===rec.rule?'每张牌的小号可用于复核。':'现在用同一取牌顺序检验另一种准备。'),action('again','另开一桌','primary')+action('download','下载本局局谱'))
    if(step===null){table.innerHTML=label('摊牌 · THE REVEAL')+spread(gs)+'<div class="tablefoot">'+ruleNames[viewRule]+' · '+(bad<0?'四组都集齐':'最先出错的是第 '+(bad+1)+' 组')+'</div>'}else{
      replayTable(examine,n)
    }
    below.innerHTML='<div class="review"><h3>复演这场牌局</h3><p>从切点 '+rec.cut+' 起步，向左发 '+rec.dealt+' 张。L 表示左叠，R 表示右叠。</p><div class="log">'+rec.moves.split('').join(' ')+'</div><label>复演手数 <input id="scrub" type="range" min="0" max="'+n+'" value="'+(step===null?n:step)+'"> <output>'+(step===null?n:step)+' / '+n+'</output></label><div class="row">'+action('full','摊开各组')+action('why','读解魔术')+'</div><h3>若改变一个条件</h3><p>保留你的每一手，改变准备或分组后再看。某些错洗也会碰巧集齐。</p><div class="row">'+Object.entries(ruleNames).map(([key,name])=>'<button data-a="rule-'+key+'" aria-pressed="'+(viewRule===key)+'">'+(viewRule===key?'✓ ':'')+name+'</button>').join('')+'</div>'+action('example','打开必败示例牌序','minor')+(viewRule!=='deal'?'<h3>寻找离本局最近的反例</h3><p>保留切点与左右叠张数，只换取牌顺序。以不同手的数量衡量距离。</p>'+action('find','搜索这种准备的全部洗序'):'')+(search?'<p id="certificate" role="status">共 '+search.examined+' 条洗序，'+search.failures+' 条出现重复。'+(search.witness?'最近的反例需改变 '+search.distance+' 手，第 '+search.firstGroup+' 组最先重复。':'在这个切点和这副分叠下，没有反例。')+'</p>'+(search.witness?action('load-witness','复演这条反例'):''):'')+(origin?action('origin','回到搜索前的局谱'):'')+'</div>'
    $('#scrub').oninput=e=>{step=Number(e.target.value);replayTable(examine,n);below.querySelector('output').textContent=step+' / '+n}
  }
  restoreFocus(active)
}
function openRecord(raw){const valid=check(raw);search=null;origin=null;rec=valid;stage='show';step=null;viewRule=rec.rule;render()}
function cutOptions(k){return Array.from({length:4*k},(_,i)=>'<option '+(rec.cut===i?'selected':'')+' value="'+i+'">'+i+'</option>').join('')}
function act(a){
  if(a==='give'&&stage==='deal'&&rec.dealt<rec.k*4){rec.dealt++;render();return}
  if(a==='startmix'){stage='mix';render();return}
  if(a==='undo'){rec.moves=rec.moves.slice(0,-1);render();return}
  if(a==='L'||a==='R'){
    const next={...rec,moves:rec.moves+a};try{trace(next)}catch{return}rec=next
    if(rec.moves.length===rec.k*4)stage='predict'
    render();return
  }
  if(a==='all'||a==='repeat'){rec.prediction=a;stage='show';viewRule=rec.rule;stash();render();return}
  if(a.startsWith('rule-')){search=null;viewRule=a==='rule-deal'?'deal':counter(rec,a.slice(5)).rule;step=null;render();return}
  if(a==='find'){search=nearestFailure(rec,viewRule);render();return}
  if(a==='load-witness'&&search?.witness){const prior=rec;openRecord(search.witness);origin=prior;render();return}
  if(a==='origin'&&origin){openRecord(origin);return}
  if(a==='full'){step=null;render();return}
  if(a==='again'){start();return}
  if(a==='last'){openRecord(disk());$('#dialog').close();return}
  if(a==='settings'){modal('<h3>准备牌组</h3><p>选择每个周期的符印数，再从牌顶切走几张移到底部。牌组由四个完整周期组成。</p><label>符印种数 <select id="k">'+[2,3,4].map(i=>'<option '+(i===rec.k?'selected':'')+'>'+i+'</option>').join('')+'</select></label><label>切走张数 <select id="cut">'+cutOptions(rec.k)+'</select></label>'+action('apply','放回牌桌','primary'));$('#k').onchange=()=>$('#cut').innerHTML=cutOptions(+$('#k').value);return}
  if(a==='apply'){rec.k=+$('#k').value;rec.cut=+$('#cut').value;$('#dialog').close();render();return}
  if(a==='why'){modal('<h3>两段连续的圆环</h3><p>把一种周期想成圆环。从分界线起，左叠往回取，右叠往前取。一组开始时，先前取走的总数是周期长度的整数倍，两边的下一张恰在圆环上相邻的位置。</p><p>向左取几张，就用向右的牌补完这一圈。因此每组覆盖整个周期，各符印恰好一次。切牌只移动圆环的起点。把左叠整包搬起、错置一牌或移动分组边界，都会打破这个推理的条件。</p>');return}
  if(a==='download'){const url=URL.createObjectURL(new Blob([JSON.stringify(rec,null,2)],{type:'application/json'}));const link=document.createElement('a');link.href=url;link.download='shuffle-oath.json';link.click();setTimeout(()=>URL.revokeObjectURL(url),2000);return}
  if(a==='example'){openRecord({format:'shuffle-oath/1',k:3,cut:0,dealt:3,rule:'lift',moves:'LRLRLRRRRRRR',prediction:'all'});note('已打开独立反例 · 整叠搬起');return}
}
document.addEventListener('click',e=>{const b=e.target.closest('[data-a]');if(b&&!b.disabled)act(b.dataset.a)})
$('#close').onclick=()=>$('#dialog').close()
$('#help').onclick=()=>modal('<h3>四步演一场近景魔术</h3><p>先定周期和切点，再把任意张牌逐张发到左叠。点「开始交织」，随后自由选择每次从哪一叠取顶牌。</p><p>全副牌入列后，预测四组是否都集齐符印。翻开结果，在复演区逐手查验，或用同一手序尝试另一种准备。</p><p>每一步都能使用 Tab 和 Enter。完整局谱可下载，再从顶部「打开局谱」读回。</p>'+(disk()?action('last','重开最近完成的局谱','secondary'):''))
$('#open').onclick=()=>$('#file').click()
$('#file').onchange=async e=>{const f=e.target.files[0];if(!f)return;try{if(f.size>12000)throw new Error('局谱太大');openRecord(JSON.parse(await f.text()));note('已打开并逐手验证局谱')}catch(err){note('未能打开：'+(err instanceof SyntaxError?'JSON 格式有误':err.message))}e.target.value=''}
render()

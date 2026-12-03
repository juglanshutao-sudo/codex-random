import {initial,prepare,play,topology,nearest,split,distance} from './engine.mjs'
import {samples,freeBoard} from './samples.mjs'

const $=id=>document.getElementById(id), svg=$('board'), dialog=$('dialog')
const ns='http://www.w3.org/2000/svg', storeKey='sprout-atlas.score.v1'
const colors=['#406c50','#a65f43'], inks=['青墨','赤墨']
const name=i=>String.fromCharCode(65+i)
function element(tag,attrs,parent){
  const el=document.createElementNS(ns,tag)
  for(const [key,val] of Object.entries(attrs))el.setAttribute(key,val)
  parent.append(el)
  return el
}
const line=(p,close=false)=>p.map(([x,y],i)=>(i?'L':'M')+x.toFixed(3)+' '+y.toFixed(3)).join(' ')+(close?'Z':'')
function sprig(target,transform){
  const g=element('g',{transform,stroke:'currentColor','stroke-width':1,fill:'none','stroke-linecap':'round'},target)
  const leaf=(x,y,deg,length,width)=>{
    const v=element('g',{transform:'translate('+x+' '+y+') rotate('+deg+')'},g)
    element('path',{d:'M0 0Q'+width+' '+(-length*.46)+' 0 '+(-length)+'Q'+(-width*.95)+' '+(-length*.48)+' 0 0M0 0Q2 '+(-length*.5)+' 0 '+(-length)},v)
    for(let j=2;j<=8;j++){
      const f=j/10, w=width*1.8*f*(1-f), yy=-length*f
      element('path',{d:'M1 '+yy+'l'+w+' '+(-length*.14)+'M1 '+yy+'l'+(-w)+' '+(-length*.13),opacity:.67,'stroke-width':.65},v)
    }
  }
  element('path',{d:'M0 1Q36 -5 68 -25Q107 -47 145 -76M1 3Q45 -5 77 -29'},g)
  for(const branch of [[32,-7,-50,40,12],[49,-14,80,40,12],[65,-23,-30,43,12],[82,-34,75,44,11],[99,-45,-20,39,11],[116,-57,67,34,9],[130,-66,10,27,7],[139,-71,53,24,6]])leaf(...branch)
}
sprig($('herb'),'translate(23 95) rotate(6)')
sprig(document.querySelector('.turn-art'),'translate(5 102) rotate(-26) scale(.72)')
let config, key, states, cursor, draft=null, pending=null, method='draw', keyboardPoint=null, capture=null, feedback=null
const state=()=>states[cursor], latest=()=>states.at(-1), review=()=>cursor!==states.length-1
function build(id,extra=[]){
  const cfg=samples[id]||(/^free[1-4]$/.test(id)?freeBoard(+id.at(-1)):null)
  if(!cfg)throw Error('未知棋谱')
  const seq=[initial(cfg.seeds)]
  for(const move of [...cfg.moves,...extra]){
    if(!topology(seq.at(-1)).canMove)throw Error('棋谱越过终局')
    seq.push(play(seq.at(-1),move))
  }
  config=cfg;key=id;states=seq;cursor=seq.length-1;clearPen()
}
function save(){
  try{localStorage.setItem(storeKey,JSON.stringify({key,extra:latest().moves.slice(config.moves.length)}))}catch{}
}
function clearPen(){draft=null;pending=null;feedback=null;keyboardPoint=null;capture=null}
function load(){
  try{const stored=JSON.parse(localStorage.getItem(storeKey));build(stored.key,stored.extra);return}catch{}
  build('bay')
}
function openBoard(id){build(id);save();dialog.close();render()}
function tell(text,kind=''){feedback={text,kind};status()}
function status(){
  const finished=!topology(state()).canMove
  const description=review()?'正在回看第 '+cursor+' 手。用左右箭头浏览棋谱，或返回最新局面。':finished?'本局已封笔。点“重试”再来一局，或逐手回看落笔记录。':pending?'在线上点选位置种下新点，或选择“种在中点”完成这手。':draft?(method==='tap'?'点空处添加折点，点种点结束连线。':'保持按下，绕开所有旧线，在目标种点松开。'):method==='tap'?'点一个种点起笔，逐点布线，再点目标种点收笔。':'从有余枝的种点拖出一笔，绕开旧线，在种点松开。'
  $('status').className='status '+(feedback?.kind||'')
  $('status').textContent=feedback?.text||description
  $('midpoint').hidden=!pending;$('cancel').hidden=!pending&&!draft
}
function drawBoard(){
  const art=$('art');art.replaceChildren()
  const s=state(),t=topology(s)
  for(const ring of t.rings.filter(r=>r.area>0)){
    element('path',{d:line(ring.poly,true),fill:'#8ca775',opacity:'.12','fill-rule':'evenodd'},art)
  }
  s.moves.forEach((m,i)=>element('path',{d:line(m.path),stroke:colors[i%2],'stroke-width':3.2,fill:'none','stroke-linejoin':'round','stroke-linecap':'round'},art))
  const path=pending?.path||draft?.path
  if(path?.length)element('path',{d:line(path),fill:'none',stroke:colors[cursor%2],'stroke-width':3,'stroke-dasharray':'6 4','stroke-linejoin':'round','stroke-linecap':'round'},art)
  s.nodes.forEach((n,i)=>{
    const [x,y]=n.p,lives=3-n.degree,group=element('g',{'data-seed':name(i),'aria-label':name(i)+'，余枝 '+lives},art)
    element('title',{},group).textContent=name(i)+' · '+lives+' 枝可用'
    if(lives){
      element('circle',{cx:x,cy:y,r:10.6,fill:'#f4f5e8',stroke:'#c0cbb4','stroke-width':1},group)
      for(let j=0;j<lives;j++){
        const angle=-Math.PI/2+j*2*Math.PI/lives, a=angle-.55,b=angle+.55
        element('path',{d:'M'+(x+Math.cos(a)*10.6)+' '+(y+Math.sin(a)*10.6)+' A10.6 10.6 0 0 1 '+(x+Math.cos(b)*10.6)+' '+(y+Math.sin(b)*10.6),stroke:'#406748','stroke-width':2.5,fill:'none','stroke-linecap':'round'},group)
      }
    }
    element('circle',{cx:x,cy:y,r:lives?4.9:4.2,fill:lives?'#335640':'#f5f3e7',stroke:lives?'#335640':'#7c846f','stroke-width':1.7},group)
    element('text',{x:x+12,y:y-11,'font-family':'Georgia, serif','font-size':16,'font-style':'italic','font-weight':600,fill:lives?'#314d37':'#68735f',stroke:'#f3f4e8','stroke-width':4,'paint-order':'stroke'},group).textContent=name(i)
  })
  if(pending){
    const q=split(pending.path,.5)[2]
    element('circle',{cx:q[0],cy:q[1],r:7,fill:'#f6f6e8',stroke:colors[cursor%2],'stroke-width':2,'stroke-dasharray':'2 2'},art)
  }
  if(keyboardPoint)element('circle',{cx:keyboardPoint[0],cy:keyboardPoint[1],r:15,fill:'none',stroke:'#755329','stroke-width':2,'stroke-dasharray':'3 3'},art)
}
function render(){
  const s=state(),t=topology(s),player=cursor%2
  $('board-title').textContent=config.title
  $('mode-label').textContent=review()?'棋谱回放':config.type
  $('turn').dataset.player=t.canMove?player:1-player
  $('turn-title').textContent=review()?'第 '+cursor+' 手':t.canMove?inks[player]+'执笔':inks[1-player]+'获胜'
  $('turn-sub').textContent=review()?'共 '+(states.length-1)+' 手 · 可逐手浏览':t.canMove?'第 '+(cursor+1)+' 手  /  '+(player?'后手':'先手'):'双方已无合法连线'
  $('count-moves').textContent=cursor;$('count-lives').textContent=t.lives;$('count-faces').textContent=t.faces.length
  $('draw').setAttribute('aria-pressed',method==='draw');$('tap').setAttribute('aria-pressed',method==='tap')
  $('back').disabled=cursor<=0;$('next').disabled=cursor>=states.length-1;$('return').hidden=!review()
  const ol=$('moves');ol.replaceChildren()
  if(states.length===1){const empty=document.createElement('li');empty.className='empty';empty.textContent='尚未落笔';ol.append(empty)}
  latest().moves.forEach((m,i)=>{
    const li=document.createElement('li'),btn=document.createElement('button')
    if(i+1===cursor)btn.setAttribute('aria-current','step')
    btn.innerHTML='<span class="ordinal">'+String(i+1).padStart(2,'0')+'</span><i class="swatch '+(i%2?'red':'')+'"></i><span>'+name(m.from)+' '+(m.from===m.to?'⟲':'→')+' '+name(m.to)+'</span><span class="seed-note">种下 '+name(config.seeds.length+i)+'</span>'
    btn.addEventListener('click',()=>go(i+1));li.append(btn);ol.prepend(li)
  })
  drawBoard();status()
}
function go(i){if(i<0||i>=states.length)return;clearPen();cursor=i;render()}
function coords(event){
  const p=new DOMPoint(event.clientX,event.clientY).matrixTransform(svg.getScreenCTM().inverse())
  return [Math.max(0,Math.min(660,p.x)),Math.max(0,Math.min(350,p.y))]
}
function hit(p){
  const scale=svg.getScreenCTM().a,threshold=Math.max(13,Math.min(31,16/scale))
  let found=-1,best=threshold
  state().nodes.forEach((n,i)=>{const d=distance(n.p,p);if(d<best){found=i;best=d}})
  return found
}
function begin(i){
  if(i<0){tell('请先选一个有余枝的种点。','error');return false}
  if(state().nodes[i].degree===3){tell('这个点的三枝已经用完，请选择带外弧的种点。','error');return false}
  feedback=null;draft={from:i,path:[state().nodes[i].p]};status();return true
}
function finish(p){
  if(!draft)return
  const d=draft,to=hit(p);draft=null
  try{
    if(to<0)throw Error('收笔处没有种点，请在字母标记的点上松开。')
    const path=prepare(state(),d.from,to,[...d.path,state().nodes[to].p])
    pending={from:d.from,to,path};feedback=null
  }catch(e){feedback={text:e.message,kind:'error'}}
  drawBoard();status()
}
function commit(fraction){
  if(!pending)return
  try{
    const next=play(state(),{...pending,fraction})
    states.push(next);cursor++;clearPen();save();render()
  }catch(e){tell(e.message,'error')}
}
function pointAction(p){
  if(review()||!topology(state()).canMove)return
  if(pending){
    const n=nearest(pending.path,p)
    if(n.distance>Math.max(10,13/svg.getScreenCTM().a)){tell('请点在线上，或直接选择“种在中点”。','error');return}
    if(n.fraction<.001 || n.fraction>.999){tell('请将新点种在线的内部。','error');return}
    commit(n.fraction);return
  }
  const id=hit(p)
  if(!draft){begin(id);drawBoard();return}
  if(id>=0){finish(p);return}
  if(draft.path.length>=3000){tell('本笔太长，请收笔或重画。','error');return}
  draft.path.push(p);feedback=null;drawBoard();status()
}
svg.addEventListener('contextmenu',e=>e.preventDefault())
svg.addEventListener('pointerdown',e=>{
  if(!e.isPrimary||e.button!==0||review()||!topology(state()).canMove)return
  e.preventDefault();svg.focus({preventScroll:true});keyboardPoint=null
  const p=coords(e)
  if(pending||method==='tap'){pointAction(p);return}
  if(begin(hit(p))){capture=e.pointerId;svg.setPointerCapture(e.pointerId);drawBoard()}
})
svg.addEventListener('pointermove',e=>{
  if(capture!==e.pointerId||!draft)return
  const batch=e.getCoalescedEvents?.()||[]
  for(const point of batch.length?batch:[e]){
    const p=coords(point)
    if(draft.path.length<3200 && distance(draft.path.at(-1),p)>2)draft.path.push(p)
  }
  drawBoard()
})
svg.addEventListener('pointerup',e=>{
  if(capture!==e.pointerId)return
  capture=null
  const p=coords(e),id=hit(p)
  if(id>=0 && draft?.path.length>1){
    // Replace the final sampled pointer position with the exact node. Remove
    // samples within the small node disc to avoid folding a nearly snapped tip.
    while(draft.path.length>1&&distance(draft.path.at(-1),state().nodes[id].p)<5)draft.path.pop()
  }
  finish(p)
})
svg.addEventListener('pointercancel',e=>{if(capture===e.pointerId){clearPen();render();tell('笔画已中断，可以重新起笔。')}})
svg.addEventListener('keydown',e=>{
  if(e.key==='Escape'){clearPen();render();return}
  if(!['ArrowUp','ArrowDown','ArrowLeft','ArrowRight','Enter',' '].includes(e.key)||review()||!topology(state()).canMove)return
  e.preventDefault()
  if(!keyboardPoint)keyboardPoint=[...(state().nodes.find(n=>n.degree<3)||state().nodes[0]).p]
  if(e.key==='Enter'||e.key===' '){method='tap';pointAction(keyboardPoint);render();return}
  const step=e.shiftKey?2:12
  const dx=(e.key==='ArrowRight')-(e.key==='ArrowLeft'),dy=(e.key==='ArrowDown')-(e.key==='ArrowUp')
  keyboardPoint=[Math.min(660,Math.max(0,keyboardPoint[0]+dx*step)),Math.min(350,Math.max(0,keyboardPoint[1]+dy*step))]
  drawBoard()
})
for(const m of ['tap','draw'])$(m).onclick=()=>{if(method!==m){clearPen();method=m;render()}}
$('cancel').onclick=()=>{clearPen();render()}
$('midpoint').onclick=()=>commit(.5)
$('midpoint').addEventListener('pointerup',event=>{
  // Chromium can suppress the compatibility click immediately after a touch drag.
  if(event.pointerType==='touch' && event.isPrimary)commit(.5)
})
$('back').onclick=()=>go(cursor-1);$('next').onclick=()=>go(cursor+1);$('return').onclick=()=>go(states.length-1)
function show(title,en,html){
  $('dialog-title').textContent=title;$('dialog-en').textContent=en;$('dialog-body').innerHTML=html
  dialog.showModal()
}
$('close').onclick=()=>dialog.close()
dialog.addEventListener('click',e=>{if(e.target===dialog){const b=dialog.getBoundingClientRect();if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)dialog.close()}})
$('open-rules').onclick=()=>show('棋桌指南','RULE BOOK','<ol><li>每点最多三枝，点外的短弧显示还可使用几枝。两位玩家分别使用青墨和赤墨。</li><li>从一个种点起笔，在有余枝的种点收笔。连不同点各用一枝，自连用两枝。新线不能碰到其他种点，也不能与旧线或自身相碰、交叠。</li><li>点在新线的内部种下一点。这个点还有一枝，随后轮到对方。没有合法连线时，上一手获胜。</li></ol><p>触屏可用“点按”一步步放置折点。键盘聚焦棋面后，用方向键移动，Shift 微调，Enter 起笔、放置折点或收笔，Esc 撤回当前笔。</p>')
$('open-library').onclick=()=>{
  show('残局册','POSITION BOOK','<p>选择一页手绘棋谱，接手双方并推演至终局。</p>'+Object.entries(samples).map(([id,c])=>'<button class="choice" data-preset="'+id+'"><b>'+c.title+'</b><small>'+c.moves.length+' 手在册 · '+c.detail+'</small></button>').join(''))
  document.querySelectorAll('[data-preset]').forEach(btn=>btn.onclick=()=>openBoard(btn.dataset.preset))
}
$('new-board').onclick=()=>{
  show('新棋局','LOCAL MATCH','<p>选择初始种点数。青墨先手，两人共用这张棋桌。</p><div class="sizes">'+[1,2,3,4].map(n=>'<button data-size="'+n+'" aria-pressed="'+(n===3)+'">'+n+' 籽</button>').join('')+'</div><button id="start" class="dialog-primary">开始对弈 →</button>')
  let size=3
  document.querySelectorAll('[data-size]').forEach(btn=>btn.onclick=()=>{size=+btn.dataset.size;document.querySelectorAll('[data-size]').forEach(b=>b.setAttribute('aria-pressed',b===btn))})
  $('start').onclick=()=>openBoard('free'+size)
}
$('restart').onclick=()=>{
  show('重新落笔','RESTART','<p>将“'+config.title+'”恢复到开局位置。此后新增的笔画将从这份棋谱移除。</p><button class="dialog-primary" id="reset-ok">重试本局</button>')
  $('reset-ok').onclick=()=>openBoard(key)
}
load();render()

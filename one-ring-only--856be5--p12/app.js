'use strict'
const $ = id => document.getElementById(id)
const E = window.Echo
const tracks = ['木廊','铜廊']
const storageKey = 'echo-theatre-v1'
let archive = {}
try { archive = JSON.parse(localStorage.getItem(storageKey)) || {} } catch {}
if (!archive || typeof archive !== 'object' || Array.isArray(archive)) archive = {}
for (const key of ['drafts','wins']) if (!archive[key] || typeof archive[key] !== 'object' || Array.isArray(archive[key])) archive[key] = {}
let custom
try { if (archive.custom) custom = E.validate(archive.custom) } catch {}
let index = Number.isInteger(archive.index) && archive.index >= 0 && archive.index < EchoLevels.length ? archive.index : (custom && archive.index === 6 ? 6 : 0)
let level, score, result, selected = 0, playing = false, timer = 0, playingScore = null, audio
let muted = archive.muted === true
let bpm = [60,90,120,150].includes(archive.bpm) ? archive.bpm : 90
let unsaved = false
function persist() {
  Object.assign(archive,{index, custom, muted, bpm})
  try {localStorage.setItem(storageKey, JSON.stringify(archive))} catch {unsaved = true}
}
const definition = l => JSON.stringify([l.slots,l.kernels,l.stock,l.target])
const archiveKey = (i,l) => i === 6 ? 'custom:'+definition(l) : 'chapter:'+i
const keyOf = () => archiveKey(index,level)
// V1 stored by content only. If the old archive explicitly held an identical
// custom level, both possible owners inherit a snapshot, then diverge.
if (!archive.separateDrafts) {
  const known = [...EchoLevels,...(custom?[custom]:[])]
  for (const values of [archive.drafts,archive.wins]) {
    known.forEach((l,i)=>{
      const legacy = values[definition(l)], key = archiveKey(i,l)
      if (!Object.hasOwn(values,key) && E.isScore(l,legacy)) values[key]=legacy.slice()
    })
    for (const key of Object.keys(values)) {
      if (key.startsWith('[')) {
        if (!Object.hasOwn(values,'custom:'+key) && !EchoLevels.some(l=>definition(l)===key)) values['custom:'+key]=values[key]
        delete values[key]
      }
    }
  }
  archive.separateDrafts=true
}
const empty = () => Array(level.slots).fill(0)
const pad = n => String(n).padStart(2,'0')
const viewScore = () => playingScore || score
function say(message = '') { $('message').textContent = message + (unsaved ? ' 当前浏览器无法保存；可导出挑战码。' : '') }
function loadLevel(i, supplied = null) {
  stop()
  index = i
  level = index === 6 ? custom : EchoLevels[index]
  result = E.solve(level)
  const draft = archive.drafts[keyOf()]
  score = supplied || (E.isScore(level,draft) ? draft.slice() : empty())
  selected = 0
  $('chapter-label').textContent = i === 6 ? 'CUSTOM SCORE · 自编暗号' : 'REHEARSAL ' + pad(i+1) + ' / 06'
  $('chapter-name').textContent = level.name || '自编暗号'
  $('chapter-note').textContent = level.note || '在两轨的库存内排谱，让全部目标与尾音都吻合。'
  const options = [...EchoLevels,...(custom?[custom]:[])]
  $('level').replaceChildren(...options.map((item,j) => new Option(j === 6 ? '自编暗号' : pad(j+1)+' · '+item.name,j)))
  $('level').value = String(i)
  $('routes').className = 'routes'
  $('routes').replaceChildren(...level.kernels.map((kernel,k) => {
    const route = document.createElement('div'); route.className='route'
    const title = document.createElement('b');title.textContent=(k?'B':'A')+' · '+tracks[k]
    const value = document.createElement('span');value.textContent=kernel.map(n=>'+'+n).join(' / ')+' 拍'
    route.append(title,value);return route
  }))
  say(result ? '' : '这段暗号在给定库存下无解。可以试听自己的谱，或修改挑战码。')
  update(true)
}
function savedWin() {
  const w = archive.wins[keyOf()]
  return E.isScore(level,w) && E.render(level,w) === level.target ? w : null
}
function update(save = false) {
  if (save) {
    archive.drafts[keyOf()] = score.slice()
    if (E.render(level,score) === level.target) {
      const old = savedWin(), cost = E.usage(score).reduce((a,b)=>a+b,0)
      if (!old || cost < E.usage(old).reduce((a,b)=>a+b,0)) archive.wins[keyOf()] = score.slice()
      say('暗号吻合！用了 '+cost+' 击，最省 '+result.cost+' 击。点拍号复盘，或回放通关谱。')
    }
    persist()
  }
  const visible = viewScore(), hits = E.arrivals(level,visible)
  const matches = hits.filter((a,t)=>a.length%2===Number(level.target[t])).length
  $('matches').textContent = matches + ' / ' + level.target.length + ' 拍吻合'
  $('next').hidden = index >= 5 || !savedWin()
  $('replay').disabled = !savedWin() || playing
  $('hint').disabled = !result || playing
  $('reset').disabled = score.every(n=>!n) || playing
  $('compare').disabled = $('answer').disabled = !result || playing
  $('play').textContent = playing ? '■ 停止' : '▶ 试听'
  $('mute').textContent = muted ? '已静音' : '声音开'
  $('mute').setAttribute('aria-pressed',String(muted))
  $('speed').value=String(bpm)
  clearTrace()
  draw(visible,hits)
  beatInfo(hits)
}
function element(tag, cls, label) {
  const el = document.createElement(tag); el.className = cls; el.textContent = label; return el
}
function button(cls,text,aria,data) {
  const b=element('button',cls,text);b.setAttribute('aria-label',aria);Object.assign(b.dataset,data);return b
}
function groupSize() {return innerWidth <= 650 ? 4 : innerWidth < 900 ? 8 : 12}
function draw(visible,hits) {
  const zone=$('score'), used=E.usage(visible), fragment=document.createDocumentFragment()
  const size = groupSize()
  const focused=zone.contains(document.activeElement) ? {...document.activeElement.dataset} : null
  for (let start=0; start<hits.length; start+=size) {
    const until=Math.min(start+size,hits.length), g=element('div','group','')
    g.style.setProperty('--cols',String(until-start))
    for (let row=0; row<5; row++) {
      const labels=['拍位','A 木廊','B 铜廊','目标','实响']
      const label=element('span','row-label '+(row===1?'wood':row===2?'brass':''),labels[row])
      if (row===1||row===2) label.append(element('small','',String(level.stock[row-1]-used[row-1])+'/'+level.stock[row-1]))
      g.append(label)
      for (let t=start;t<until;t++) {
        let cell
        const tail=t>=level.slots, beat='第'+(t+1)+'拍', now=selected===t
        if(row===0) cell=button('number'+(tail?' tail-number':'')+(now?' selected':''),(tail?'尾 ':'')+pad(t+1),'查看'+beat+'来源',{beat:t,row})
        else if(row<=2){
          const k=row-1, present=!!(visible[t] & (1<<k))
          if(tail) cell=element('span','tail','—')
          else {
            cell=button('track '+(k?'b':'a')+(present?' on':''),present?(k?'◆':'●'):'＋',tracks[k]+beat+(present?'已敲':'空格'),{beat:t,row,track:k})
            cell.setAttribute('aria-pressed',String(present))
            cell.disabled=playing
          }
        }else{
          const on= row===3 ? level.target[t]==='1' : hits[t].length%2===1
          const mismatch=row===4 && on!==(level.target[t]==='1')
          cell=button((row===3?'target':'actual')+(mismatch?' mismatch':''),'',beat+labels[row]+(on?'亮':'灭'),{beat:t,row})
          cell.append(element('span','lamp'+(on?' lit':''),''),element('span','tiny',on?'亮':'灭'))
        }
        g.append(cell)
      }
    }
    fragment.append(g)
  }
  zone.replaceChildren(fragment)
  if (focused) zone.querySelector('[data-beat="'+focused.beat+'"][data-row="'+focused.row+'"]')?.focus({preventScroll:true})
}
function clearTrace() {
  $('score').querySelector('.traced')?.classList.remove('traced')
  $('return-beat').hidden=true
}
function originLabel(a) {
  return tracks[a.track]+' '+pad(a.origin+1)+(a.delay?' 回声 +'+a.delay:' 即时')
}
function beatInfo(hits) {
  const arrivals=hits[selected]
  $('beat-num').textContent=pad(selected+1)
  $('beat-summary').textContent=arrivals.length+' 次到达 · '+(arrivals.length%2?'亮灯':'熄灯')+'　/　目标'+(level.target[selected]==='1'?'亮':'灭')
  const origins=$('origins')
  origins.replaceChildren()
  if (!arrivals.length) origins.textContent='两座声廊在此拍都没有到达。'
  for (const a of arrivals) {
    const link=button('source',originLabel(a),'定位原敲击：'+originLabel(a),{})
    link.disabled=playing
    link.onclick=()=>{
      clearTrace()
      const cell=$('score').querySelector('[data-track="'+a.track+'"][data-beat="'+a.origin+'"]')
      cell.classList.add('traced')
      cell.focus({preventScroll:true})
      cell.scrollIntoView({block:'center',inline:'nearest'})
      $('return-beat').textContent='返回'+(selected>=level.slots?'尾拍 ':'第 ')+pad(selected+1)+(selected>=level.slots?'':' 拍')+' ↑'
      $('return-beat').hidden=false
    }
    origins.append(link)
  }
}
$('return-beat').onclick=()=>{
  clearTrace()
  const beat=$('score').querySelector('.number.selected')
  beat.focus({preventScroll:true})
  beat.scrollIntoView({block:'center',inline:'nearest'})
}
function selectBeat(t) {
  if(t<0||t>=level.target.length) return
  clearTrace()
  const prior=$('score').querySelector('.selected'); if(prior) prior.classList.remove('selected')
  selected=t
  const selectedButton=$('score').querySelector('[data-row="0"][data-beat="'+t+'"]')
  if (selectedButton) selectedButton.classList.add('selected')
  beatInfo(E.arrivals(level,viewScore()))
}
$('score').addEventListener('click',e=>{
  const b=e.target.closest('button');if(!b)return
  const t=Number(b.dataset.beat)
  if(playing && b.dataset.track===undefined) stop()
  selectBeat(t)
  if(b.dataset.track===undefined) return
  const k=Number(b.dataset.track), mask=1<<k
  if(!(score[t]&mask) && E.usage(score)[k]>=level.stock[k]){say(tracks[k]+'库存已用完。先撤回同轨的一击。');return}
  score[t]^=mask
  say('')
  update(true)
})
$('score').addEventListener('keydown',e=>{
  const b=e.target.closest('button');if(!b||!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key))return
  const t=Number(b.dataset.beat),r=Number(b.dataset.row)
  const dt=e.key==='ArrowLeft'?-1:e.key==='ArrowRight'?1:0, dr=e.key==='ArrowUp'?-1:e.key==='ArrowDown'?1:0
  const dest=$('score').querySelector('[data-beat="'+(t+dt)+'"][data-row="'+(r+dr)+'"]')
  if(dest){e.preventDefault();dest.focus()}
})
let soundNotice = ''
async function activateSound() {
  if(muted) return
  try{
    const C=window.AudioContext || window.webkitAudioContext
    if(!audio) audio=new C()
    if(audio.state!=='running') await audio.resume()
    soundNotice=''
  }catch{soundNotice='音频设备不可用，仍可跟随拍号和来源查看。';say(soundNotice)}
}
function tone(hz,type,duration,offset,volume){
  if(!audio||audio.state!=='running'||muted) return
  const when=audio.currentTime+offset, osc=audio.createOscillator(), gain=audio.createGain()
  osc.type=type;osc.frequency.setValueAtTime(hz,when)
  gain.gain.setValueAtTime(0.0001,when);gain.gain.exponentialRampToValueAtTime(volume,when+.009);gain.gain.exponentialRampToValueAtTime(.0001,when+duration)
  osc.connect(gain);gain.connect(audio.destination);osc.start(when);osc.stop(when+duration+.01)
  osc.onended=()=>{osc.disconnect();gain.disconnect()}
}
function soundBeat(events) {
  const mode=$('mix').value
  if(mode==='lamp'){if(events.length%2)tone(660,'sine',.19,0,.15);return}
  const sources=events.filter(a=>mode==='both'||(mode==='A'?a.track===0:a.track===1))
  sources.forEach((a,i)=>tone(a.track?392:174.6,a.track?'triangle':'sine',a.delay?.085:.14,i*.032,a.delay?.08:.15))
}
let playToken=0
function stop(){
  playToken++
  clearTimeout(timer);const was=playing;playing=false;playingScore=null
  if(was && level)update()
}
async function startPlayback(sequence) {
  stop()
  const token=++playToken
  playing=true;playingScore=sequence.slice();selected=0;update()
  await activateSound()
  if(token!==playToken)return
  const events=E.arrivals(level,sequence)
  let t=0
  function tick(){
    if(!playing || token!==playToken)return
    if(t>=events.length){stop();say('回放结束，共 '+events.length+' 拍，已包含尾音。'+soundNotice);return}
    selectBeat(t);soundBeat(events[t]);t++;timer=setTimeout(tick,60000/bpm)
  }
  tick()
}
$('play').onclick=()=>playing?stop():startPlayback(score)
$('replay').onclick=()=>{const w=savedWin();if(w){say('正在回放已保存的通关谱。');startPlayback(w)}}
$('mute').onclick=async()=>{muted=!muted;persist();update();if(!muted&&playing)await activateSound()}
$('speed').onchange=()=>{bpm=Number($('speed').value);persist()}
$('level').onchange=()=>loadLevel(Number($('level').value))
$('next').onclick=()=>{if(index<5)loadLevel(index+1)}
$('reset').onclick=()=>{score=empty();selected=0;say('已清空当前谱。');update(true)}
$('hint').onclick=()=>{
  const best=E.solve(level,score);if(!best)return
  let t=score.findIndex((n,i)=>n!==best.score[i])
  if(t<0){say('当前谱已是最省解，共 '+best.cost+' 击。');return}
  const k=(score[t]^best.score[t])&1?0:1, remove=!!(score[t]&(1<<k))
  selectBeat(t)
  const hint='最省谱的第一处分歧在第 '+(t+1)+' 拍。'+(remove?'撤回':'补上')+tracks[k]+'的一击。'
  const blocked=!remove && E.usage(score)[k]>=level.stock[k]
  const free=blocked?score.findIndex((mask,i)=>(mask&(1<<k))&&!(best.score[i]&(1<<k))):-1
  say(hint+(free>=0?' 先撤回第 '+(free+1)+' 拍的同轨敲击以腾出库存。':''))
}
$('help').open=false
$('how').onclick=()=>$('help').showModal()
$('close-help').onclick=()=>$('help').close()
$('export').onclick=()=>{
  const {name,slots,kernels,stock,target}=level
  $('code').value=JSON.stringify({name:name||'自编暗号',slots,kernels,stock,target,score},null,1)
  $('io-status').textContent='挑战码已生成，可复制分享。'
}
$('import').onclick=()=>{
  try{
    const data=JSON.parse($('code').value)
    E.validate(data)
    if(data.score!==undefined&&!E.isScore(data,data.score))throw Error('score 长度、轨值或用量超出限制。')
    custom={name:typeof data.name==='string'?data.name.slice(0,40):'自编暗号',slots:data.slots,kernels:data.kernels,stock:data.stock,target:data.target}
    loadLevel(6,data.score?.slice()||null)
    $('io-status').textContent=result?'已载入自编暗号。':'暗号已载入，当前库存下无解。'
  }catch(e){$('io-status').textContent='载入失败：'+e.message}
}
$('answer').onclick=()=>{
  const best=E.solve(level,score);if(!best)return
  $('io-status').textContent='最省 '+best.cost+' 击。从第 1 拍起依次为 '+best.score.map(x=>['空','木','铜','木铜'][x]).join('、')+'。'
}
const strikeNames=['空','木','铜','木铜']
function scoreCard(title,sequence) {
  const card=element('section','solution','')
  const first=E.firstStrike(sequence)
  const start=first.beat<0?'全谱静默':'首击 · 第 '+pad(first.beat+1)+' 拍'+strikeNames[first.action]
  card.append(element('h3','',title),element('strong','',start))
  const strikes=sequence.flatMap((x,i)=>x?[pad(i+1)+' '+strikeNames[x]]:[])
  card.append(element('p','scoreline',strikes.join('　') || '零击'))
  return card
}
$('compare').onclick=()=>{
  const f=E.optimalFamily(level,score)
  if (!f) return
  $('family-count').textContent='最省 '+f.cost+' 击，共 '+f.count+' 份最省谱。'+(f.cost?'有 '+f.firstCount+' 种首击。':'全程无需敲击。')
  const scores=[f.primary,...(f.alternate?[f.alternate]:[])]
  $('solutions').replaceChildren(...scores.map((s,i)=>scoreCard(i?'备选谱':'贴近草稿的谱',s)))
  const sources=scores.map(s=>E.arrivals(level,s))
  const beats=[...level.target].map((_,i)=>i).filter(t=>!f.alternate || JSON.stringify(sources[0][t])!==JSON.stringify(sources[1][t]))
  const select=$('difference')
  select.replaceChildren(...beats.map(t=>new Option((t>=level.slots?'尾 ':'第 ')+pad(t+1)+' 拍',String(t))))
  $('difference-label').textContent=f.alternate?'比较来源不同的拍位':'查看每一拍的来源'
  function explain(){
    const t=Number(select.value), lit=level.target[t]==='1'?'亮':'灭'
    $('explain').replaceChildren(...sources.map((events,i)=>{
      const row=element('div','explain-row','')
      row.append(element('strong','',i?'备选谱':'贴近谱'),element('span','',events[t].length+' 次到达 → '+lit),
        element('small','',events[t].map(originLabel).join('、') || '两轨在这一拍都没有声音到达。'))
      return row
    }))
  }
  select.onchange=explain
  explain()
  $('analysis').showModal()
}
$('close-analysis').onclick=()=>$('analysis').close()
let lastGroup=groupSize()
window.addEventListener('resize',()=>{const now=groupSize();if(now!==lastGroup){lastGroup=now;update()}})
loadLevel(index)

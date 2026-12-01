import {CAP,CROPS,FINAL_RESERVE,NAMES,RATIONS,TARGET,WEATHERS,climate,harvestFor,validPicks,outlookFor,settle,sow,start,sum} from './engine.mjs'
import {drawLandscape} from './landscape.mjs'
import {recover,initialDraft} from './recovery.mjs'
const $=id=>document.getElementById(id)
const KEY='loam-lottery/v1'
let game=start(27),moves=[],draft=['rye','millet','bean'],shipment=0,pinned=null
const notice=msg=>{$('notice').textContent=msg}
function defaultDraft(){return initialDraft(game.stock)}
function suggested(){return Math.max(0,game.stock-(game.season===5?FINAL_RESERVE:9))}
try{
  const saved=JSON.parse(localStorage.getItem(KEY))
  if(saved){
    const restored=recover(saved)
    game=restored.game; moves=restored.moves; draft=restored.draft; shipment=restored.shipment
    pinned=!restored.warning&&game.phase==='plant'&&validPicks(saved.pinned)?saved.pinned:null
    if(restored.warning){save();notice(restored.warning)}

  }
}catch{game=start(27);moves=[];draft=defaultDraft();pinned=null;shipment=0;save();notice('Saved game unavailable. A new valley has been opened.')}
function save(){
  try{localStorage.setItem(KEY,JSON.stringify({seed:game.seed,moves,draft,shipment,pinned}))}
  catch{notice('Browser storage unavailable. This game can still be played in this tab.')}
}
function dialog(html){$('dialogBody').innerHTML=html;$('dialog').showModal()}
$('guide').onclick=()=>dialog(`<p class="eyebrow">FIELD GUIDE</p><h2>The six-season charter</h2><p>Each season, choose one crop per field. Seed comes from your store. Weather is drawn once for the entire valley from the displayed odds.</p><p>After the harvest, the valley takes its ration. A shortfall ends play. Divide the rest between the co-op and your store. Only 16 sacks fit. Deliver at least 49 overall and keep at least 5 at the final close.</p><table><caption>Base sacks per field</caption><thead><tr><th>Crop</th><th>Dry</th><th>Mild</th><th>Wet</th><th>Seed</th><th>Soil</th></tr></thead><tbody>${Object.values(CROPS).map(c=>`<tr><th>${c.name}</th>${[...c.base,c.cost,c.soil].map(v=>`<td>${v}</td>`).join('')}</tr>`).join('')}</tbody></table><p>Soil adds floor((soil − 3) / 2) sacks. A cereal planted after beans gains 2. Repeating a crop costs 3 sacks and an extra soil point. Soil stays between 0 and 8. Fallow always yields zero.</p><p>Fields share the weather, so planting three wet-weather crops puts the whole harvest at risk.</p>`)
function newDialog(){
  dialog(`<p class="eyebrow">NEW CHARTER</p><h2>Choose a valley</h2><p>Starting a charter replaces this browser’s current game. Use the same seed to replay its weather.</p><form id="newform"><label>Weather seed <input type="number" step="1" min="0" max="4294967295" required id="newseed" value="${game.seed}"></label><button type="button" id="random">Random seed</button> <button class="primary" type="submit">Start charter</button></form>`)
  $('random').onclick=()=>{$('newseed').value=crypto.getRandomValues(new Uint32Array(1))[0]}
  $('newform').onsubmit=e=>{e.preventDefault();game=start($('newseed').valueAsNumber);pinned=null;moves=[];shipment=0;draft=defaultDraft();$('dialog').close();notice('');save();render();window.scrollTo(0,0)}
}
$('restart').onclick=newDialog
function weatherPanel(season,report,scenarios,cost){
  const {odds}=climate(game.seed,season)
  const savedPlan=pinned&&scenarios?outlookFor(game,pinned):null
  function compare(weather) {
    if(!savedPlan)return ''
    const delta=scenarios[weather].balance-savedPlan[weather].balance
    return `<td class="delta">${delta>0?'+':''}${delta}</td>`
  }
  const rows=scenarios?WEATHERS.map((name,i)=>`<tr><th scope="row">${name}</th><td>${odds[i]}%</td><td>${scenarios[i].balance}</td>${compare(i)}</tr>`).join(''):''
  const plan=scenarios?`<table class="outlooks"><caption>Grain after seed &amp; village rations</caption><thead><tr><th>Weather</th><th>Chance</th><th>Sacks</th>${pinned?'<th>Change</th>':''}</tr></thead><tbody>${rows}</tbody></table><div class="pin-actions"><button id="pin" ${cost>game.stock?'disabled':''}>${pinned?'Replace pin':'Pin plan to compare'}</button>${pinned?'<button id="unpin">Clear pin</button>':''}</div>${pinned?`<p class="pin-note">Compared with ${pinned.map(id=>CROPS[id].name).join(' / ')}</p>`:''}`:''
  const best=WEATHERS.filter((_,i)=>odds[i]===Math.max(...odds))
  const title=report?WEATHERS[report.weather]+' harvest':best.length>1?'Mixed outlook':best[0]+' outlook'
  return `<section class="panel weather"><div class="stage"><div class="caps">SEASON ${String(season+1).padStart(2,'0')} / 06</div><div class="seasons" aria-hidden="true">${Array.from({length:6},(_,i)=>`<i class="${i<=season?'on':''}"></i>`).join('')}</div></div><h2>${title}</h2>${scenarios?plan:`<div class="caps">ISSUED FORECAST</div><div class="probs">${WEATHERS.map((w,i)=>`<div class="prob"><b>${w}</b><span class="track"><i style="width:${odds[i]}%"></i></span><span>${odds[i]}%</span></div>`).join('')}</div>`}</section>`
}
function line(key,value){return `<div class="ruleline"><span>${key}</span><b>${value}</b></div>`}
function drawLedger(){
  $('ledgerCount').textContent=`${game.history.length} CLOSED`
  const entries=game.history.slice().reverse().map(r=>`<article class="entry"><strong>Season ${r.season} · ${WEATHERS[r.weather]} harvest</strong><p>${r.picks.map((p,i)=>`${NAMES[i]} · ${CROPS[p].name} +${r.harvest[i]}`).join(' / ')}</p><p>Opened ${r.opening} − seed ${r.cost} + harvest ${sum(r.harvest)} − rations ${r.rations} = ${r.balance}. Shipped ${r.shipped} · Kept ${r.kept} · Spoiled ${r.spoiled}.</p></article>`).join('')||'<p>Your first closed harvest will appear here.</p>'
  $('entries').innerHTML=entries+(moves.length?'<button id="export" class="export">Download replay (.json)</button>':'')
  if(moves.length)$('export').onclick=()=>{
    const file=new Blob([JSON.stringify({seed:game.seed,moves},null,2)+'\n'],{type:'application/json'})
    const url=URL.createObjectURL(file),link=document.createElement('a')
    link.href=url;link.download='loam-'+game.seed+'-replay.json';link.click()
    setTimeout(()=>URL.revokeObjectURL(url),1000)
  }
}
function render(){
  const planting=game.phase==='plant', storing=game.phase==='store'
  const report=planting?null:game.pending||game.history.at(-1)
  const season=report?report.season-1:game.season
  const fields=planting?game.fields:report.before
  const picks=planting?draft:report.picks
  const cost=sum(picks.map(p=>CROPS[p].cost))
  const scenarios=planting?outlookFor(game,picks):null
  const results=scenarios?.map(s=>s.harvest)
  const rows=fields.map((f,i)=>{
    const yields=[0,1,2].map(w=>harvestFor(f,picks[i],w))
    const selector=planting?`<select id="plot${i}" aria-label="${NAMES[i]} crop">${Object.entries(CROPS).map(([id,c])=>`<option value="${id}" ${picks[i]===id?'selected':''}>${c.name}</option>`).join('')}</select>`:`<strong>${CROPS[picks[i]].name}</strong>`
    return `<div class="row"><span class="plotid">${'ABC'[i]}</span><div class="field"><span class="fieldname">${NAMES[i]}</span><small>${CROPS[f.last].name} prior · Soil ${f.soil}${planting?'':' → '+report.fields[i].soil}</small></div>${selector}<span class="yield">${planting?Math.min(...yields)+'–'+Math.max(...yields):'+'+report.harvest[i]} sacks</span></div>`
  }).join('')
  let actions
  if(planting){
    actions=line('Seed bill',cost+' sacks')+line('Harvest range',Math.min(...results)+'–'+Math.max(...results))+line('Village ration',RATIONS[season]+' sacks')+
      `<button class="action primary" id="sow" ${cost>game.stock?'disabled':''}>${cost>game.stock?'More seed than stock':'Sow & reveal weather →'}</button>`
  }else if(storing){
    actions=line('Harvest',sum(report.harvest)+' sacks')+line('Village ration paid',report.rations+' sacks')+
      `<div class="allocation"><label for="ship"><b>Ship to co-op</b> <output id="shipval"></output> sacks</label><input type="range" id="ship" min="0" max="${game.stock}" value="${shipment}"><div id="kept" class="sub"></div></div><button class="action primary" id="closeSeason">Close season →</button>`
  }else{
    const title={won:'Charter fulfilled',missed:'Charter missed',shortage:'Ration shortfall'}[game.phase]
    const reason=game.phase==='shortage'?`The valley fell ${-report.balance} sacks short of its ration in season ${season+1}.`:game.phase==='won'?'All six rations met. The co-op accepts your charter.':`The charter required ${TARGET} delivered and ${FINAL_RESERVE} kept at the final close.`
    actions=`<h3 class="ending">${title}</h3><p class="outcome">${reason}</p><button class="action primary" id="again">Replay or change seed →</button>`
  }
  const stock=storing?'After rations':game.phase==='shortage'?'Remaining':'In store'
  $('board').innerHTML=`<div class="layout"><div><div class="map"><canvas id="farm" width="800" height="310" role="img" aria-label="Illustrated map of the three crop fields, A to C, along Greenbank creek."></canvas><span class="maptag tag">GREENBANK VALLEY / FIELD MAP</span></div><div class="panel plotbox"><div class="panelhead"><h2>${planting?'Planting plan':'Harvest record'}</h2><span class="tag">${planting?'ESTIMATED YIELD':'RECORDED YIELD'}</span></div><div class="plotrows">${rows}</div></div></div><div class="sidebar">${weatherPanel(season,report,scenarios,cost)}<section class="panel accounts"><p class="caps">GRAIN ACCOUNTS</p><div class="split"><div class="stat"><strong>${game.stock}</strong> <em>sacks</em><small>${stock.toUpperCase()}</small></div><div class="stat"><strong>${game.pledge}</strong> <em>/ ${TARGET}</em><small>DELIVERED</small></div></div>${actions}</section></div></div>`
  drawLandscape($('farm'),picks)
  if(planting){
    $('pin').onclick=()=>{pinned=[...draft];save();render();$('pin').focus()}
    if(pinned)$('unpin').onclick=()=>{pinned=null;save();render();$('pin').focus()}
    fields.forEach((_,i)=>{$('plot'+i).onchange=e=>{draft[i]=e.target.value;save();render();$('plot'+i).focus()}})
    $('sow').onclick=()=>{game=sow(game,draft);pinned=null;moves.push({picks:[...draft],shipped:null});shipment=suggested();save();render();if($('ship'))$('ship').focus();else $('again').focus()}
  }else if(storing){
    const update=()=>{shipment=$('ship').valueAsNumber;$('shipval').textContent=shipment;$('kept').textContent=`Keep ${Math.min(CAP,game.stock-shipment)} of ${CAP} capacity · Spoil ${Math.max(0,game.stock-shipment-CAP)}`}
    $('ship').oninput=()=>{update();save()};update()
    $('closeSeason').onclick=()=>{moves.at(-1).shipped=shipment;game=settle(game,shipment);draft=defaultDraft();save();render();($('plot0')||$('again')).focus()}
  }else $('again').onclick=newDialog
  $('seed').textContent='WEATHER SEED · '+game.seed
  drawLedger()
}
render()

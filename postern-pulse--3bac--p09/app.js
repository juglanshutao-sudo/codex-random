(() => {
  const {routes,replay,won,lanes,advance}=Postern;
  const $=id=>document.getElementById(id), pad=n=>String(n).padStart(2,'0');
  const key='postern-pulse-campaign-1';
  const empty=()=>({route:0,tapes:routes.map(()=>[]),best:routes.map(()=>null)});
  let campaign=empty(), storageNote='';
  try{
    const raw=localStorage.getItem(key);
    if(raw){const value=JSON.parse(raw);
      if(!routes[value.route]||!Number.isInteger(value.route)||!Array.isArray(value.tapes)||!Array.isArray(value.best))throw Error();
      for(const [i,r] of routes.entries()){
        replay(r,value.tapes[i]);
        if(value.best[i]!==null && !won(r,replay(r,value.best[i]).at(-1)))throw Error();
      }
      campaign=value;
    }
  }catch{storageNote='Stored play was unavailable. A fresh desk is open.'}
  let states=[],lane,gate=0,review=null,forecast=false;
  const route=()=>routes[campaign.route], tape=()=>campaign.tapes[campaign.route], live=()=>states.at(-1);
  const current=()=>review===null?live():states[review], action=()=>({lane,gate});
  function save(){try{localStorage.setItem(key,JSON.stringify(campaign));}catch{storageNote='Browser storage is unavailable. Play continues in this tab.'}}
  function rebuild(){states=replay(route(),tape());}
  function enter(i){campaign.route=i;review=null;forecast=false;rebuild();lane=live().used>=route().stock?-1:route().launch[0];gate=0;save();render();}
  const settings=(type,vals,labels,selected,disabled)=>vals.map((v,i)=>`<button id="${type}-${v}" data-type="${type}" data-val="${v}" aria-label="${type==='lane'?(v===-1?'Hold dispatch':'Dispatch lane '+lanes[v]):['Lift relay','Straight relay','Drop relay'][i]}" aria-pressed="${v===selected}" ${disabled(v)?'disabled':''}>${labels[i]}</button>`).join('');
  const direction=g=>g===0?'straight':g<0?'lift':'drop';
  function summary(e){
    if(e.kind==='cell'||e.kind==='edge'){
      const x=Math.floor(e.x);
      const at=e.kind==='edge'?`${lanes[Math.floor(e.y)]}${x+1}–${lanes[Math.ceil(e.y)]}${x+2}`:`${lanes[e.y]}${x+1}`;
      return `${e.kind==='cell'?'Cell':'Edge'} intercept at ${at}`;
    }
    if(e.kind==='return')return `Return escaped via ${lanes[e.y]}`;
    return e.kind==='delivered'?`On time at ${lanes[e.y]} (+3¢)`:`Outside collection window at ${lanes[e.y]}`;
  }
  const shortAction=a=>(a.lane===-1?'Held dispatch':'Sent '+lanes[a.lane])+', relay '+direction(a.gate);
  function render(animate=false){
    const active=document.activeElement?.id;
    const r=route(), s=current(), done=s.tick===r.pulses, viewing=review!==null;
    if(!viewing&&s.used>=r.stock)lane=-1;
    const frozen=viewing||done;
    $('contract').textContent=`ROUTE ${pad(campaign.route+1)} / 03  ·  ${r.place.toUpperCase()}`;
    $('title').textContent=r.name;
    $('tagline').textContent=`Deliver two letters on time. Intercept ${r.need===1?'one return':'two returns'}.`;
    $('postage').innerHTML=DeskArt.stamp(campaign.route);
    $('counter').textContent=`${viewing?'REPLAY':'PULSE'}  ${pad(s.tick)} / ${pad(r.pulses)}`;
    const departureTick=s.tick+1, arrivalTick=departureTick+5;
    const collection=r.windows[arrivalTick], inbound=r.incoming[departureTick];
    const brief=done?'All pulses recorded.':[
      collection===undefined?'No collection for this departure':`Departure can reach ${lanes[collection]} at ${pad(arrivalTick)}`,
      inbound===undefined?'No return entering':`Return entering ${lanes[inbound]}`
    ].join(' · ');
    $('brief').innerHTML=`<b>${done?'DESK CLOSED':'PULSE '+pad(departureTick)}</b> ${brief}`;
    const visualAction=viewing?(tape()[review]||{lane:-1,gate:0}):action();
    $('map').innerHTML=DeskArt.floor(r,s,visualAction,animate,forecast&&!frozen);
    $('launch').innerHTML=settings('lane',[0,1,2,-1],['A','B','C','Hold'],visualAction.lane,v=>frozen||(v!==-1&&(!r.launch.includes(v)||s.used===r.stock)));
    $('gate').innerHTML=settings('gate',[-1,0,1],['↗','→','↘'],visualAction.gate,()=>frozen);
    $('step').textContent=viewing?'Return to desk':done?(won(r,s)?(campaign.route===2?'Open route atlas':'Next route →'):'Retry route'):'Advance pulse →';
    $('docno').textContent=`FORM PP–${pad(campaign.route+1)}`;
    $('metrics').innerHTML=`<div class="stats"><span><b>${r.stock-s.used}</b> stock</span><span><b>${s.caught}/${r.need}</b> intercepted</span></div>`;
    $('windows').innerHTML=Object.entries(r.windows).map(([t,y])=>{
      const marked=Number(t)<=s.tick, hit=marked&&states[t].events.some(e=>e.kind==='delivered');
      return `<div class="ticket"><span>Lane <b>${lanes[y]}</b></span><span>${marked?`<em>${hit?'✓ Delivered':'× Missed'}</em> · `:''}Pulse ${pad(t)}</span></div>`;
    }).join('');
    $('incoming').innerHTML=Object.entries(r.incoming).map(([t,y])=>`<div class="ticket"><span>Lane <b>${lanes[y]}</b></span><span>${Number(t)===s.tick+1?'Due now · ':''}Pulse ${pad(t)}</span></div>`).join('');
    const msg=s.events.map(summary).join(' · ');
    if(viewing){
      $('notice').innerHTML=`<div class="replaybar"><button id="prev" ${review===0?'disabled':''}>← Previous</button><strong>Pulse ${pad(review)}</strong><button id="next" ${review===tape().length?'disabled':''}>Next →</button><button id="branch" ${review===tape().length?'disabled':''}>Play from here</button></div>`;
    }else if(done){$('notice').innerHTML=`<strong class="result">${won(r,s)?'Contract fulfilled.':'Contract incomplete.'}</strong> ${s.delivered}/2 on time · ${s.caught}/${r.need} intercepted · ${3*s.delivered+s.caught}¢ earned.`;}
    else if(forecast){
      const anticipated=advance(r,s,action()).events.map(summary);
      $('notice').textContent=`Preview ${pad(s.tick+1)} · ${anticipated.join(' · ')||'Letters advance one station; no impacts or exits.'}`;
    }else $('notice').textContent=msg||(s.tick===0?'Choose a lane and advance. Letters cross five stations before collection.':`Pulse ${pad(s.tick)} recorded. ${r.stock-s.used} ${r.stock-s.used===1?'letter':'letters'} left to dispatch.`);
    if(storageNote)$('notice').append(' '+storageNote);
    $('undo').disabled=!tape().length||viewing;$('replay').disabled=!tape().length||viewing;$('reset').disabled=!tape().length||viewing;
    $('preview').disabled=frozen;$('preview').setAttribute('aria-pressed',String(forecast&&!frozen));$('preview').textContent=forecast&&!frozen?'Hide preview':'Preview paths';
    $('log').innerHTML=s.tick?states.slice(1,s.tick+1).reverse().map(st=>`<div class="logrow"><b>${pad(st.tick)}</b><span>${shortAction(tape()[st.tick-1])}${st.events.length?' · '+st.events.map(summary).join(' · '):''}</span></div>`).join(''):'<div class="logrow muted">Your first dispatch will appear here.</div>';
    if(active && !document.activeElement?.id){$(active)?.focus({preventScroll:true});}
  }
  function dialog(html){$('modal').innerHTML=html;if(!$('dialog').open)$('dialog').showModal();}
  function atlas(){dialog('<h2>Route atlas</h2><p>Each contract has its own launch lanes, timetable and return traffic. Your dispatches are saved on this device.</p>'+routes.map((r,i)=>`<button class="atlasrow" data-route="${i}"><span>${pad(i+1)}</span>${r.name}<small>${campaign.best[i]?'✓ Fulfilled':campaign.tapes[i].length?'In progress':'Open'}</small></button>`).join(''));}
  function restart(){campaign.tapes[campaign.route]=[];enter(campaign.route);}
  function pulse(){
    const r=route(),s=live();
    if(review!==null){review=null;render();return;}
    if(s.tick===r.pulses){if(won(r,s)){if(campaign.route===2)atlas();else enter(campaign.route+1);}else restart();return;}
    const next=advance(r,s,action());tape().push(action());states.push(next);
    if(won(r,next))campaign.best[campaign.route]=tape().slice();
    save();render(true);
  }
  $('step').onclick=pulse;
  $('desklink').onclick=()=>{$('desk').scrollIntoView();};
  $('atlas').onclick=atlas;$('close').onclick=()=>$('dialog').close();
  $('guide').onclick=()=>dialog(`<h2>Field guide</h2><ol><li><b>Book a departure.</b> Select A, B or C, or Hold to save a letter. The red envelopes are yours; the pale returns enter from the right.</li><li><b>Count five stations.</b> A letter sent on pulse 01 enters station 01 immediately and exits on pulse 06. Match the lane and pulse on the collection manifest to earn 3¢.</li><li><b>Set the relay.</b> When a letter leaves station 03, it follows the current arrow up one lane, straight or down one. Both sides use the same relay. At an outer edge it stays in the nearest lane.</li><li><b>Intercept returns.</b> Opposing letters cancel when they arrive in one cell or swap the ends of one edge. Each interception earns 1¢. Letters passing on different tracks survive.</li><li><b>Finish the contract.</b> Deliver both scheduled letters and meet the interception quota. Use the ledger to undo, review or replay a different decision.</li></ol><p>Keyboard: 1–3 choose A–C, 0 holds, Q/W/E set lift/straight/drop. Tab to Advance pulse and press Enter.</p>`);
  $('hint').onclick=()=>dialog('<h2>Route hint</h2><p>'+route().note+'</p>');
  $('reset').onclick=()=>dialog('<h2>Restart this route?</h2><p>This clears its current tape. Previously fulfilled contracts stay in the atlas.</p><button id="confirmReset" class="primary">Restart route</button>');
  $('replay').onclick=()=>{review=0;render();};
  $('undo').onclick=()=>{const a=tape().pop();lane=a.lane;gate=a.gate;rebuild();save();render();};
  $('preview').onclick=()=>{forecast=!forecast;render();};
  document.addEventListener('click',e=>{
    const b=e.target.closest('button');if(!b||b.disabled)return;
    if(b.dataset.type){if(b.dataset.type==='lane')lane=Number(b.dataset.val);else gate=Number(b.dataset.val);render();}
    if(b.dataset.route!==undefined){$('dialog').close();enter(Number(b.dataset.route));}
    if(b.id==='confirmReset'){$('dialog').close();restart();}
    if(b.id==='prev'){review--;render();}
    if(b.id==='next'){review++;render(true);}
    if(b.id==='branch'){const point=review;dialog(`<h2>Resume at pulse ${pad(point)}?</h2><p>Keep the first ${point} decisions and replace the remaining ${tape().length-point} on this tape.</p><button id="confirmBranch" class="primary">Resume here</button>`);}
    if(b.id==='confirmBranch'){$('dialog').close();const a=tape()[review];tape().splice(review);lane=a.lane;gate=a.gate;review=null;rebuild();save();render();}
  });
  document.addEventListener('keydown',e=>{
    if(e.ctrlKey||e.altKey||e.metaKey||$('dialog').open||review!==null||live().tick===route().pulses)return;
    const binds={'1':'lane-0','2':'lane-1','3':'lane-2','0':'lane--1',q:'gate--1',w:'gate-0',e:'gate-1'};
    if(binds[e.key]){$(binds[e.key]).click();e.preventDefault();}
  });
  window.matchMedia('(max-width:600px)').addEventListener('change',()=>render());
  enter(campaign.route);
})();

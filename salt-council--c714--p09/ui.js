"use strict";
const E=SaltCouncil, $=sel=>document.querySelector(sel);
const paths={
 draw:'<path d="m2 19 7-10 5 8 3-5 5 7ZM8 12l2 2 1-1M15 9l2-3 2 3"/>',
 flush:'<path d="M12 2C9 7 5 11 5 15a7 7 0 0 0 14 0c0-4-4-8-7-13ZM9 15a3 3 0 0 0 2 3"/>',
 mend:'<path d="M2 18h20M3 15l5-7h7l6 7M6 12h12m-9-4 3 7m1-6 2 5"/>',
 grain:'<path d="m5 21 13-17M8 17c-4 0-4-3-4-6 3 0 5 2 4 6Zm4-5c-3-1-4-4-3-7 3 1 4 3 3 7Zm1 0c4 1 6-1 7-4-4-1-6 1-7 4Zm-5 6c5 1 7-1 8-4-4 0-7 1-8 4Z"/>',
 coin:'<ellipse cx="12" cy="7" rx="8" ry="3"/><path d="M4 7v5c0 4 16 4 16 0V7M4 12v5c0 4 16 4 16 0v-5"/>',
 soil:'<path d="m2 17 6-9 4 5 3-7 7 11H2Zm3 4h14"/>',
 heat:'<circle cx="12" cy="12" r="4"/><path d="M12 1v3m0 16v3M1 12h3m16 0h3M4 4l2 2m12 12 2 2M20 4l-2 2M6 18l-2 2"/>',
 rain:'<path d="M5 14a4 4 0 0 1 0-8 5 5 0 0 1 9-2 4 4 0 1 1 4 10H5ZM7 17l-2 4m8-4-2 4m8-4-2 4"/>',
 breeze:'<path d="M2 8h11c5 0 5-7 1-6M1 12h16c6 0 6-8 2-7M3 16h10c4 0 4 6 0 6"/>',
 surge:'<path d="M1 15c6 0 5-12 15-12-5 4-3 9 3 9M1 15q3 4 7 0 3 4 7 0 4 4 8 0M1 20q3 4 7 0 3 4 7 0 4 4 8 0"/>',
 arrow:'<path d="M4 12h15m-6-6 6 6-6 6"/>'
};
const I=n=>'<svg viewBox="0 0 24 24" class="icon" aria-hidden="true">'+paths[n]+'</svg>';
const key="bracken-estuary-charter-v1";
let game, selected="draw", notice="";
try { const raw=localStorage.getItem(key); game=raw?E.readRecord(JSON.parse(raw)):E.replay("KESTREL"); }
catch {game=E.replay("KESTREL");notice="Your saved season could not be read. A fresh season is open.";}
function save(){try{localStorage.setItem(key,JSON.stringify(E.record(game)));notice="";}catch{notice="Browser storage is unavailable. Export the season from the ledger to keep it.";}}
function speak(t){$("#announce").textContent=t;}
const votesHtml=(votes)=>votes.map(v=>'<div class="seat"><b>'+v.name+'</b><span class="status '+(v.yes?'':'no')+'">'+(v.yes?'● In favor':'○ Opposed')+'</span><small>'+v.reason+'</small></div>').join("");
const stats=[["grain","grain","Grain","sacks"],["coin","coin","Treasury","coin"],["soil","soil","Soil salt","/ 12"],["levee","mend","Levee","/ 12"]];
function render(){
 const s=game.state, n=game.actions.length, week=Math.min(6,n+1), sky=game.skies[week-1], w=E.weather[sky], last=game.log.at(-1);
 if(!s.coin)selected="draw";
 const chosen=E.works[selected], times=game.ending?6:n;
 const projected=game.ending?null:E.resolve(s,selected,sky,week);
 const weather='<div class="weatherrow"><div class="weatherIcon">'+I(sky)+'</div><div><div class="kicker">This week’s forecast</div><h3>'+w.name+'</h3><p>'+w.text+'</p></div></div>';
 const controls=Object.entries(E.works).map(([k,a])=>'<button class="act '+(selected===k?'sel':'')+'" type="button" aria-pressed="'+(selected===k)+'" data-act="'+k+'" '+(!s.coin&&k!=='draw'?'disabled':'')+'><span class="disc">'+I(k)+'</span><span><strong>'+a.name+'</strong><small>'+a.desc+'</small></span><span class="radio" aria-hidden="true"></span></button>').join('');
 const pins=Object.entries(E.works).map(([k,a])=>'<button class="pin '+k+' '+(!game.ending&&selected===k?'sel':'')+'" aria-label="Select '+a.name+'" data-act="'+k+'" '+(game.ending||(!s.coin&&k!=='draw')?'disabled':'')+'><b>'+I(k)+'</b>'+a.site+'</button>').join('');
 const order=game.ending?'<div class="finalCard"><div class="kicker">Charter '+(game.ending.win?'ratified':'lost')+'</div><h2>'+game.ending.title+'</h2><p>'+game.ending.text+'</p><p><b>'+s.seals+' of 3 seals</b> · '+game.log[5].ballot+' of 3 final votes</p><button class="primary" data-go="ledger">Read season ledger '+I("arrow")+'</button><div class="actions"><button data-go="retry">Retry this seed</button><button data-go="new">New seed</button></div></div>':
 weather+(week<6?'<p class="next">Next week <b>'+E.weather[game.skies[week]].name+'</b> · '+E.weather[game.skies[week]].short+'</p>':'<p class="next"><b>Final ballot</b> after this week’s public work.</p>')+
 '<div class="ordersHead"><h2>Choose a public work</h2></div>'+controls+
 '<button class="primary issue" data-go="issue">Issue order '+I('arrow')+'</button>'+
 '<details class="preview"><summary>Preview this order</summary><p>'+chosen.name+' → '+stats.map(([k,,lab])=>lab+' '+projected.after[k]).join(' · ')+'. Pending soil change '+signed(projected.after.pending)+'. '+(projected.ballot===null?'No ballot this week.':projected.ballot+' of 3 seats in favor.')+'</p></details>';
 const heading=game.ending?"Season closed":"Week "+String(week).padStart(2,"0");
 $("#game").innerHTML='<section class="hero"><div><div class="kicker">Dry season council</div><h1>Bracken Estuary</h1><p>Steward the salt basin for six weeks. Earn the council’s charter.</p></div><div class="turnBox"><div class="cap">Season calendar</div><strong>'+heading+'</strong><div aria-hidden="true" class="turnStrip">'+Array.from({length:6},(_,i)=>'<i class="'+(i<times?'past':i===times?'now':'')+'"></i>').join("")+'</div><div class="meta">'+(game.ending?'Final ballot held':'of 06 weeks')+'</div></div></section>'+
 (notice?'<p role="alert" class="saveNotice">'+notice+'</p>':'')+
 '<div class="layout"><div class="basinGroup"><section class="plate"><div class="sectionHead"><h2>Basin survey</h2><span class="meta">Seed · '+game.seed+'</span></div><figure class="map"><div class="mapSurface"><img src="art/basin.webp" alt="Engraved panorama of white salt pans, a winding levee and green fields around Bracken Estuary.">'+pins+'</div><figcaption class="mapfoot"><span>Bracken Estuary · lower tidal basin</span><span class="north">N ↗</span></figcaption></figure><div class="reserves">'+stats.map(([k,icon,lab,unit])=>'<div class="stat '+k+'"><div class="row">'+I(icon)+lab+'</div><strong>'+s[k]+'</strong><small>'+unit+'</small><div aria-hidden="true" class="statbar"><i style="width:'+s[k]/12*100+'%"></i></div></div>').join("")+'</div></section>'+
 '<section class="council"><div class="sectionHead"><h2>Council standing</h2><span class="badge">'+s.seals+' / 3 seals</span></div><div class="votegrid">'+votesHtml(E.ballots(s))+'</div><div class="brief">'+(last?'<b>Week '+last.week+' · '+E.works[last.action].name+'.</b> '+last.notes.join(" ")+(last.ballot!==null?' Ballot '+last.ballot+'/3.':''):'Ballots fall in weeks 2, 4 and 6. A majority earns a seal.')+(s.pending?' '+(game.ending?'Soil change left by the charter':'Next week’s soil change')+' <b>'+signed(s.pending)+'</b>.':'')+'</div></section></div>'+
 '<section class="orderPane" aria-label="Weekly orders">'+order+'</section></div>';
}
function signed(n){return n>0?'+'+n:''+n;}
function modal(title,html){
 $("#dialogTitle").textContent=title;$("#dialogBody").innerHTML=html;
 const d=$("#modal");if(!d.open)d.showModal();d.scrollTop=0;
}
function guide(){
 modal("Field guide",'<p class="dialogLead">Your charge is to keep Bracken Estuary fed and secure a six-week charter.</p><h3>Earn the charter</h3><p>Finish with at least 1 grain, earn a majority in week 6, and hold two or more seals. Two of three seats make a majority. Votes take place after work, harvest and dues in weeks 2, 4 and 6.</p><h3>Read the basin</h3><ul class="notes"><li>Each week, last week’s salt change reaches the soil first. Your order then takes effect, followed by the weather and harvest.</li><li>Soil salt 0–3 yields 3 grain, 4–6 yields 2, 7–9 yields 1, and 10–12 yields 0. Households eat 2 grain per week. Rain adds 1 to harvest and flushes 1 salt. Dry wind costs 1 harvest.</li><li>A spring tide checks the levee after your order. Below 3 strength, it spoils 2 grain and adds 2 salt. Every spring tide wears 2 levee.</li><li>Drawing earns 3 coin and adds 3 soil salt next week. Irrigation costs 1 coin, adds 2 grain now and flushes 3 salt next week. A levee repair costs 1 coin and raises strength by 3.</li><li>Resources stay between 0 and 12. Ballot weeks pay up to 1 coin in dues. Soil salt queued in week 6 informs the green-inheritance ending.</li></ul><h3>Keep a season</h3><p>Your issued orders save on this browser. Open the season ledger to export, restore, inspect each week or compare an alternate public work. The same seed and orders reproduce the same season.</p>');
}
function ledger(){
 modal("Season ledger",'<p class="dialogLead">Seed '+game.seed+' · '+game.log.length+' of 6 orders issued · '+game.state.seals+' seals</p>'+
 (!game.log.length?'<p>The ledger opens with the first issued order.</p>':'')+
 game.log.map(r=>'<details class="ledgerRow"><summary><span class="meta">W'+r.week+'</span>'+E.works[r.action].name+' · '+E.weather[r.sky].name+'</summary><p>'+r.notes.join(" ")+'</p><p>'+stats.map(([k,,name])=>name+' '+r.before[k]+' → '+r.after[k]).join(' · ')+'</p><p>Pending soil change '+signed(r.after.pending)+'. '+(r.ballot===null?'No ballot this week.':r.votes.map(v=>v.name+' '+(v.yes?'yes':'no')).join(' · ')+'. Seal '+(r.ballot>=2?'earned':'withheld')+'.')+'</p></details>').join('')+
 (game.ending?'<h3>'+game.ending.title+'</h3><p>'+game.ending.text+'</p>':'')+
 '<div class="actions"><button data-go="export">Export season</button><button data-go="import">Import season</button>'+(game.log.length?'<button data-go="watch">Replay orders</button><button data-go="compare">Compare an order</button>':'')+'</div><input type="file" id="file" accept="application/json,.json" hidden><p id="formError" role="alert" class="error"></p>');
}
let frame=0, imported=null, compared=null;
function watch(){
 const r=game.log[frame];modal('Order replay','<p class="meta">Seed '+game.seed+' · Week '+r.week+' / '+game.log.length+'</p><h3>'+E.works[r.action].name+'</h3><p>'+E.weather[r.sky].name+'. '+r.notes.join(" ")+'</p><p>'+stats.map(([k,,name])=>name+' '+r.before[k]+' → '+r.after[k]).join(' · ')+'</p><p>'+ (r.ballot===null?'No ballot this week.':r.ballot+' of 3 voted in favor. '+r.after.seals+' seals held.')+'</p><div class="actions"><button data-go="prev" '+(frame===0?'disabled':'')+'>Previous week</button><button data-go="next" '+(frame===game.log.length-1?'disabled':'')+'>Next week</button><button data-go="ledger">Ledger</button></div>');
}
function compare(week,work){
 const original=game.log[week-1];
 const eligible=Object.keys(E.works).filter(k=>k!==original.action&&(k==='draw'||original.before.coin>=1));
 work=eligible.includes(work)?work:eligible[0];
 const weekOptions=game.log.map(r=>'<option value="'+r.week+'" '+(r.week===week?'selected':'')+'>Week '+r.week+' · '+E.works[r.action].name+'</option>').join('');
 const workOptions=eligible.map(k=>'<option value="'+k+'" '+(k===work?'selected':'')+'>'+E.works[k].name+'</option>').join('');
 const form='<div class="compareForm"><label>Change an issued week<select id="compareWeek">'+weekOptions+'</select></label><label>Alternative work<select id="compareWork" '+(!work?'disabled':'')+'>'+workOptions+'</select></label></div>';
 let body='<p class="dialogLead">Change one order and keep the same forecast and later orders. Your active season stays saved while you compare.</p>'+form;
 if(!work){
   compared=null;modal('Compare an order',body+'<p>The treasury was empty at the start of week '+week+'. Drawing salt was the only affordable work.</p><div class="actions"><button data-go="ledger">Back to ledger</button></div>');
   return;
 }
 compared=E.compareOrder(game,week,work);
 const alt=compared.alternate, block=compared.blocked;
 const end=alt.log.length;
 const activeAt=game.log[end-1].after,other=alt.log[end-1].after;
 const column=(lab,x,y)=>'<tr><th scope="row">'+lab+'</th><td>'+x+'</td><td class="'+(x===y?'':'changed')+'">'+y+'</td></tr>';
 const status=block?'Stops before week '+block.week:alt.ending?alt.ending.title:'Through week '+end;
 body+='<div class="comparisonResult"><div class="cap">Alternative outcome</div><h3>'+status+'</h3><p>'+(block?'The original week '+block.week+' order, '+E.works[block.action].name+', needs 1 coin. The alternative has 0. Continue the fork to choose a different work.':alt.ending?'Original ending: '+game.ending.title+'.':'Both paths include all issued orders.')+'</p></div>';
 body+='<table class="compareTable"><caption>After week '+end+'</caption><thead><tr><th scope="col">Basin</th><th scope="col">Original</th><th scope="col">Alternative</th></tr></thead><tbody>'+stats.map(([k,,lab])=>column(lab,activeAt[k],other[k])).join('')+column('Seals',activeAt.seals,other.seals)+'</tbody></table>';
 body+='<h3>Week by week</h3>'+alt.log.slice(week-1).map(row=>{
   const was=game.log[row.week-1];
   const vote=v=>v.ballot===null?'no ballot':v.ballot+'/3 votes';
   const voters=was.votes.filter((v,i)=>v.yes!==row.votes[i].yes).map(v=>v.name);
   return '<details class="ledgerRow"><summary><span class="meta">W'+row.week+'</span>'+E.works[row.action].name+' · '+row.harvest+' grain harvested</summary><p>'+E.weather[row.sky].name+'. Original → alternative: harvest '+was.harvest+' → '+row.harvest+', soil salt '+was.after.soil+' → '+row.after.soil+', pending salt '+signed(was.after.pending)+' → '+signed(row.after.pending)+'.</p><p>Original '+vote(was)+' · alternative '+vote(row)+'. '+(row.ballot!==null&&voters.length?'Changed seats: '+voters.join(', ')+'.':'')+'</p></details>';
 }).join('');
 body+='<div class="actions"><button data-go="adopt">Continue this fork</button><button data-go="ledger">Back to ledger</button></div>';
 modal('Compare an order',body);
}
function newSeason(){
 modal("Start a season",'<p class="dialogLead">The seed sets the weather for all six weeks. Starting a season replaces the current one. Export its ledger first to keep a copy.</p><form id="seedForm"><label for="seed">Season seed</label><input id="seed" maxlength="24" value="'+game.seed+'" required><div class="actions"><button type="button" data-go="random">Random seed</button><button type="submit">Start season</button></div><p id="formError" role="alert" class="error"></p></form>');
}
function setGame(g){game=g;selected="draw";save();render();if($("#modal").open) $("#modal").close();window.scrollTo(0,0);}
function dispatch(action){
 if(action==="rules")return guide();
 if(action==="ledger")return ledger();
 if(action==="new")return newSeason();
 if(action==="retry")return setGame(E.replay(game.seed));
 if(action==="random"){const bytes=new Uint32Array(1);crypto.getRandomValues(bytes);$("#seed").value="MARSH-"+bytes[0].toString(36).toUpperCase();return;}
 if(action==="compare")return compare(1);
 if(action==="adopt"&&compared){
   return modal("Continue this fork",'<p>The active season will be replaced with the alternative '+compared.alternate.actions.length+'-order record for <b>'+game.seed+'</b>. Export the original from the ledger first to keep both paths.</p><div class="actions"><button data-go="acceptFork">Use alternative season</button><button data-go="backFork">Back to comparison</button></div>');
 }
 if(action==="backFork"&&compared)return compare(compared.week,compared.action);
 if(action==="acceptFork"&&compared){setGame(compared.alternate);compared=null;return;}
 if(action==="watch"){frame=0;return watch();}
 if(action==="prev"||action==="next"){frame+=action==="prev"?-1:1;return watch();}
 if(action==="issue"){
   if(game.ending)return;
   game=E.replay(game.seed,[...game.actions,selected]);const r=game.log.at(-1);save();render();
   speak('Week '+r.week+' resolved. '+r.notes.join(" ")+(r.ballot!==null?' Ballot '+r.ballot+' of 3.':'')+(game.ending?' '+game.ending.title:''));
   if(game.ending) $(".finalCard button").focus({preventScroll:true}); else $(".issue").focus({preventScroll:true});
   return;
 }
 if(action==="export"){
   const blob=new Blob([JSON.stringify(E.record(game),null,2)+'\n'],{type:'application/json'});
   const url=URL.createObjectURL(blob),a=document.createElement('a');
   a.href=url;a.download='salt-council-'+game.seed.toLowerCase().replaceAll(' ','-')+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1500);return;
 }
 if(action==="import")return $("#file").click();
 if(action==="load"&&imported){setGame(imported);imported=null;}
}
document.addEventListener("click",event=>{
 const b=event.target.closest("button");
 if(b?.dataset.act){selected=b.dataset.act;const wasMap=b.classList.contains('pin');render();document.querySelector((wasMap?".pin":".act")+'[data-act="'+selected+'"]').focus({preventScroll:true});speak(E.works[selected].name+' selected.');}
 else if(b?.dataset.go)dispatch(b.dataset.go);
});
document.addEventListener('submit',e=>{if(e.target.id!=="seedForm")return;e.preventDefault();try{setGame(E.replay($("#seed").value.trim()));}catch(err){$("#formError").textContent=err.message;}});
document.addEventListener('change',async e=>{
 if(e.target.id==="compareWeek"||e.target.id==="compareWork"){
   const control=e.target.id;compare(Number($("#compareWeek").value),control==="compareWork"?$("#compareWork").value:null);
   document.getElementById(control).focus({preventScroll:true});return;
 }
 if(e.target.id!=="file")return;
 try{
   const file=e.target.files[0];if(!file)return;if(file.size>16384)throw new Error("Choose a season file smaller than 16 KB.");
   imported=E.readRecord(JSON.parse(await file.text()));
   modal("Restore a season",'<p>Replace the current season with seed <b>'+imported.seed+'</b> after '+imported.actions.length+' orders?</p><div class="actions"><button data-go="load">Restore season</button><button data-go="ledger">Cancel</button></div>');
 }catch(err){$("#formError").textContent="Import failed. "+err.message;e.target.value="";}
});
$("#close").onclick=()=>$("#modal").close();
$("#modal").addEventListener('click',e=>{if(e.target===$("#modal")){const b=e.target.getBoundingClientRect();if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)e.target.close();}});
render();

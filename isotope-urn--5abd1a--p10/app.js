"use strict";
const $=id=>document.getElementById(id);
const KEY="field-archive.urn.v1";
let live, view=null, cursor=0, filter=0, selected=null, saveNote="";
try {
  const stored=localStorage.getItem(KEY);
  live=stored ? Urn.read(JSON.parse(stored)) : Urn.start("PELAGIC-07");
} catch {live=Urn.start("PELAGIC-07");saveNote="Previous local save unavailable.";}
const state=()=>view ? Urn.read({...view,events:view.events.slice(0,cursor)}) : live;
const sym=["●","◆","○"];
const formatReading=s=>s.assay!==null ? Urn.types[s.assay]+" confirmed" : s.hit ? Urn.types[Urn.filters[s.filter].target]+" detected" : s.filter===0 ? "Azure or Pearl" : "Amber or Azure";
const pad=n=>String(n).padStart(2,"0");
function save() {try{localStorage.setItem(KEY,JSON.stringify(Urn.record(live)));saveNote="";}catch{saveNote="Local saving unavailable. Export your record.";}}
function action(kind,arg) {if(view)return;Urn.apply(live,{kind,arg});save();render();}
function button(id,label,cl="outline"){return '<button id="'+id+'" class="'+cl+'">'+label+'</button>';}
function show(title,html){$("dialogbody").innerHTML='<h2>'+title+'</h2>'+html;if(!$("modal").open)$("modal").showModal();}
function closeModal(){$("modal").close();}
function odds(p){return p===0 ? "0%" : p===1 ? "100%" : p<.005 ? "<1%" : p>.995 ? ">99%" : Math.round(100*p)+"%";}
function render(){
  const s=state(), c=Urn.cases[s.round], done=Urn.closed(s), probs=Urn.belief(s.round,Urn.masks(s.scans));
  const frozen=done||!!view;
  const shownLens=view ? (s.scans.at(-1)?.filter ?? 0) : filter;
  $("position").textContent=pad(s.round+1)+" / 03";
  $("site").textContent=c.code+"–"+pad(s.round+1)+"   /   "+c.place.toUpperCase();
  $("caseName").textContent=c.name;
  $("vial").style.filter=["none","hue-rotate(335deg)","hue-rotate(163deg)"][s.round];
  $("deck").innerHTML="UNSEEN <b>"+pad(12-s.scans.length)+" / 12</b>";
  $("assays").innerHTML="CAMPAIGN ASSAYS <b>"+s.credits+" / 3</b>";
  $("filters").innerHTML=Urn.filters.map((f,i)=>'<button class="filter" data-filter="'+i+'" aria-pressed="'+(shownLens===i)+'" '+(frozen?'disabled':'')+'><i aria-hidden="true" class="orb '+(i?'pearl':'')+'"></i>'+f.name+'</button>').join("");
  $("scan").disabled=frozen||s.scans.length===12;
  $("scan").innerHTML=(done ? "Specimen filed" : s.scans.length===12 ? "All grains scanned" : "Scan next grain")+' <span aria-hidden="true">→</span>';
  $("readout").textContent=s.scans.length ? "#"+pad(s.scans.length)+" · "+formatReading(s.scans.at(-1)) : "Awaiting first scan";
  $("forecast").hidden=done||s.scans.length===12;
  if(!$("forecast").hidden&&$("forecast").open)showForecast();
  $("profiles").innerHTML=c.profiles.map((p,i)=>'<button class="profile" aria-label="'+p+', '+c.mixes[i].map((n,j)=>n+' '+Urn.types[j]).join(', ')+', model odds '+odds(probs[i])+'" data-profile="'+i+'" aria-pressed="'+((done?s.results[s.round].choice:(view?null:selected))===i)+'" '+(frozen?'disabled':'')+'><span class="profile-id">'+String.fromCharCode(65+i)+'</span><span class="profile-name">'+p+'</span><span class="mix">'+c.mixes[i].map((n,j)=>'<span title="'+Urn.types[j]+'"><i aria-hidden="true" class="type t'+j+'">'+sym[j]+'</i> <span class="sr">'+Urn.types[j]+' </span>'+n+'</span>').join("")+'</span><b class="odds">'+odds(probs[i])+'</b><i class="meter" aria-hidden="true"><i style="width:'+100*probs[i]+'%"></i></i></button>').join("");
  $("file").disabled=frozen||selected===null||!s.scans.length;
  $("logCount").textContent=pad(s.scans.length)+" / 12";
  $("log").innerHTML=s.scans.length ? s.scans.map((obs,i)=>'<div class="entry"><span class="num">'+pad(i+1)+'</span><div><strong>'+formatReading(obs)+'</strong><small>'+Urn.filters[obs.filter].name+(obs.assay!==null ? " · verified by assay" : obs.hit ? " · single match" : " · split reading")+'</small></div>'+(!obs.hit&&obs.assay===null ? '<button data-assay="'+i+'" '+(frozen||!s.credits?'disabled':'')+' aria-label="Assay reading '+(i+1)+'">Assay (1)</button>' : '<span class="chip">RESOLVED</span>')+'</div>').reverse().join("") : '<p class="empty"><i aria-hidden="true">≋</i> Your first scan will appear here.</p>';
  const r=s.results[s.round];
  $("after").innerHTML=done ? '<div class="result"><strong>'+(r.right?"Correct identification":"Incorrect identification")+'</strong><p class="note">Filed '+c.profiles[r.choice]+' · Actual '+c.profiles[r.truth]+' · '+r.points+' points</p>'+(!view ? button("advance",s.round<2 ? "Open next specimen →" : "Review campaign →","primary") : "")+'</div>' : '';
  $("seedfoot").textContent=saveNote || "SEED / "+s.seed;
  if($("advance"))$("advance").onclick=()=>{if(s.round===2){summary();return;}selected=null;filter=0;action("advance",0);};
  const bar=$("replaybar");bar.hidden=!view;
  if(view) {bar.innerHTML='<b>Record playback · '+cursor+' / '+view.events.length+'</b>'+button("back","Back","")+button("step","Step","")+button("exit","Return to game","");$("back").disabled=!cursor;$("step").disabled=cursor===view.events.length;$("back").onclick=()=>{cursor--;render();};$("step").onclick=()=>{cursor++;render();};$("exit").onclick=()=>{view=null;render();};}
}
function showForecast(){
  const s=state(), predictions=Urn.forecast(s.round,Urn.masks(s.scans));
  $("forecastbody").innerHTML='<p class="note">Match chance is the probability of detecting the named mineral. Higher expected gain means a lens is more likely to distinguish the recipes on average.</p><table><thead><tr><th>Lens</th><th>Match chance</th><th>Expected gain</th></tr></thead><tbody>'+predictions.map((f,i)=>'<tr><th>'+Urn.filters[i].name+'</th><td>'+odds(f.hit)+'</td><td>'+f.gain.toFixed(3)+' bits</td></tr>').join("")+'</tbody></table>';
}
$("forecast").ontoggle=()=>{if($("forecast").open)showForecast();};
function playback(record){Urn.read(record);view=record;cursor=0;closeModal();render();scrollTo(0,0);}
function summary(){
 const s=live, correct=s.results.filter(r=>r.right).length;
 show(correct>=2?"Campaign cleared":"Campaign concluded",'<p><b>'+correct+' of 3 identified · '+s.results.reduce((a,r)=>a+r.points,0)+' points</b></p><ol>'+s.results.map((r,i)=>'<li>'+Urn.cases[i].name+' — '+Urn.cases[i].profiles[r.truth]+', '+r.points+' points</li>').join("")+'</ol>'+button("watch","Replay this campaign","primary")+button("openmenu","Campaign options"));
 $("watch").onclick=()=>playback(Urn.record(live));$("openmenu").onclick=menu;
}
function menu(){
 show("Campaign record",'<p>Seed <b>'+live.seed+'</b> · Specimen '+(live.round+1)+' of 3 · '+live.results.reduce((a,r)=>a+r.points,0)+' points.</p>'+button("watch","Replay saved actions")+button("export","Export field record")+button("import","Open record for playback")+'<hr><form id="newform"><label for="newseed">New campaign seed</label><input id="newseed" required pattern="[A-Za-z0-9_\\-]{1,32}" maxlength="32" value="'+live.seed+'"><p class="note">Starting replaces your local campaign. Export it above to keep a copy.</p><button class="primary">Start campaign →</button></form><p class="notice" id="error" role="status"></p>');
 $("watch").onclick=()=>playback(Urn.record(live));
 $("export").onclick=()=>{const blob=new Blob([JSON.stringify(Urn.record(live),null,2)],{type:"application/json"}),url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download="urn-"+live.seed+".json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
 $("import").onclick=()=>$("importer").click();
 $("newform").onsubmit=e=>{e.preventDefault();try{live=Urn.start($("newseed").value.trim());view=null;selected=null;filter=0;save();closeModal();render();}catch(err){$("error").textContent=err.message;}};
}
$("importer").onchange=async e=>{const file=e.target.files[0];e.target.value="";if(!file)return;try{if(file.size>16000)throw Error("Field record must be smaller than 16 KB.");const record=JSON.parse(await file.text());playback(record);}catch(err){menu();$("error").textContent="Record could not be opened. "+err.message;}};
$("runmenu").onclick=menu;$("dismiss").onclick=closeModal;
$("rules").onclick=()=>show("Field guide",'<ol><li>Each urn holds 12 grains from one of three named recipes. The symbols are ● amber, ◆ azure and ○ pearl.</li><li>Choose the amber or pearl lens before scanning. A match identifies that mineral. A split reading leaves two possibilities. Every scan moves to a fresh grain.</li><li>Spend one of three campaign-wide assays on any split reading to reveal its exact mineral. Model odds use the full history, including later assays.</li><li>Select a profile and file it to score. A correct answer earns 160 points less 4 per scan and 15 per assay on that urn. A miss earns zero. Identify at least two urns to clear the campaign.</li></ol>');
$("filters").onclick=e=>{const b=e.target.closest("[data-filter]");if(b&&!b.disabled){filter=+b.dataset.filter;render();$("filters").querySelector('[data-filter="'+filter+'"]').focus();}};
$("profiles").onclick=e=>{const b=e.target.closest("[data-profile]");if(b&&!b.disabled){selected=+b.dataset.profile;render();$("profiles").querySelector('[data-profile="'+selected+'"]').focus();}};
$("scan").onclick=()=>action("scan",filter);
$("log").onclick=e=>{const b=e.target.closest("[data-assay]");if(b&&!b.disabled)action("assay",+b.dataset.assay);};
$("file").onclick=()=>{const p=Urn.cases[live.round].profiles[selected];show("File "+p+"?",'<p>This closes the specimen and reveals the hidden profile.</p>'+button("commit","File as "+p,"primary")+button("cancel","Keep investigating"));$("cancel").onclick=closeModal;$("commit").onclick=()=>{closeModal();action("file",selected);$("after").scrollIntoView({block:"nearest"});};};
render();

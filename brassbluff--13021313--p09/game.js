'use strict';
const $=id=>document.getElementById(id);
const KEY='brassbluff.record.v1', G=Brass, modal=$('modal');
const names=['You','The Rook'];
const numWords=['','one','two','three','four','five','six','seven','eight'];
let game, cursor=null, returning, storageOK=true, message='';
const randomSeed=()=>Array.from(crypto.getRandomValues(new Uint32Array(2)),n=>n.toString(36)).join('-');
const cap=s=>s[0].toUpperCase()+s.slice(1);
const pad=n=>String(n).padStart(2,'0');
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const $body=$('dialog-body');
function save(){
  try{localStorage.setItem(KEY,JSON.stringify(G.pack(game)));storageOK=true;}catch{storageOK=false;}
}
try{
  const raw=localStorage.getItem(KEY);
  game=raw?G.replay(JSON.parse(raw)):G.create(randomSeed());
  message=raw?'Your saved match is open.':'';
}catch{game=G.create(randomSeed());message='The previous save could not be opened. A fresh match is ready.';}
save();
const pips=[[],[5],[1,9],[1,5,9],[1,3,7,9],[1,3,5,7,9],[1,3,4,6,7,9]];
function die(f,shown=false){
  if(!f) return '<span class="sealed" role="img" aria-label="Hidden die">?</span>';
  return '<span class="die'+(shown?' shown':'')+'" role="img" aria-label="'+numWords[f]+(shown?', publicly inspected':'')+'">'+pips[f].map(k=>'<i class="pip" style="grid-area:'+Math.ceil(k/3)+' / '+((k-1)%3+1)+'"></i>').join('')+'</span>';
}
function bidCopy(b){
  const n=numWords[b.f]+(b.q===1?'':b.f===6?'es':'s');
  return 'At least '+numWords[b.q]+' '+n+' across both pouches.';
}
function logLine(e){
  if(e.type==='bid') return names[e.who]+(e.who===0?' claim ':' claims ')+G.label(e)+'.';
  if(e.type==='inspect')return names[e.who]+(e.who===0?' inspect':' inspects')+' die '+(e.index+1)+' from '+(e.who===0?'the Rook’s':'your')+' pouch and find'+(e.who===0?'':'s')+' a '+numWords[e.face]+'.';
  return names[e.who]+(e.type==='vouch'?(e.who===0?' vouch.':' vouches.'):(e.who===0?' challenge.':' challenges.'))+' '+e.actual+' found. '+names[e.loser]+(e.loser===0?' lose':' loses')+' one standing.';
}
function afterword(r){
  const seen=r.exposed[1], hand=r.hands[0], face=r.bid.f;
  const base=G.odds(hand,4,r.bid), seenChance=G.odds(hand.concat(seen),4-seen.length,r.bid);
  const percent=p=>(p*100).toLocaleString('en-US',{maximumFractionDigits:1})+'%';
  const count=hand.filter(d=>d===face).length;
  const evidence=seen.length
    ?'Your '+seen.length+' inspection'+(seen.length===1?'':'s')+' showed '+seen.map(f=>numWords[f]).join(' and ')+'. The estimate changed from '+percent(base)+' to <strong>'+percent(seenChance)+'</strong>.'
    :'With four rival dice hidden, the chance of the claim holding was <strong>'+percent(base)+'</strong>.';
  return '<details class="odds"><summary>What could I know?</summary><p>Your pouch supplied '+count+' of the '+r.bid.q+' required. '+evidence+'</p><p>These odds treat unseen dice as fair. The courier’s choice of bid can give additional clues.</p></details>';
}
function section(s){
  const r=s.round,b=r.bid,settled=s.phase!=='play',replay=cursor!==null;
  $('round-number').textContent=pad(r.number);
  $('slip-no').textContent='GUILD POST   /   DISPATCH '+pad(r.number);
  $('claim-source').textContent=b?(b.who===1?'THE ROOK CLAIMS':'YOUR CLAIM'):'OPENING THE DESK';
  $('claim-title').textContent=b?cap(G.label(b))+'.':'First word.';
  $('claim-detail').textContent=b?bidCopy(b):'Open with a claim about all eight dice.';
  $('hand').innerHTML=r.hands[0].map((f,i)=>die(f,i<r.exposed[0].length)).join('');
  $('hand-note').textContent=settled?'Both pouches open':r.exposed[0].length?r.exposed[0].length+' inspected by Rook':'Seen only by you';
  $('rival-label').textContent=settled?'Rook’s revealed dice':'Rook’s pouch';
  $('rival').innerHTML=(settled?r.hands[1]:Array.from({length:4},(_,i)=>r.exposed[1][i])).map(f=>die(f)).join('');
  $('inspection').hidden=settled||replay;
  $('seal-count').textContent=s.seals[0]+' / 2 seals';
  $('inspect').disabled=!s.seals[0];
  $('inspect').onclick=()=>act({type:'inspect'});
  $('inspection-help').textContent=s.seals[0]?'Two seals per match. Spend one to reveal a die and keep your turn.':'Both seals spent for this match.';
  $('turn-label').textContent=replay?'REPLAY':settled?(s.phase==='end'?'MATCH CLOSED':'DISPATCH CLOSED'):'YOUR MOVE';
  document.querySelector('.standing').innerHTML='<p class="kicker">GUILD STANDING</p>'+s.standing.map((v,i)=>'<div class="score"><span>'+names[i]+(i===1?' <em> / '+s.level.toUpperCase()+'</em>':'')+'</span><span class="marks" aria-label="'+v+' of 3">'+('◆ '.repeat(v)+'◇ '.repeat(3-v)).trim()+'</span></div>').join('');
  const out=$('response');
  if(replay){
    out.innerHTML='<h3>Match replay</h3><p class="note">Decision '+cursor+' of '+game.moves.length+' · '+(r.events.length?logLine(r.events.at(-1)):'A new dispatch opens.')+'</p><div class="choices"><button class="secondary" id="back">Previous</button><button class="action" id="forward">Next</button></div><button class="outline advance" id="return">Return to match</button>';
    $('back').disabled=cursor===0;$('forward').disabled=cursor===game.moves.length;
    $('back').onclick=()=>{cursor--;render();};$('forward').onclick=()=>{cursor++;render();};
    $('return').onclick=()=>{cursor=null;render();};
  } else if(settled){
    const res=r.result,win=res.loser===1,match=s.phase==='end';
    out.innerHTML='<h3>'+(match?(win?'The guild is yours.':'The Rook prevails.'):(win?'You win the round.':'The Rook wins.'))+'</h3><p class="note">'+logLine(res)+'</p><p class="result-line">'+(res.truth?'Claim held.':'Claim fell short.')+' Required '+b.q+' · Counted '+res.actual+'</p>'+afterword(r)+'<button id="advance" class="action advance">'+(match?'Replay this match':'Next dispatch →')+'</button>';
    $('advance').onclick=()=>match?startReplay():act({type:'next'});
  }else{
    out.innerHTML='<h3>'+(b?'Answer the claim.':'File your claim.')+'</h3><p class="note">'+(b?'Vouch if true. Challenge if false. A wrong call costs one standing.':'Choose the minimum count and face you believe are in both pouches.')+'</p>'+(b?'<div class="choices"><button class="action" id="vouch">Vouch</button><button class="secondary" id="challenge">Challenge</button></div>':'')+'<p class="kicker bid-label">'+(b?'OR RAISE THE CLAIM':'OPENING CLAIM')+'</p><div class="raise-controls"><label>Quantity<select id="qty"></select></label><label>Face<select id="face"></select></label><button class="outline" id="bid">'+(b?'Raise ↑':'File claim')+'</button></div>';
    if(b){$('vouch').onclick=()=>act({type:'vouch'});$('challenge').onclick=()=>act({type:'challenge'});}
    const bids=G.offers(b), qs=[...new Set(bids.map(b=>b.q))];
    $('qty').innerHTML=qs.map(q=>'<option>'+q+'</option>').join('');
    const setFaces=()=>{const q=+$('qty').value;$('face').innerHTML=bids.filter(b=>b.q===q).map(b=>'<option value="'+b.f+'">'+cap(numWords[b.f])+'</option>').join('');};
    setFaces();$('qty').onchange=setFaces;
    for(const id of ['qty','face','bid']) $(id).disabled=!bids.length;
    $('bid').onclick=()=>act({type:'bid',q:+$('qty').value,f:+$('face').value});
  }
}
function render(){
  const s=cursor===null?game:G.replay({...G.pack(game),moves:game.moves.slice(0,cursor)});
  section(s);
  $('status').textContent=(storageOK?'':'Browser storage unavailable. Export a record from the ledger. ')+(cursor!==null?'Replay · live match preserved.':message||'Match saved on this device.');
}
function act(a){
  try{
    const prev=game.round.events.length;
    G.move(game,a);save();
    const newEvents=game.round.events.slice(a.type==='next'?0:prev);
    message=game.phase==='play'?(newEvents.map(logLine).join(' ')||'Dispatch opened. Your move.'):'Match saved on this device.';
  }catch(e){message=e.message;}
  render();
}
function show(html){
  $body.innerHTML=html;if(!modal.open){returning=document.activeElement;modal.showModal();}modal.scrollTop=0;
}
function close(){modal.close();}
modal.addEventListener('close',()=>returning?.focus());
$('close').onclick=close;
$('rules').onclick=()=>show('<h2>Rules of the desk</h2><ol><li>Each courier rolls four dice. Ones count as ones. A claim names the minimum count of a face among all eight dice.</li><li>Vouch if the claim is true. Challenge if it is false. A correct answer costs the claimant one standing. A wrong answer costs the responder one.</li><li>Raise to take over the claim. Increase the quantity, or keep the quantity and choose a higher face. Eight sixes is the final legal claim.</li><li>Inspect a rival die before deciding. The die becomes public and you keep the turn. Each courier gets two inspection seals for the entire match.</li><li>A fresh dispatch rerolls all eight dice and alternates the opening seat. Each courier starts with three standing. Reach zero and the match ends.</li></ol><p>The Rook chooses from its own dice, inspected faces and public bids. Guildmaster weighs prior public verdicts when deciding when to bluff. Matches imported from the original edition use their original opponent.</p>');
function startReplay(){close();cursor=0;render();$('forward')?.focus();}
function ledger(){
  const rounds=[...game.rounds,game.round];
  show('<h2>Match ledger</h2><p>Seed <strong>'+esc(game.seed)+'</strong> · '+game.level+' · policy '+game.version+'</p>'+rounds.map(r=>'<details class="ledger-entry" '+(r===game.round?'open':'')+'><summary>Dispatch '+pad(r.number)+' · '+(r.result?(r.result.loser===1?'You won':'Rook won'):'Open')+'</summary><ol>'+r.events.map(e=>'<li>'+logLine(e)+'</li>').join('')+'</ol>'+(r.result?'<p>Your pouch · '+r.hands[0].join(' / ')+'<br>Rook’s pouch · '+r.hands[1].join(' / ')+'</p>'+afterword(r):'')+'</details>').join('')+'<div class="stamp-actions"><button class="solid" id="playback">Replay decisions</button><button class="outline" id="export">Export record</button></div>');
  $('playback').onclick=startReplay;
  $('export').onclick=()=>{
    const url=URL.createObjectURL(new Blob([JSON.stringify(G.pack(game),null,2)],{type:'application/json'}));
    const a=document.createElement('a');a.href=url;a.download='brassbluff-match.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),500);
  };
}
$('ledger').onclick=ledger;
$('new').onclick=()=>{
  show('<h2>Open a match</h2><p>Starting a match replaces the current save. You can export it from the match ledger.</p><form id="new-form"><label for="seed">Match seed</label><input id="seed" required maxlength="48" value="'+randomSeed()+'"><label for="level">Opponent</label><select id="level">'+G.levels.map(l=>'<option '+(l===game.level?'selected':'')+'>'+l+'</option>').join('')+'</select><div class="stamp-actions"><button class="solid">Start match</button></div></form><hr><label for="record">Load a saved record</label><textarea id="record" placeholder="Paste exported JSON"></textarea><div class="stamp-actions"><button class="outline" id="load">Load record</button></div><p id="error" class="error" role="alert"></p>');
  const swap=s=>{game=s;cursor=null;message='Match opened.';save();close();render();};
  $('new-form').onsubmit=e=>{e.preventDefault();try{swap(G.create($('seed').value.trim(),$('level').value));}catch(e){$('error').textContent=e.message;}};
  $('load').onclick=()=>{try{
    const text=$('record').value;if(text.length>64000) throw Error('Record exceeds 64 KB.');
    swap(G.replay(JSON.parse(text)));
  }catch{$('error').textContent='Invalid record. Check the exported JSON and try again. Your match is still saved.';}};
};
render();

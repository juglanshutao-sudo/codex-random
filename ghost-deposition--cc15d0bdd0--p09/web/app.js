'use strict';
const $ = id => document.getElementById(id);
let match, covered = false, pending = false, words;
const pad = n => String(n).padStart(2, '0');
const round = () => match.rounds.at(-1);
const fragment = r => r.moves.at(-1)?.prefix || '';
const format = n => n.toLocaleString('en-US');
const speaker = () => match.names[match.turn];
function verdict(r, names=match.names) {
  const v = r.result, lost = names[v.loser], penalty = 'GHOST'[v.score[v.loser]-1];
  let why;
  if (v.reason === 'terminal') why = fragment(r) + ' is a complete house word.';
  else if (v.reason === 'proof') why = v.proof + ' is a house word extending ' + fragment(r) + '. The challenge failed.';
  else if (!v.proof) why = 'The last move had no sealed witness. The challenge succeeded.';
  else if (!v.proof.startsWith(fragment(r)) || v.proof === fragment(r)) why = v.proof + ' fails to extend ' + fragment(r) + '. The challenge succeeded.';
  else why = v.proof + ' is outside the house index. The challenge succeeded.';
  return lost + (lost === 'You' ? ' take ' : ' takes ') + penalty + '. ' + why;
}
function actions(r) {
  const entries = r.moves.map(m => ({kind:'letter', ...m}));
  if (r.result && r.result.reason !== 'terminal') {
    entries.push({kind:'challenge', player:r.result.challenger, target:r.moves.at(-1).player, prefix:fragment(r)});
  }
  return entries;
}
function moveLabel(a, names) {
  return a.kind === 'challenge' ? names[a.player] + ' challenged ' + names[a.target] + ' on ' + a.prefix : names[a.player] + ' played ' + a.prefix.at(-1);
}
function openDialog(sub,title,html) {
  $('dsub').textContent=sub; $('dtitle').textContent=title; $('dbody').innerHTML=html;
  if (!$('dialog').open) $('dialog').showModal();
}
$('close').onclick = () => $('dialog').close();
$('dialog').addEventListener('click', e => {if (e.target === $('dialog')) {
  const b=$('dialog').getBoundingClientRect(); if(e.clientX<b.left || e.clientX>b.right || e.clientY<b.top || e.clientY>b.bottom) $('dialog').close();
}});
async function request(url,body) {
  const res = await fetch(url,body ? {method:'POST', headers:{'Content-Type':'application/json'},body:JSON.stringify(body)} : {});
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || 'Unable to load this table.');
  return data;
}
async function move(action,letter='',proof='') {
  if(pending) return; pending=true;
  try {
    match=await request('/play',{action,letter,proof,version:match.version});
    covered=match.mode==='duo' && !round().result;
    render(true);
  } catch(e) { $('error').textContent=e.message; }
  finally { pending=false; }
}
function render(focus=false) {
  $('modeBtn').disabled=false;
  $('recordBtn').disabled=false;
  const r=round(), prefix=fragment(r);
  $('error').textContent='';
  $('roundLabel').textContent='ROUND '+pad(match.rounds.length);
  $('status').textContent=match.finished?'Match closed':r.result?'Verdict filed':covered?'Handoff':'In play';
  $('modeName').textContent=match.mode==='solo'?'Solo match':'Two players';
  $('prefix').textContent=prefix || '∅'; $('prefix').className=prefix?'':'empty';
  $('caption').textContent=prefix ? prefix.length+' letter'+(prefix.length===1?'':'s')+' on the table' : 'Empty fragment · play the opening letter.';
  $('scope').textContent=format(match.entries)+' house words · 4–'+match.maxword+' letters';
  $('scores').innerHTML=match.names.map((name,i)=>'<div class="player"><b>'+name+'</b><div class="tiles" aria-label="'+match.score[i]+' of 5 penalties">'+[...'GHOST'].map((l,j)=>'<i aria-hidden="true" class="'+(j<match.score[i]?'hit':'')+'">'+l+'</i>').join('')+'</div></div>').join('');
  const entries = actions(r);
  $('moveCount').textContent=entries.length+' action'+(entries.length===1?'':'s');
  $('moves').innerHTML=entries.length?'<ol class="moves">'+entries.map((a,i)=>a.kind==='challenge'
    ? '<li class="decision"><span>'+pad(i+1)+' / Challenge</span><strong>'+moveLabel(a,match.names)+'</strong></li>'
    : '<li><span>'+pad(i+1)+' / '+match.names[a.player]+'</span><strong>'+a.prefix+'</strong></li>').join('')+'</ol>':'<p>Letters and challenges appear here as they are played.</p>';
  if(r.result) $('moves').insertAdjacentHTML('beforeend','<p class="receipt">'+verdict(r)+'</p>');
  $('moves').scrollTop=$('moves').scrollHeight;
  if (r.result) {
    const title=match.finished ? (match.names[1-r.result.loser]+(match.names[1-r.result.loser]==='You'?' win.':' wins.')) : {proof:'Witness accepted.',unsupported:'Challenge upheld.',terminal:'Word completed.'}[r.result.reason];
    $('action').innerHTML='<div class="turn">'+(match.finished?'Final verdict':'Round verdict')+'</div><h3>'+title+'</h3><p>'+verdict(r)+'</p><button id="advance" class="primary">'+(match.finished?'Review match':'Open next round')+' →</button>';
    $('advance').onclick=()=>match.finished?record():move('next');
  } else if(covered) {
    $('action').innerHTML='<div class="turn">Pass the device</div><h3>Over to '+speaker()+'.</h3><p>The last entry is sealed. Open your turn when you have the screen.</p><button id="advance" class="primary">Open my turn →</button>';
    $('advance').onclick=()=>{covered=false;render(true);};
  } else {
    $('action').innerHTML='<div class="turn">'+(speaker()==='You'?'Your turn':speaker()+'’s turn')+'</div><h3>File a letter.</h3><p>Seal a longer house word starting with the new fragment, or leave the witness blank to bluff.</p><form id="entry" autocomplete="off"><div class="fields"><label class="field" for="letter">Letter<input id="letter" placeholder="A–Z" maxlength="1" autocapitalize="characters" spellcheck="false"></label><label class="field" for="proof">Sealed witness<input id="proof" type="password" maxlength="32" autocomplete="off" autocapitalize="none" spellcheck="false" placeholder="Private word (optional)"></label></div><div class="buttons"><button class="primary">Play letter →</button><button class="alt" type="button" id="challenge" '+(prefix?'':'disabled')+'>Challenge</button></div></form>';
    if(prefix) {
      const target = match.names[r.moves.at(-1).player];
      $('challenge').setAttribute('aria-describedby','challengeHint');
      $('entry').insertAdjacentHTML('beforeend','<p id="challengeHint"><strong>Challenge '+target+' on '+prefix+'.</strong> If their witness holds, you take a penalty. Otherwise they do.</p>');
    }
    $('entry').onsubmit=e=>{e.preventDefault();if(!/^[A-Za-z]$/.test($('letter').value)){$('error').textContent='Enter one letter from A to Z.';$('letter').focus();return;}move('letter',$('letter').value,$('proof').value);};
    $('challenge').onclick=()=>move('challenge');
    $('letter').oninput=()=>{$('error').textContent='';};
  }
  if(focus) ($('letter') || $('advance')).focus({preventScroll:true});
}
$('rulesBtn').onclick=()=>openDialog('Playing instructions','How to play','<ol><li>Take turns adding one English letter to the right of the shared fragment. Completing a house word of four or more letters costs the writer a penalty.</li><li>With your letter, privately seal a longer house word beginning with the new fragment. A blank or invented witness is a bluff. For example, play G and seal GHOST.</li><li>Instead of adding a letter, challenge the last writer. Their previous entry opens immediately. A matching house word costs the challenger a penalty. Blank, mismatched and out-of-index entries cost the writer a penalty.</li><li>The loser opens the next round. When one player collects GHOST, the other wins. The completed match record opens every witness.</li></ol><p>The word index is open to both players. In a two-player match, look away while the other player enters a witness.</p>');
$('wordsBtn').onclick=async()=>{
  openDialog('House dictionary','Word index','<p>Loading the house index…</p>');
  try {words=words || await request('/words');}catch(e){$('dbody').textContent=e.message;return;}
  if (!$('dialog').open || $('dtitle').textContent!=='Word index') return;
  $('dbody').innerHTML='<p>Only these '+format(words.length)+' entries count. Use the index before sealing a witness.</p><label class="field">Starts with<input id="query" type="search" placeholder="Enter a prefix" autocomplete="off"></label><p id="found"></p><div id="wordlist" tabindex="0" aria-label="Matching words"></div>';
  function search(){const list=words.filter(w=>w.startsWith($('query').value.trim().toUpperCase()));$('found').textContent=format(list.length)+' match'+(list.length===1?'':'es');$('wordlist').textContent=list.join(' · ') || 'No house words begin with this prefix.';}
  $('query').oninput=search;search();$('query').focus();
};
function record() {
  openRecord(match,false);
}
$('recordBtn').onclick=record;
$('modeBtn').onclick=()=>{openDialog('Match setup','Start a match','<p>'+(match.version?'Starting another match replaces the match on this table.':'Choose your opponent.')+'</p><button class="option" id="solo">Solo · play The Ghost</button><button class="option" id="duo">Two players · pass the device</button>');for(const mode of ['solo','duo']) $(mode).onclick=async()=>{if(pending)return;pending=true;try {match=await request('/new',{mode});covered=false;$('dialog').close();render(true);}catch(e){$('dbody').textContent=e.message;}finally{pending=false;}};};
request('/state').then(data=>{match=data;covered=match.mode==='duo' && match.version>0 && !round().result;render();}).catch(e=>{$('error').textContent=e.message;});

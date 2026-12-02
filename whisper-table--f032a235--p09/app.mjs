import {levels,guests,topics} from './levels.mjs';
import {makeReplay,simulate,verifyReplay} from './engine.mjs';
import {drawStill,portrait} from './drawing.mjs';

const $=id=>document.getElementById(id);
const storeKey='whisper-table/replay-v1';
const marks={'+':'›','-':'‹','.':'–'};
const actions={'+':'clockwise','-':'counterclockwise','.':'hold'};
const glyph=['◆','○'];
const fmtNum=n=>String(n).padStart(2,'0');
let level=levels[0],seats=level.start.slice(),beat=0,selected=null;
let instruction='';
const current=()=>makeReplay(level,seats,beat);
function apply(replay) {
  level=levels.find(l=>l.id===replay.level);
  seats=replay.seats.slice();beat=replay.beat;selected=null;instruction='';
}
function save() {
  try {localStorage.setItem(storeKey,JSON.stringify(current()));}
  catch { $('notice').textContent='Auto-save is unavailable. Download a replay to keep this table.'; }
}
try {
  const saved=localStorage.getItem(storeKey);
  if(saved)apply(verifyReplay(JSON.parse(saved),levels));
} catch { $('notice').textContent='Your last table could not be restored. The opening invitation is ready.'; }
const picker=$('level');
levels.forEach((l,i)=>{const o=new Option(fmtNum(i+1)+' · '+l.title,l.id);picker.add(o);});
picker.addEventListener('change',()=>{const l=levels.find(l=>l.id===picker.value);apply(makeReplay(l,l.start,0));update();});
function seatClick(chair) {
  if(beat!==0||chair===0)return;
  if(selected===null){selected=chair;instruction='Choose a partner for '+guests[seats[chair]]+'. '+level.directions[seats[chair]].split('').map((d,i)=>(i+1)+' '+actions[d]).join(' · ')+'.';}
  else if(selected===chair){selected=null;instruction='Selection cleared. Choose two guests to swap.';}
  else {
    const a=guests[seats[selected]],b=guests[seats[chair]];
    [seats[selected],seats[chair]]=[seats[chair],seats[selected]];
    selected=null;instruction=a+' and '+b+' traded seats.';
  }
  update();$('seats').children[chair].focus();
}
function go(to) {
  beat=to;selected=null;instruction=''; update();
}
function showSeats(frame) {
  const into=$('seats');into.replaceChildren();
  seats.forEach((person,chair)=>{
    const b=document.createElement('button');b.className='seat s'+chair;b.disabled=person===0||beat>0;
    b.setAttribute('aria-pressed',String(selected===chair));b.dataset.chair=String(chair);
    const held=topics.flatMap((name,t)=>frame.heard[person][t]===null?[]:[t]);
    const score=level.directions[person].split('');
    b.setAttribute('aria-label','Seat '+(chair+1)+', '+guests[person]+(person===0?', fixed host':'')+'. '+score.map((a,i)=>'Beat '+(i+1)+' '+actions[a]).join(', ')+'. Holds '+(held.map(t=>topics[t]).join(' and ')||'no secret'));
    const canvas=document.createElement('canvas');canvas.width=84;canvas.height=104;canvas.className='cameo';canvas.setAttribute('aria-hidden','true');portrait(canvas,person);
    b.append(canvas);
    const name=document.createElement('span');name.className='seat-name';name.textContent=guests[person];b.append(name);
    const marksEl=document.createElement('span');marksEl.className='marks';
    score.forEach((d,i)=>{const s=document.createElement('span');s.className='mark'+(beat===i+1?' active':'');s.textContent=marks[d];s.dataset.beat=i+1;s.title='Beat '+(i+1)+' · '+actions[d];marksEl.append(s);});b.append(marksEl);
    const hand=document.createElement('span');hand.className='hand';
    if(held.length) {
      for(const t of held){const s=document.createElement('span');s.className=t===0?'ruby':'pearl';s.textContent=glyph[t]+' '+topics[t]+' ';hand.append(s);}
    }else hand.textContent=person===0?'FIXED HOST':'';
    b.append(hand);
    const roles=frame.messages.flatMap(({from,to,topic})=>{
      if(from===person)return ['Send '+glyph[topic]];
      if(to===person)return ['Hear '+glyph[topic]];
      return [];
    });
    if(roles.length){const badge=document.createElement('span');badge.className='route-role';badge.textContent=roles.join(' · ');b.append(badge);}b.addEventListener('click',()=>seatClick(chair));into.append(b);
  });
}
function goalRow(icon,kind,label,detail,status,fail) {
  const li=document.createElement('li');li.className='goal';
  const sig=document.createElement('span');sig.className='topic-sigil '+kind;sig.textContent=icon;sig.setAttribute('aria-hidden','true');li.append(sig);
  const content=document.createElement('div');
  for(const [cls,string] of [['goal-label',label],['goal-desc',detail],['goal-state'+(fail?' bad':''),status]]) {
    if(string) {const span=document.createElement('span');span.className=cls;span.textContent=string;content.append(span);}
  }
  li.append(content);return li;
}
function renderGoals(frame) {
  const {who:avoid,topic:secret}=level.forbid;
  $('summary').textContent=level.goals.map(({who,by},t)=>topics[t]+' → '+guests[who]+' ≤ '+by).concat(topics[secret]+' avoids '+guests[avoid]).join('   /   ');
  const ol=$('goals');ol.replaceChildren();
  level.goals.forEach(({who,by},t)=>{
    const first=frame.heard[who][t];
    const fail=(first!==null&&first>by)||(first===null&&beat>=by);
    const status=first!==null?(fail?'Late · beat ':'Delivered · beat ')+first:fail?'Missed deadline':beat?'In play':'';
    ol.append(goalRow(glyph[t],t?'p':'',topics[t]+' to '+guests[who], 'From '+guests[level.sources[t]]+' · by beat '+by,status,fail));
  });
  const {who,topic}=level.forbid,leak=frame.heard[who][topic];
  const status=leak!==null?'Leaked · beat '+leak:beat===3?'Kept secret':beat?'Still safe':'';
  ol.append(goalRow('⊘','s','Keep '+guests[who]+' unaware','Must never hear '+topics[topic],status,leak!==null));
}
function renderTrail(frame,result) {
  const box=$('trail');box.replaceChildren();
  if(beat===3) {const p=document.createElement('p');p.className='result'+(result.verdict.win?'':' bad');p.textContent=result.verdict.win?'Invitation fulfilled.':'Conditions unmet.';box.append(p);}
  if(!frame.messages.length) {const p=document.createElement('p');p.className='trail-empty';p.textContent=beat?'Nobody passed a secret this beat.':'Start the whispers to see each handoff.';box.append(p);}
  for(const {topic,from,to,fresh} of frame.messages) {
    const row=document.createElement('div');row.className='trail-line';
    const token=document.createElement('b');token.className=topic?'pearl':'ruby';token.textContent=glyph[topic]+' '+topics[topic];
    row.append(token,document.createTextNode(guests[from]+' → '+guests[to]+(fresh?'':' · already heard')));box.append(row);
  }
}
function render(){
  picker.value=level.id;$('title').textContent=level.title;
  const result=simulate(level,seats),frame=result.frames[beat];
  $('table-status').textContent=beat?'Beat '+beat+' of 3':'Before the toast';
  $('instruction').textContent=beat?'Review a beat, or edit the seats to retry.':instruction||'Choose two guests to swap seats.';
  $('advance').textContent=['Start whispers →','Play beat 2 →','Play beat 3 →','Edit seats ↺'][beat];
  $('beat-count').textContent=beat?'Beat '+fmtNum(beat):'Unplayed';
  showSeats(frame);renderGoals(frame);renderTrail(frame,result);
  for(const [i,b] of [...document.querySelectorAll('.beats button')].entries()){
    if(beat===i)b.setAttribute('aria-current','step');else b.removeAttribute('aria-current');
  }
}
function update(){render();save();}
['Setup','1','2','3'].forEach((label,i)=>{
  const b=document.createElement('button');b.textContent=label;b.setAttribute('aria-label',i?'View beat '+i:'Edit seating');b.addEventListener('click',()=>go(i));document.querySelector('.beats').append(b);
});
$('advance').addEventListener('click',()=>go((beat+1)%4));
$('restart').addEventListener('click',()=>{apply(makeReplay(level,level.start,0));instruction='Opening seats restored.';update();});
$('help').addEventListener('click',()=>$('rules').showModal());
$('files').addEventListener('click',()=>{$('file-status').textContent='';$('replays').showModal();});
$('export').addEventListener('click',()=>{
  const blob=new Blob([JSON.stringify(current(),null,2)+'\n'],{type:'application/json'});
  const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download='whisper-'+level.id+'-beat-'+beat+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1500);
  $('file-status').textContent='Replay prepared for download.';
});
$('import').addEventListener('change',async event=>{
  const field=event.target,file=field.files[0];if(!file)return;
  try {
    if(file.size>16384)throw Error('Replay files must be under 16 KiB.');
    const obj=verifyReplay(JSON.parse(await file.text()),levels);
    apply(obj);update();$('replays').close();
    $('notice').textContent='Opened '+level.title+' at '+(beat?'beat '+beat:'setup')+'.';
  }catch(err){$('file-status').textContent='Could not open replay. '+(err instanceof SyntaxError?'Invalid JSON.':err.message);}
  field.value='';
});
drawStill($('still'));render();

'use strict';
const el=id=>document.getElementById(id), model=Imprint;
const stages=[
  {title:'学徒校样',task:'先记录台上的冲突牌对。若候选仍多，再找一组冲突，看看哪张牌反复出现。',required:1},
  {title:'双证复核',task:'自行找出并记录两组不同的冲突牌对，然后提出修复。',required:2},
  {title:'全藏终审',task:'十三张牌中，分别记录一组无共有印和一组双共有印的证据。',required:2}
];
const key='one-common-mark.4877.v1', num=i=>String(i+1).padStart(2,'0');
let puzzle, notes, left, right, attempts, solved, openRepair, deduction;
const pairKey=(a,b)=>[Math.min(a,b),Math.max(a,b)].join('-');
const marksText=ids=>ids.map(x=>stamps[x][0]).join('、');
function describe(ids){
  if(!ids.length) return '无共有印';
  const cardinal=['','单印吻合','双印冲突','三印冲突','四印冲突'];
  return (cardinal[ids.length] || ids.length+' 印冲突')+' · '+marksText(ids);
}
function save(){
  try{localStorage.setItem(key,JSON.stringify({seed:puzzle.seed,level:puzzle.level,notes,left,right,attempts,solved,openRepair,historyOpen:el('reason-history').open,movesOpen:el('reason-moves').open}));}catch{}
}
function start(seed,level=0,saved={}){
  puzzle=model.make(seed,level);
  const valid=puzzle.pairs;
  const opening=level===0 ? valid.find(p=>p.marks.length!==1) : valid.find(p=>p.marks.length===1);
  [left,right]=[opening.a,opening.b];
  if (Number.isInteger(saved.left)&&Number.isInteger(saved.right)&&saved.left!==saved.right&&puzzle.cards[saved.left]&&puzzle.cards[saved.right]) [left,right]=[saved.left,saved.right];
  notes=Array.isArray(saved.notes)?[...new Set(saved.notes)].filter(k=>valid.some(p=>pairKey(p.a,p.b)===k)):[];
  attempts=Number.isSafeInteger(saved.attempts)&&saved.attempts>=0?saved.attempts:0;
  solved=null;
  if(saved.solved){
    const sol=model.solutions(puzzle.cards,puzzle.alphabet)[0];
    if(['card','out','into'].every(k=>sol[k]===saved.solved[k])) solved=sol;
  }
  openRepair=!!saved.openRepair && eligible() && !solved;
  el('verdict').textContent='';el('notice').textContent='';el('seed').value=puzzle.seed;el('seedbox').open=false;
  deduction=model.deductions(puzzle.cards,puzzle.alphabet,witnesses());
  el('reason-history').open=!!saved.historyOpen && !!notes.length;
  el('reason-moves').open=!!saved.movesOpen && !!notes.length;
  render();renderForm();save();
}
function witnesses(){return notes.map(k=>puzzle.pairs.find(p=>pairKey(p.a,p.b)===k));}
function eligible(){
  const c=witnesses().filter(p=>p.marks.length!==1);
  return puzzle.level===2 ? c.some(p=>p.marks.length===0)&&c.some(p=>p.marks.length===2) : c.length>=stages[puzzle.level].required;
}
function selectOptions(values,label,selected){
  return values.map(v=>'<option value="'+v+'"'+(v===selected?' selected':'')+'>'+label(v)+'</option>').join('');
}
function compareAt(slot,value){
  if(slot==='left'){if(value===right) right=left;left=value;}
  else{if(value===left) left=right;right=value;}
  render();save();
}
function moveText(move){
  return num(move.card)+' 号牌「'+stamps[move.out][0]+'」换为「'+stamps[move.into][0]+'」';
}
function reasonText(step){
  const prefix=num(step.a)+' × '+num(step.b)+' 将 '+step.before+' 种候选筛至 '+step.after+' 种。';
  if (!step.example) return prefix+'此前的候选都能使这对牌恰好共有一印。';
  const {move,marks}=step.example;
  const outcome=marks.length?'共有 '+marks.length+' 印（'+marksText(marks)+'）':'没有共有印';
  const suspect=step.possibleCards.length===1?'这些记录共同指向 '+num(step.possibleCards[0])+' 号牌。':'';
  return prefix+suspect+'例如，若将 '+moveText(move)+'，这对牌'+outcome+'，故排除该替换。';
}
function renderReasoning(){
  const steps=deduction.steps;
  el('reasoning').hidden=!steps.length;
  if(!steps.length)return;
  el('step-number').textContent='已记录 '+steps.length+' 组';
  el('reason-current').textContent=reasonText(steps.at(-1));
  el('reason-steps').innerHTML=steps.map(s=>'<li>'+reasonText(s)+'</li>').join('');
  const remaining=deduction.remaining;
  el('reason-moves').hidden=remaining.length>12;
  el('moves-title').textContent='查看剩余 '+remaining.length+' 种具体替换';
  el('moves-list').innerHTML=remaining.length<=12?remaining.map(m=>'<li>'+moveText(m)+'</li>').join(''):'';
}
function render(){
  const level=puzzle.level, stage=stages[level], cards=solved?model.replace(puzzle.cards,solved,puzzle.alphabet):puzzle.cards;
  const numbers=cards.map((_,i)=>i);
  el('folio').textContent='案卷 '+num(level)+' / 03　·　'+stage.title;
  el('decksize').textContent=cards.length+' 张牌 / 每牌 '+cards[0].length+' 印';
  el('goal').textContent=solved?'已校正。手记保留修复前的见证。':stage.task;
  el('bench-title').textContent=solved?'修复后检视台':'双牌检视台';
  el('compare').innerHTML=[['left',left,'左牌'],['right',right,'右牌']].map(([slot,i,lab])=>
    '<div class="station"><label>'+lab+'<select id="'+slot+'">'+selectOptions(numbers,j=>'印牌 '+num(j),i)+'</select></label><div class="sheet"><span class="specno">'+num(i)+'</span><div class="prints '+(cards[i].length===3?'three':'')+'">'+cards[i].map(stamp).join('')+'</div><span class="sig">藏印</span></div></div>').join('');
  for(const slot of ['left','right']) el(slot).onchange=e=>{compareAt(slot,Number(e.target.value));el(slot).focus();};
  const common=model.intersection(cards[left],cards[right]);
  el('comparison').textContent=describe(common);
  const observed=notes.includes(pairKey(left,right));
  el('record').disabled=observed||!!solved;el('record').textContent=solved?'已校正':observed?'此牌对已记录':'记录此牌对';
  const observedPairs=witnesses();
  el('notes').innerHTML=notes.length?observedPairs.slice().reverse().map(p=>'<div class="note"><b>'+num(p.a)+' × '+num(p.b)+'</b><span>'+describe(p.marks)+'</span></div>').join(''):'<p class="empty">尚无记录。先查看左、右两张牌。</p>';
  renderReasoning();
  const count=deduction.remaining.length;
  el('candidates').textContent=solved?'整副验印通过 · 本关已归档':notes.length?'据手记尚有 '+count+' 种单格修复'+(count===1?'。':'，可继续查证。'):'记录后显示尚存的修复候选数。';
  el('repair-open').disabled=!eligible()||!!solved;
  el('repair-open').textContent=solved?'已完成修复':eligible()?'提出修复':'提出修复（待取证）';
  el('deck').innerHTML=cards.map((line,i)=>{
    const slot=i===left?'左':i===right?'右':'';
    return '<button class="tile" data-card="'+i+'" data-slot="'+slot+'" aria-label="将印牌 '+num(i)+' 放入右位，'+marksText(line)+'"><strong>'+num(i)+'</strong> '+slot+'<span>'+marksText(line)+'</span></button>';
  }).join('');
  el('repair').hidden=!openRepair||!!solved;el('finish').hidden=!solved;
  if(solved){
    el('finish').innerHTML='<p class="overline">验印报告 / VERIFIED</p><h2>'+(level===2?'三案全部修复':'此案修复通过')+'</h2><p>印牌 '+num(solved.card)+'：取下「'+stamps[solved.out][0]+'」，补上「'+stamps[solved.into][0]+'」。全部 '+puzzle.pairs.length+' 组牌对均恰有一个共有印。记录 '+notes.length+' 组，送验 '+attempts+' 次。</p><button id="next" class="ink">'+(level===2?'随机开启新三案':'继续下一关')+'</button><button id="report">下载验印报告</button><button id="replay">重玩本关</button>';
    el('next').onclick=()=>{if(level<2) start(puzzle.seed,level+1);else start(randomSeed());window.scrollTo(0,0);el('left').focus({preventScroll:true});};
    el('report').onclick=download;
    el('replay').onclick=()=>{start(puzzle.seed,level);window.scrollTo(0,0);el('left').focus({preventScroll:true});};
  }
}
function renderForm(){
  el('rcard').innerHTML=selectOptions(puzzle.cards.map((_,i)=>i),i=>'印牌 '+num(i),left);
  renderMarks();
}
function renderMarks(){
  const line=puzzle.cards[Number(el('rcard').value)];
  el('out').innerHTML=selectOptions(line,k=>stamps[k][0]);
  el('into').innerHTML=selectOptions(puzzle.alphabet.filter(k=>!line.includes(k)),k=>stamps[k][0]);
}
function randomSeed(){return '印-'+Math.random().toString(36).slice(2,9);}
function download(){
  const corrected=model.replace(puzzle.cards,solved,puzzle.alphabet);
  const data={format:'one-common-mark/1',seed:puzzle.seed,level:puzzle.level+1,alphabet:stamps.map(x=>x[0]),before:puzzle.cards,repair:solved,after:corrected,observations:witnesses(),deductions:deduction.steps,verifiedPairs:model.inspect(corrected),indexBase:0};
  const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
  const a=document.createElement('a');a.href=url;a.download='验印报告-'+(puzzle.level+1)+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
el('record').onclick=()=>{
  const k=pairKey(left,right);
  if(solved||notes.includes(k))return;
  notes.push(k);
  deduction=model.deductions(puzzle.cards,puzzle.alphabet,witnesses());
  render();save();
  el('notice').textContent='已记录。'+reasonText(deduction.steps.at(-1));
  (eligible()?el('repair-open'):el('right')).focus({preventScroll:true});
};
for(const id of ['reason-history','reason-moves']) el(id).ontoggle=()=>{if(puzzle)save();};
el('deck').onclick=e=>{const tile=e.target.closest('[data-card]');if(tile){const i=Number(tile.dataset.card);compareAt('right',i);el('right').focus();}};
el('repair-open').onclick=()=>{if(eligible()&&!solved){openRepair=true;render();save();el('repair').focus();}};
el('rcard').onchange=renderMarks;
el('repairform').onsubmit=e=>{
  e.preventDefault();if(!openRepair||solved||!eligible())return;
  const move={card:Number(el('rcard').value),out:Number(el('out').value),into:Number(el('into').value)};
  const updated=model.replace(puzzle.cards,move,puzzle.alphabet),all=model.inspect(updated),bad=all.filter(p=>p.marks.length!==1);
  attempts++;
  if(bad.length){
    const p=bad[0];
    el('verdict').innerHTML='<p class="error" role="status">尚有 '+bad.length+' 组冲突。此次试印中，'+num(p.a)+' × '+num(p.b)+'：'+describe(p.marks)+'。原牌组已保留。</p>';
  }else{solved=move;openRepair=false;render();el('finish').focus();}
  save();
};
el('seedform').onsubmit=e=>{e.preventDefault();try{start(el('seed').value);}catch(err){el('seed').setCustomValidity(err.message);el('seed').reportValidity();}};
el('seed').oninput=()=>el('seed').setCustomValidity('');
el('random').onclick=()=>{el('seed').setCustomValidity('');start(randomSeed());};
try{
  const s=JSON.parse(localStorage.getItem(key)||'null');
  if(s)start(s.seed,s.level,s);else start('潮汐-27');
}catch{start('潮汐-27');}

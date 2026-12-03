import {pairName,roundNotes} from './archive.mjs';
import {motif,numerals,serial,voices} from './core.mjs';

export function practiceCards(r,random=Math.random){
  if(!r.guess || !r.errors.length)return [];
  const types=new Map();
  for(const pair of r.errors){
    const ids=pair.map(i=>r.truth[i]).sort((a,b)=>a-b);
    const key=ids.join(',');
    if(!types.has(key))types.set(key,{ids,pair,count:0});
    types.get(key).count++;
  }
  const ranked=[...types.values()].sort((a,b)=>b.count-a.count).slice(0,3);
  const cards=[];
  for(const {ids,pair} of ranked){
    const [a,b]=ids;
    const contrast=b!==a?b:(r.truth.find(v=>v!==a)??(a+1)%5);
    const same=a===b || random()<.5?a:contrast;
    cards.push({tones:random()<.5?[a,contrast]:[contrast,a],pair}, {tones:[same,same],pair});
  }
  for(let i=cards.length-1;i>0;i--){const j=Math.floor(random()*(i+1));[cards[i],cards[j]]=[cards[j],cards[i]]}
  return cards;
}
export function installReader({readyAudio,playTone}){
  const dialog=document.querySelector('#reader');
  const get=s=>dialog.querySelector(s);
  let rows=[],selected=0,token=0,currentSource,mirror=false;
  let deck=[],turn=0,retry=[],mistakes=0;
  function stop(){
    ++token;
    if(currentSource){try{currentSource.stop()}catch{}currentSource=null}
    get('.readerCue').textContent='';
    get('.stop').disabled=true;
  }
  async function audition(tones,complete=()=>{}){
    stop();
    const ticket=token;get('.stop').disabled=false;
    if(!mirror){
      try{await readyAudio()}catch{
        if(token===ticket){stop();get('.readerCue').textContent='音频未启动，可切换无声节奏后重听。'}
        return;
      }
    }
    for(let i=0;i<tones.length;i++){
      if(ticket!==token)return;
      const id=tones[i];
      get('.readerCue').textContent='第'+numerals[i]+'声'+(mirror?'　'+voices[id].shape+'　'+'●'.repeat(voices[id].pulses):'　播放中');
      if(!mirror)currentSource=playTone(id);
      await new Promise(r=>setTimeout(r,990));
      if(ticket!==token)return;
      currentSource=null;
      if(i+1<tones.length)await new Promise(r=>setTimeout(r,160));
    }
    if(ticket===token){get('.readerCue').textContent='听毕';get('.stop').disabled=true;complete()}
  }
  function examine(){
    stop();deck=[];turn=0;retry=[];mistakes=0;
    const r=rows[selected];
    get('.studyTitle').textContent='第'+numerals[selected]+'札 · 纹 '+String(serial(r.truth)).padStart(2,'0');
    get('.roundTabs').querySelectorAll('button').forEach((b,i)=>b.setAttribute('aria-pressed',i===selected));
    get('.studyContent').innerHTML='<div class="studyRecord">'+motif(r.truth)+'<div>'+roundNotes(r).map(line=>'<p>'+line+'</p>').join('')+'</div></div><div class="studyActions"><button class="submit listenOriginal">回听原札五声</button>'+(r.errors?.length?'<button class="minor train">练习易混音色</button>':'')+'</div><p class="compact">'+(!r.guess?'旧折帖可按原顺序回听五声。':r.errors.length?'复习先取错对最多的音色组合，每组有同音和异音两种试题。':'这札十对全合。')+'</p>';
    get('.listenOriginal').onclick=()=>audition(r.truth);
    if(get('.train'))get('.train').onclick=()=>{deck=practiceCards(r);challenge()};
  }
  function challenge(){
    stop();
    if(turn===deck.length){
      get('.studyContent').innerHTML='<h3>这一组复习已完成</h3><p>完成 '+deck.length+' 题，首次答对 '+(deck.length-mistakes)+' 题。</p>'+(retry.length?'<button class="submit repeatMisses">再练刚才的错题</button>':'')+' <button class="minor returnRecord">回到原札</button>';
      if(get('.repeatMisses'))get('.repeatMisses').onclick=()=>{deck=retry.slice();turn=0;retry=[];mistakes=0;challenge()};
      get('.returnRecord').onclick=examine;
      return;
    }
    const card=deck[turn],tones=card.tones,answer=tones[0]===tones[1];
    get('.studyContent').innerHTML='<h3>听辨复习　'+(turn+1)+' / '+deck.length+'</h3><p>听两声，判断它们是否同音色。</p><button class="submit listenTest">试听两声</button><div class="verdict"><button disabled>同音色</button><button disabled>不同音色</button></div><p class="studyFeedback" role="status"></p><button hidden class="minor advance">下一题 →</button>';
    const choices=[...get('.verdict').querySelectorAll('button')];
    let responded=false;
    get('.listenTest').onclick=()=>audition(tones,()=>{if(!responded)choices.forEach(b=>b.disabled=false)});
    choices.forEach((button,i)=>button.onclick=()=>{
      if(responded)return;
      responded=true;stop();choices.forEach(b=>b.disabled=true);
      const right=(i===0)===answer;
      if(!right){mistakes++;retry.push(card)}
      get('.studyFeedback').textContent=(right?'答对。':'这对再记一次。')+'两声分别为'+tones.map(id=>voices[id].name).join('、')+'。选自原札第 '+pairName(card.pair)+' 声的混淆练习。';
      get('.advance').hidden=false;get('.advance').textContent=turn+1===deck.length?'看复习结果 →':'下一题 →';
    });
    get('.advance').onclick=()=>{turn++;challenge()};
  }
  get('.closeReader').onclick=()=>dialog.close();
  get('.stop').onclick=stop;
  get('.studyMode').onclick=()=>{stop();mirror=!mirror;get('.studyMode').textContent=mirror?'切换有声':'切换无声';get('.studyMode').setAttribute('aria-pressed',mirror)};
  dialog.addEventListener('close',stop);
  document.addEventListener('visibilitychange',()=>{if(document.hidden && dialog.open)stop()});
  return (item,silent)=>{
    rows=item.rounds;selected=0;mirror=silent;
    get('.studyMode').textContent=mirror?'切换有声':'切换无声';
    get('.studyMode').setAttribute('aria-pressed',mirror);
    get('.roundTabs').innerHTML=numerals.slice(0,3).map((n,i)=>'<button aria-pressed="'+(i===selected)+'">第'+n+'札</button>').join('');
    get('.roundTabs').querySelectorAll('button').forEach((b,i)=>b.onclick=()=>{selected=i;examine()});
    dialog.showModal();examine();
  };
}

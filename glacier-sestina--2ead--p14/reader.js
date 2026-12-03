'use strict';
const {words,titles,pairs,chapter,fromCode,routeCode,script} = Poem;
const holder=document.querySelector('#reader');
const key='glacier-sestina.reading.v1';
const numerals=['一','二','三','四','五','六'];
const fresh=()=>({page:0,choices:[]});
let preview=null,note='',mode='read',alternate=[],filter='全词',only=false,lineAt=0,role='河流';
function restore(){
  try{
    const raw=localStorage.getItem(key);
    if(!raw)return fresh();
    const s=JSON.parse(raw);
    if(!s || !Array.isArray(s.choices) || s.choices.length>3 ||
       s.choices.some((w,i)=>!pairs[i].words.includes(w)) ||
       !Number.isInteger(s.page) || s.page<0 || s.page>Math.min(6,s.choices.length*2))throw Error();
    return {page:s.page,choices:s.choices};
  }catch{note='此页将重新起读。';return fresh();}
}
let book=restore();
function save(){
  try{localStorage.setItem(key,JSON.stringify(book));}
  catch{note='浏览器未能保存进度。读到尾声后仍可下载全诗。';}
}
function button(label,act,primary=false,attrs=''){
  return '<button type="button" class="'+(primary?'primary':'btn')+'" data-act="'+act+'" '+attrs+'>'+label+'</button>';
}
function eyebrow(i){return i===6?'三行尾声':'第'+numerals[i]+'节';}
function rail(i){return '<div class="topline"><div class="rail" aria-hidden="true">'+titles.map((_,j)=>'<i class="'+(i>=j?'done':'')+'"></i>').join('')+'</div><span class="position">'+String(i+1).padStart(2,'0')+' / 07</span></div>';}
function title(kicker,text){return '<p class="section-no">'+kicker+'</p><h2 tabindex="-1">'+text+'</h2>';}
function voice(it){return '<span class="voice '+(it.voice==='河流'?'river':it.voice==='合声'?'chorus':'')+'">'+it.voice+'</span>';}
function memory(){
  if(!book.choices.length)return '';
  return '<details class="inknote"><summary>已递出的词 · '+book.choices.join('、')+'</summary>'+
    book.choices.map((w,i)=>'<p>第'+numerals[i*2]+'节　'+w+' → '+pairs[i].effects[pairs[i].words.indexOf(w)]+'</p>').join('')+'</details>';
}
function verses(i,active){
  return '<ol class="verse">'+chapter(i,book.choices).map(it=>{
    const pick=active && active.words.includes(it.word);
    const tail=pick?'<button type="button" class="term" data-act="preview" data-pos="line" data-word="'+it.word+'" aria-pressed="'+((preview??book.choices[i/2])===it.word)+'" aria-label="试选'+it.word+'">'+it.word+'</button>':'<span class="endword">'+it.word+'</span>';
    return '<li>'+voice(it)+'<span class="verse-text">'+it.text.slice(0,-1)+tail+'</span></li>';
  }).join('')+'</ol>';
}
function read(){
  const i=book.page, branch=i<6 && i%2===0?pairs[i/2]:null;
  const desc=i===0?'读完六行，从「碗」和「槽」中递出一词。行末可试选。':i===6?'河水走完了这段路。听冰川和河流一起收声。':branch?'读完六行，在节末递出「'+branch.words.join('」或「')+'」。行末可试选。':'放走的词在下游开口，留下的词还在山上。';
  let html=rail(i)+title(eyebrow(i),titles[i])+'<p class="deck">'+desc+'</p>'+verses(i,branch);
  if(branch){
    const selected=preview??book.choices[i/2];
    html+='<fieldset class="decision"><legend>'+branch.question+'</legend><div class="pick-row">'+
      branch.words.map(w=>'<button class="choice" type="button" data-act="preview" data-pos="foot" data-word="'+w+'" aria-label="节末试选'+w+'" aria-pressed="'+(selected===w)+'">'+w+'</button>').join('')+
      button('确认递词 →','commit',true,selected?'':'disabled')+'</div><p class="hint" role="status">'+
      (selected?'暂选「'+selected+'」，确认前可换词。':'选好一个词，再确认翻节。')+'</p></fieldset>';
  }
  if(i===6){
    html+='<div class="track">'+book.choices.map((w,j)=>'<p>'+w+'　'+pairs[j].effects[pairs[j].words.indexOf(w)]+'</p>').join('')+'</div><div class="actions">'+
      button('逐行对照','compare',true)+button('从头演读','perform')+button('双人分角谱','score')+button('下载全诗','export')+button('打印诗稿','print')+'</div>';
  }
  html+='<div class="nav">'+(i?button('← 上一节','prev'):'<span></span>')+
    (i<6 && !branch?button(i===5?'读尾声 →':'下一节 →','next',true):i===6?button('另起一条水路','restart'):'')+'</div>'+memory();
  return html;
}
function comparison(){
  const base=book.choices;
  const labels=['取水','认路','纪念'];
  let count=0,sections='';
  for(let i=0;i<7;i++){
    const left=chapter(i,base),right=chapter(i,alternate),rows=[];
    left.forEach((line,j)=>{
      const other=right[j],changed=line.text!==other.text || line.voice!==other.voice;
      if(only&&!changed)return;
      if(filter!=='全词' && (i!==6?line.word!==filter:!line.text.includes(filter)&&!other.text.includes(filter)))return;
      count++;
      rows.push('<div class="rowdiff '+(changed?'':'same')+'"><span class="legend">'+eyebrow(i)+' · 第'+(j+1)+'行</span><p><small>原路 · '+line.voice+'</small>'+line.text+'</p>'+
        (changed?'<p><small>改路 · '+other.voice+'</small>'+other.text+'</p>':'<span class="legend">两路同句</span>')+'</div>');
    });
    if(rows.length)sections+='<section><h3>'+titles[i]+'</h3>'+rows.join('')+'</section>';
  }
  return title('两条水路','逐行对照')+'<p class="deck">原路 '+base.join(' → ')+'。改动下面任何一笔，就能看两个词怎样交接。</p>'+
    '<div class="compare-form">'+pairs.map((p,i)=>'<label>'+labels[i]+'<select data-pair="'+i+'">'+p.words.map(w=>'<option '+(alternate[i]===w?'selected':'')+'>'+w+'</option>').join('')+'</select></label>').join('')+
    '<label>看哪个词<select id="word">'+['全词',...words].map(w=>'<option '+(filter===w?'selected':'')+'>'+w+'</option>').join('')+'</select></label></div>'+
    '<p><label><input type="checkbox" id="changes" '+(only?'checked':'')+'> 只读变化的行</label></p><div class="actions">'+button('回到尾声','home')+'</div><p class="legend" role="status">显示 '+count+' 行</p>'+sections;
}
function scoreRow(line){
  return '<div class="score-row '+(line.speak?'speak':'listen')+'"><span class="seq">'+String(line.no).padStart(2,'0')+'</span><span class="mark">'+line.mark+'</span><span>'+(line.cue?'<small class="cue">'+line.cue+'</small> ':'')+line.body+'</span></div>';
}
function scoreGroups(lines){
  return titles.map((name,i)=>{
    const rows=lines.filter(l=>l.stanza===i);
    return rows.length?'<section class="score-group"><h3>'+eyebrow(i)+' · '+name+'</h3>'+rows.map(scoreRow).join('')+'</section>':'';
  }).join('');
}
function scoreSheet(){
  return title('两人排演','双人分角谱')+
    '<p class="deck">各持一份谱。候读时听另一人收在哪个词；见“接”便开口。尾声三行两人同读。</p>'+
    '<div class="actions"><label>我的角色　<select id="part">'+['冰川','河流'].map(v=>'<option '+(role===v?'selected':'')+'>'+v+'</option>').join('')+'</select></label>'+
    button('打印两份分角谱','print-score',true)+button('回到尾声','home')+'</div>'+
    '<p class="legend">水路 '+routeCode(book.choices)+' · '+book.choices.join(' → ')+'</p>'+scoreGroups(Poem.score(book.choices,role));
}
function scorePrint(){
  const parts=['冰川','河流'].flatMap(part=>{
    const lines=Poem.score(book.choices,part);
    return [lines.slice(0,18),lines.slice(18)].map((half,i)=>
      '<div class="score-sheet"><header><span>冰川只借六个词 · 水路 '+routeCode(book.choices)+'</span><b>'+part+'分角谱　'+(i+1)+' / 2</b></header>'+
      '<p>朗读自己的诗句。候读时听行末词，尾声两人同读。　'+book.choices.join(' → ')+'</p>'+scoreGroups(half)+'</div>');
  });
  document.querySelector('#print').innerHTML=parts.join('');
}
function performance(){
  const i=Math.min(Math.floor(lineAt/6),6),row=chapter(i,book.choices)[lineAt-i*6];
  return title('逐句演读 · '+(lineAt+1)+' / 39',titles[i])+'<div class="performance">'+voice(row)+'<p>'+row.text+'</p></div><div class="nav">'+button('← 上一句','line-prev',false,lineAt===0?'disabled':'')+
    (lineAt<38?button('下一句 →','line-next',true):button('收声 · 回到尾声','home',true))+'</div><div class="actions">'+button('退出演读','home')+'</div>';
}
function render(move=false){
  holder.innerHTML=(mode==='compare'?comparison():mode==='perform'?performance():mode==='score'?scoreSheet():read())+(note?'<p class="live" role="status">'+note+'</p>':'');
  if(move)holder.querySelector('h2').focus({preventScroll:true});
  if(move && matchMedia('(max-width:840px)').matches)holder.scrollIntoView({block:'start'});
}
function layoutPrint(){
  if(mode==='score'){scorePrint();return;}
  const last=book.choices.length===3?6:Math.min(5,book.choices.length*2);
  document.querySelector('#print').innerHTML='<h1>冰川只借六个词</h1><p>递词　'+book.choices.join(' → ')+'</p>'+titles.slice(0,last+1).map((t,i)=>'<article><h2>'+eyebrow(i)+' · '+t+'</h2>'+chapter(i,book.choices).map(l=>'<p>〔'+l.voice+'〕'+l.text+'</p>').join('')+'</article>').join('');
}
function download(){
  const url=URL.createObjectURL(new Blob([script(book.choices)],{type:'text/plain;charset=utf-8'}));
  const link=document.createElement('a');link.href=url;link.download='冰川只借六个词-'+routeCode(book.choices)+'.txt';link.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}
holder.addEventListener('click',e=>{
  const b=e.target.closest('button[data-act]');if(!b || b.disabled)return;
  const act=b.dataset.act;
  if(act==='print' || act==='print-score'){layoutPrint();window.print();return;}
  if(act==='export'){download();return;}
  if(act==='preview'){
    preview=b.dataset.word;
    const pos=b.dataset.pos;
    render();
    holder.querySelector('[data-pos="'+pos+'"][data-word="'+preview+'"]').focus({preventScroll:true});
    return;
  }
  if(act==='commit'){
    const j=book.page/2,w=preview??book.choices[j];
    if(!Number.isInteger(j)||!pairs[j]?.words.includes(w))return;
    if(book.choices[j]!==w)book.choices=book.choices.slice(0,j).concat(w);
    book.page++;
  }else if(act==='prev')book.page--;
  else if(act==='next')book.page++;
  else if(act==='compare'){mode='compare';alternate=book.choices.slice();alternate[0]=pairs[0].words.find(w=>w!==alternate[0]);filter='全词';only=false;}
  else if(act==='score'){mode='score';role='河流';}
  else if(act==='perform'){mode='perform';lineAt=0;}
  else if(act==='line-next')lineAt++;
  else if(act==='line-prev')lineAt--;
  else if(act==='home')mode='read';
  else if(act==='restart'){book=fresh();mode='read';}
  preview=null;save();render(true);
});
holder.addEventListener('change',e=>{
  const el=e.target;
  if(el.matches('[data-pair]'))alternate[Number(el.dataset.pair)]=el.value;
  else if(el.id==='part')role=el.value;
  else if(el.id==='word')filter=el.value;
  else if(el.id==='changes')only=el.checked;
  else return;
  const selector=el.id?'#'+el.id:'[data-pair="'+el.dataset.pair+'"]';
  render();holder.querySelector(selector).focus({preventScroll:true});
});
window.addEventListener('beforeprint',layoutPrint);
document.querySelector('#about').onclick=()=>document.querySelector('#info').showModal();
document.querySelector('#close').onclick=()=>document.querySelector('#info').close();
render();

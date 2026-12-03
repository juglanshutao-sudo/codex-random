'use strict';
const $=id=>document.getElementById(id);
const e=PostEngine, key='switchback-post.1.';
const keymap='qweasdzxc', symbols=['↖','↑','↗','←','•','→','↙','↓','↘'];
let c,actions=[],frames=[],review=null,cursor=0,best=null,storageOK=true,pending=null,practice=null;
function read(k){try{return localStorage.getItem(key+k);}catch{storageOK=false;return null;}}
function write(k,v){try{localStorage.setItem(key+k,v);}catch{storageOK=false;}}
function storeGame(){write(c.id,JSON.stringify({actions,best}));}
function positionText(p){return '('+p.join(', ')+')';}
function selectCourse(id){
  c=courses.find(x=>x.id===id)||courses[0];actions=[];best=null;review=null;pending=null;practice=null;
  try{
    const data=JSON.parse(read(c.id)||'null');
    if(data){const loaded=e.replay(c,data.actions);actions=data.actions;frames=loaded;best=Number.isSafeInteger(data.best)&&data.best>0?data.best:null;}
  }catch{actions=[];best=null;}
  frames=e.replay(c,actions);$('course').value=c.id;write('active',c.id);
  $('points').value=c.start.join(',')+'\n';$('inputMsg').textContent='';render();
}
function markBest(){if(frames.at(-1).status==='won')best=best===null?actions.length:Math.min(best,actions.length);}
function advance(a){
  const active=practice||{frames,actions};
  if(review||active.frames.at(-1).status!=='running')return;
  pending=null;
  active.frames.push(e.step(c,active.frames.at(-1),a));active.actions.push(a);
  if(!practice){markBest();storeGame();}
  render();
}
function activeFrames(){return review?review.frames.slice(0,cursor+1):practice?.frames||frames;}
function beginPractice(source,at){
  if(source.frames[at].status!=='running')return;
  pending=null;review=null;
  practice={source,at,actions:source.actions.slice(0,at),frames:source.frames.slice(0,at+1)};
  render();
}
function draw(a=pending){
  const shown=activeFrames(),last=shown.at(-1);
  const future=a&&last.status==='running'&&!review?last.p.map((v,k)=>v+last.v[k]+a[k]):null;
  $('board').innerHTML=PostMap.chart(c,shown,'play',future);
}
function render(){
  const shown=activeFrames(),f=shown.at(-1),n=shown.length-1,total=c.gates.length;
  $('region').textContent=c.code+'  /  '+c.region.toUpperCase()+'  ·  '+c.level;
  $('name').textContent=c.name;$('note').textContent=c.note;
  $('count').textContent=n;$('velocity').textContent=positionText(f.v);
  $('progress').textContent=f.gate+' / '+total;
  $('position').textContent=(f.status==='crash'?'尝试落点 ':'格点 ')+positionText(f.p);
  const event=f.events?.length?f.events.join(' · ')+'。':'';
  const target=f.gate===total-1?'终点 F':(f.gate+1)+' 号邮门';
  let status=f.status==='crash'?'越界，挑战结束。可复盘或重新发车。':f.status==='won'?'已投递！共 '+n+' 笔，最短 '+optimal[c.id].length+' 笔。':event+'下一站：'+target+'。';
  if(practice&&f.status==='crash')status='练习越界，可从分岔点重试。';
  $('message').textContent=(review?review.title+' · ':practice?'练习 · ':'')+status;$('message').dataset.kind=f.status;
  $('record').textContent='最短 '+optimal[c.id].length+' 笔　个人最佳 '+(best===null?'—':best+' 笔')+(storageOK?'':'　浏览器存储不可用');
  for(const btn of $('pad').children)btn.disabled=Boolean(review)||f.status!=='running';
  document.querySelector('.scrub').hidden=!review;$('prev').disabled=!review||cursor===0;
  $('next').disabled=!review||cursor===review.frames.length-1;
  $('scrubmark').textContent=review?cursor+' / '+(review.frames.length-1)+' 笔':'';
  $('practice').hidden=!practice;
  $('fork').disabled=!review||f.status!=='running';
  if(practice){
    const ref=practice.source.frames[n];
    $('practiceName').textContent=practice.source.title+' · 第 '+practice.at+' 笔分岔';
    $('referencePoint').textContent=ref?
      '参照第 '+n+' 笔 '+positionText(ref.p)+'，练习 '+positionText(f.p)+'。':
      '已超出参照路线的总笔数。';
  }
  $('show').disabled=Boolean(practice);
  $('paper').hidden=Boolean(practice);
  $('own').disabled=Boolean(practice)||actions.length===0;
  $('reset').disabled=Boolean(review||practice)||!actions.length;
  $('forecast').hidden=!pending;
  for(const [i,btn] of Array.from($('pad').children).entries()){
    btn.classList.toggle('selected',pending===e.moves[i]);
  }
  if(pending){
    const next=e.step(c,f,pending);
    $('forecastText').textContent='预览落点 '+positionText(next.p)+' · 新速度 '+positionText(next.v)+(next.status==='crash'?' · 将越界':'');
  }
  draw();
}
$('confirm').onclick=()=>{if(pending)advance(pending);};
$('cancel').onclick=()=>{pending=null;render();};
function startReview(title,list){
  pending=null;review={title,actions:list.slice(),frames:e.replay(c,list)};cursor=0;render();
}
for(const course of courses)$('course').add(new Option(course.code+' '+course.name,course.id));
$('course').onchange=ev=>selectCourse(ev.target.value);
e.moves.forEach((a,i)=>{
  const b=document.createElement('button');b.type='button';b.textContent=symbols[i];
  const label='加速度 '+positionText(a);
  b.setAttribute('aria-label',label);b.title=label+' · '+keymap[i].toUpperCase();
  let pointerType='';
  b.onpointerdown=ev=>{pointerType=ev.pointerType;};
  b.onclick=ev=>{
    if(ev.detail>0&&(ev.pointerType||pointerType)==='touch'){pending=a;render();}
    else advance(a);
  };
  b.onpointerenter=ev=>{if(!pending&&ev.pointerType!=='touch')draw(a);};
  b.onfocus=()=>{if(!pending)draw(a);};
  b.onpointerleave=b.onblur=()=>draw();$('pad').append(b);
});
document.addEventListener('keydown',ev=>{
  if(ev.repeat||ev.metaKey||ev.ctrlKey||ev.altKey||ev.key.length!==1||['INPUT','TEXTAREA','SELECT','SUMMARY'].includes(ev.target.tagName))return;
  const i=keymap.indexOf(ev.key.toLowerCase());if(i>=0){ev.preventDefault();advance(e.moves[i]);}
});
$('reset').onclick=()=>{pending=null;actions=[];frames=[e.initial(c)];storeGame();render();};
$('show').onclick=()=>startReview('最短回放',optimal[c.id]);$('own').onclick=()=>startReview('我的回放',actions);
$('prev').onclick=()=>{if(cursor>0){cursor--;render();}};
$('next').onclick=()=>{if(cursor<review.frames.length-1){cursor++;render();}};
$('return').onclick=()=>{review=null;render();};
$('fork').onclick=()=>beginPractice(review,cursor);
$('retry').onclick=()=>beginPractice(practice.source,practice.at);
$('leave').onclick=()=>{
  pending=null;review=practice.source;cursor=practice.at;practice=null;render();
};
$('copy').onclick=()=>{
  const shown=activeFrames(),txt=shown.map(s=>s.p.join(',')).join('\n')+'\n';
  const url=URL.createObjectURL(new Blob([txt],{type:'text/plain;charset=utf-8'})),link=document.createElement('a');
  link.href=url;link.download=c.id+(practice?'-practice':'')+'-points.txt';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
$('load').onclick=()=>{
  try{
    const text=$('points').value.trim();
    const points=text.split(/\r?\n/).map((line,i)=>{
      const m=line.match(/^\s*(-?\d+)\s*[,，]\s*(-?\d+)\s*$/);
      if(!m)throw Error('第 '+(i+1)+' 行需要 x,y 两个整数');
      return [Number(m[1]),Number(m[2])];
    });
    const list=e.fromPoints(c,points),loaded=e.replay(c,list);
    actions=list;frames=loaded;review=null;pending=null;markBest();storeGame();render();
    $('inputMsg').textContent='已载入 '+list.length+' 笔。';
  }catch(err){$('inputMsg').textContent='录入失败：'+err.message+'。原行程已保留。';}
};
selectCourse(read('active'));

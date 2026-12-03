'use strict';
const G = ArcGame;
const get = id => document.getElementById(id);
const names = ['过线手','套线手'];
const types = {cross:'交错', nest:'包套', apart:'分离'};
const reward = {cross:'过线 +1',nest:'套线 +1',apart:'双方 +0'};
const initial = {sample:[[1,3],[2,8]],ending:[[1,2],[3,4]],gift:[[1,3]],blank:[]};
const titles = {sample:'两针示范',ending:'四孔残局',gift:'送分保和',blank:'空白绣条',branch:'改针试局'};
const key = 'arc-rivals-game.v1';
const letter = i => 'ABCD'[i];
const fmt = p => p.join('–');
const sign = n => n > 0 ? '+'+n : String(n);
const outcome = n => n === 0 ? '和棋' : names[n>0?0:1]+'胜 '+Math.abs(n)+' 分';
let savedWarning = '';
function fresh(opening='sample', mode='local', human=0) {
  const prefix=G.replay(initial[opening]);
  return {opening,mode,human,round:1,previous:null,prefix,history:prefix};
}
function restore(){
  try {
    const raw=localStorage.getItem(key);
    if(!raw) return fresh();
    const s=JSON.parse(raw);
    if(!Object.hasOwn(titles,s.opening)||!['local','cpu'].includes(s.mode)||![0,1].includes(s.human)||![1,2].includes(s.round)) throw Error();
    s.history=G.replay(s.history); s.prefix=G.replay(s.prefix);
    if (s.prefix.length>3 || !s.prefix.every((p,i)=>s.history[i] && fmt(s.history[i])===fmt(p))) throw Error();
    if(s.round===2 && (!Number.isInteger(s.previous)||Math.abs(s.previous)>6)) throw Error();
    return s;
  }catch{savedWarning='无法读取上局，已打开两针示范。';return fresh();}
}
let game=restore(), selected=[],cursor=null,forecast=null,timer=0, epoch=0;
const visible=()=>cursor===null?game.history:game.history.slice(0,cursor);
const isCPU=()=>game.mode==='cpu'&&game.history.length<4&&game.history.length%2!==game.human;
function persist(){
  try{localStorage.setItem(key,JSON.stringify(game));savedWarning='';}
  catch{savedWarning='本机无法保存，此页仍可打完本局。';}
}
function occupant(index) {
  if(game.mode==='cpu')return game.human===index?'我':'电脑';
  return (game.round===1?index===0:index===1)?'甲':'乙';
}
function saveRender(){persist();render();queueCPU();}
function queueCPU(){
  clearTimeout(timer);
  if(cursor!==null||!isCPU()||document.querySelector('dialog[open]'))return;
  const turn=epoch;
  timer=setTimeout(()=>{
    if(turn!==epoch||cursor!==null||!isCPU()||document.querySelector('dialog[open]'))return;
    const next=G.solve(game.history).line[0];
    game.history=G.stitch(game.history,next);selected=[];
    if(game.history.length===4)get('audit').open=true;
    saveRender();
  },440);
}
function resetView(){epoch++;clearTimeout(timer);cursor=null;selected=[];}
function draw(history,preview=null,labels=true){
  const all=preview?[...history,preview]:history;
  let content='<line class="seam" x1="0" y1="177" x2="800" y2="177"/>';
  all.forEach((p,i)=>{
    const left=50+(Math.min(...p)-1)*100,right=50+(Math.max(...p)-1)*100;
    const mid=(left+right)/2,rise=28+(right-left)*.175;
    const cls=i===history.length?'ghost':(i%2?'nest':'cross');
    content+='<path class="thread '+cls+'" d="M '+left+' 177 Q '+mid+' '+(177-2*rise)+' '+right+' 177"/>';
    if(labels)content+='<text text-anchor="middle" class="arcname" x="'+mid+'" y="'+(171-rise)+'">'+letter(i)+'</text>';
  });
  return content;
}
const samplePairs={cross:[[1,3],[2,4]],nest:[[1,4],[2,3]],apart:[[1,2],[3,4]]};
function example(kind){
  let paths='';
  samplePairs[kind].forEach(([a,b],i)=>{
    const l=4+(a-1)*16,r=4+(b-1)*16;
    paths+='<path d="M'+l+' 24Q'+((l+r)/2)+' '+(23-(r-l)*.95)+' '+r+' 24" fill="none" stroke="'+(i?'#285966':'#a54024')+'" stroke-width="2.2" '+(i?'stroke-dasharray="3 1"':'')+'/>';
  });
  return '<div class="example"><svg viewBox="0 0 57 27" aria-hidden="true">'+paths+'</svg><div><strong>'+types[kind]+'</strong><small>'+reward[kind]+'</small></div></div>';
}
get('ruleKey').innerHTML=get('ruleExamples').innerHTML=Object.keys(types).map(example).join('');
G.holes.forEach(h=>{
  const b=document.createElement('button');b.className='hole';b.id='hole'+h;
  b.innerHTML='<span class="dot"></span><span class="number">'+h+'</span>';
  b.onclick=()=>choose(h);get('holes').append(b);
});
for(let i=0;i<4;i++){
  const b=document.createElement('button');b.onclick=()=>review(i+1);get('timeline').append(b);
}
function choose(h){
  if(cursor!==null||isCPU()||game.history.flat().includes(h))return;
  selected=selected.includes(h)?selected.filter(x=>x!==h):selected.length===2?[h]:[...selected,h];
  render();
}
function render(){
  const hist=visible(), n=hist.length, finished=n===4, reviewing=cursor!==null;
  const active=!reviewing&&!finished&&!isCPU();
  const preview=active&&selected.length===2?G.stitch(hist,selected).at(-1):null;
  const {score,pairs,margin}=G.ledger(hist);
  get('position').textContent=titles[game.opening]+' · '+(game.mode==='cpu'?'人机':'同机')+'第'+(game.round===1?'一':'二')+'局';
  get('turn').textContent=reviewing?'复盘 · '+(n?'第 '+n+' 针后':'空板'):finished?'四针已落 · '+outcome(margin):occupant(n%2)+' · '+names[n%2]+'行针';
  get('count').textContent=n+' / 4 针';
  get('statusThread').textContent='余 '+(8-n*2)+' 孔';
  get('arcs').innerHTML=draw(hist,preview);
  for(const h of G.holes){
    const b=get('hole'+h), used=hist.findIndex(p=>p.includes(h)), picked=selected.includes(h)&&active;
    b.className='hole'+(used>=0?' used '+(used%2?'nest':'cross'):'')+(picked?' selected':'');
    b.firstChild.textContent=used>=0?letter(used):picked?'✓':'';
    b.disabled=used>=0||!active;b.setAttribute('aria-pressed',String(picked));
    b.setAttribute('aria-label',h+' 号孔'+(used>=0?'，'+letter(used)+' 针已用':picked?'，已选':'，空孔'));
  }
  get('crossScore').textContent=score.cross;get('nestScore').textContent=score.nest;
  get('prompt').textContent=reviewing?'正在回看棋谱':finished?outcome(margin):isCPU()?'电脑正在选孔':preview?'预览 '+letter(n)+' 针 · '+fmt(preview):selected.length?'已选 '+selected[0]+' 号孔':'选择两个空孔';
  get('detail').textContent=reviewing?'用棋谱下方的按钮逐针前进、退回或改针。':finished?'展开针对明细，核对每一分。':isCPU()?'电脑会按双方最优终局选择一针。':preview?'虚线是待落针；确认后将封住这两个孔。':selected.length?'再点一个空孔，查看这一针的得分。':'点选后先看针对得分，再确认落针。';
  const commit=get('commit');
  commit.textContent=finished&&!reviewing?(game.round===1?'换席再赛':'再开一轮'):'落针';
  commit.hidden=reviewing;commit.disabled=!finished&&!preview;
  get('analysisControls').hidden=reviewing||finished||!active;
  get('analysis').textContent=preview?'推演此针应答 ↗':'推演最佳应答 ↗';
  get('clear').disabled=!selected.length;
  const rels=preview?G.ledger([...hist,preview]).pairs.filter(x=>x.j===n):[];
  get('effect').innerHTML=preview?'<p>本针即时分 · '+(rels.length?rels.map(r=>letter(r.i)+'×'+letter(n)+' '+types[r.kind]+'（'+reward[r.kind]+'）').join('、'):'首针，无旧针可比。')+'</p>':'';
  let result=finished?'<p><b>'+outcome(margin)+'</b></p>':'';
  if(finished&&game.round===2){
    const total=game.previous-margin,first=game.mode==='cpu'?(game.human===1?'我':'电脑'):'甲';
    const other=game.mode==='cpu'?(first==='我'?'电脑':'我'):'乙';
    result+='<p>两局净分 · '+first+' '+sign(total)+' / '+other+' '+sign(-total)+'</p>';
  }
  get('result').innerHTML=result;
  [...get('timeline').children].forEach((b,i)=>{
    const p=game.history[i];b.disabled=!p;b.className=(p?'affix':'')+(reviewing&&cursor===i+1?' active':'');
    b.innerHTML='<b>'+letter(i)+'</b><span>'+(p?fmt(p):'待落')+'</span>';
    b.setAttribute('aria-label','查看第 '+(i+1)+' 针'+(p?' '+fmt(p):'，待落'));
  });
  get('replayBack').disabled=!game.history.length;get('replayPanel').hidden=!reviewing;
  get('replayInfo').textContent='复盘 '+n+' / '+game.history.length+' 针，当前比分 '+score.cross+' ∶ '+score.nest+'。';
  get('prev').disabled=n===0;get('next').disabled=n===game.history.length;get('branch').disabled=n===4;
  get('auditTitle').textContent='针对明细 · '+pairs.length+' 对';
  get('pairs').innerHTML=pairs.map(r=>'<li><b>'+letter(r.i)+' '+fmt(hist[r.i])+' × '+letter(r.j)+' '+fmt(hist[r.j])+'</b>'+types[r.kind]+' · '+reward[r.kind]+'</li>').join('')||'<li>两针落下后显示首个针对。</li>';
  get('saveNote').textContent=savedWarning;
}
function review(i){epoch++;clearTimeout(timer);cursor=i;selected=[];render();}
get('replayBack').onclick=()=>review(0);
get('prev').onclick=()=>review(Math.max(0,cursor-1));
get('next').onclick=()=>review(Math.min(game.history.length,cursor+1));
get('return').onclick=()=>{resetView();render();queueCPU();};
get('branch').onclick=()=>{
  const prefix=visible();resetView();
  game={...fresh('blank',game.mode,game.human),opening:'branch',prefix,history:prefix};
  get('audit').open=false;saveRender();
};
get('clear').onclick=()=>{selected=[];render();};
get('commit').onclick=()=>{
  if(cursor!==null)return;
  if(game.history.length===4){
    const previous=G.ledger(game.history).margin;
    resetView();
    if(game.round===1)game={...game,round:2,human:1-game.human,previous,history:G.replay(game.prefix)};
    else game=fresh('blank',game.mode,game.human===0?1:0);
    get('audit').open=false;saveRender();return;
  }
  if(selected.length!==2||isCPU())return;
  game.history=G.stitch(game.history,selected);selected=[];
  if(game.history.length===4)get('audit').open=true;
  saveRender();
};
function openDialog(id){clearTimeout(timer);get(id).showModal();}
get('rulesOpen').onclick=()=>openDialog('rules');
get('setupOpen').onclick=()=>openDialog('setup');
document.querySelectorAll('dialog').forEach(d=>d.addEventListener('close',queueCPU));
const newForm=get('newForm');
function modeChanged(){get('seatSelect').hidden=newForm.elements.mode.value!=='cpu';}
newForm.onchange=modeChanged;
newForm.onsubmit=e=>{
  e.preventDefault();resetView();game=fresh(newForm.elements.opening.value,newForm.elements.mode.value,Number(get('side').value));
  get('setup').close();get('audit').open=false;saveRender();
};
get('analysis').onclick=()=>{
  const base=visible(), hasChoice=selected.length===2;
  const after=hasChoice?G.stitch(base,selected):base;
  const sol=G.solve(after),line=hasChoice?[after.at(-1),...sol.line]:sol.line;
  forecast={base,line,step:0,margin:sol.margin,hasChoice};
  updateForecast();openDialog('forecast');
};
function updateForecast(){
  const {base,line,step,margin,hasChoice}=forecast;
  const here=[...base,...line.slice(0,step)],s=G.ledger(here).score;
  get('forecastText').textContent=(hasChoice?'固定所选一针后，':'从当前局面，')+'双方最优终局为'+outcome(margin)+'。当前步比分 '+s.cross+' ∶ '+s.nest+'。';
  get('forecastBoard').innerHTML='<svg aria-label="推演弧线" viewBox="0 0 800 180" preserveAspectRatio="none">'+draw(here)+'</svg>';
  get('forecastLine').innerHTML=line.map((p,i)=>'<li'+(step===i+1?' aria-current="step"':'')+'>'+letter(base.length+i)+' · '+names[(base.length+i)%2]+' '+fmt(p)+(i===0&&hasChoice?'（所选）':'')+'</li>').join('');
  get('fprev').disabled=!step;get('fnext').disabled=step===line.length;
}
get('fprev').onclick=()=>{forecast.step--;updateForecast();};
get('fnext').onclick=()=>{forecast.step++;updateForecast();};
if(game.history.length===4)get('audit').open=true;
render();queueCPU();

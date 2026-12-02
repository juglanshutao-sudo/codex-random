'use strict';
const $ = id => document.getElementById(id);
const names=['靛蓝','朱红'], storeKey='rack-reckon/1';
let mode='cpu', states=[Rack.initial()], pick, timer, review=null, saved='本机自动保存';
try {
  const raw=localStorage.getItem(storeKey);
  if(raw){ const data=JSON.parse(raw); states=Rack.unpack(data); mode=data.mode; }
} catch { saved='存档不可读，已开启新局'; }
function save(){
  try { localStorage.setItem(storeKey,JSON.stringify(Rack.pack(states,mode))); saved='本机自动保存'; }
  catch { saved='本机存储不可用，可导出棋谱'; }
}
function live(){return states.at(-1);}
function current(){
  if(!review) return live();
  return review.states[review.round].moves.slice(0,review.step).reduce(Rack.place,Rack.initial(review.round));
}
function resetPick() {
  const s=current(), m=Rack.options(s)[0];
  pick=m ? Rack.key(m) : {start:0,pitch:Rack.stages[s.stage].pitches[0],dir:1};
}
const modals=$('modal');
function show(title,html){
  $('modalTitle').textContent=title; $('modalBody').innerHTML=html;
  if(!modals.open) modals.showModal();
}
$('closeModal').onclick=()=>modals.close();
modals.onclick=e=>{if(e.target===modals) modals.close();};
$('rulesBtn').onclick=()=>show('玩法',`<p>三个表盘组成一场战役。每局目标写在圆心，两方轮流占用刻度。</p><ol><li>点选一个盘面数字作首齿，再选齿距与顺逆方向。齿距 2 表示每次跨两格，越过顶点后从另一侧继续。</li><li>一次锁住三齿，加上三个数字，再加一次首齿。两方以后都不能碰这些格。</li><li>每局共四手，或提前无处可落时结算。两方总分与目标的绝对差越小越好，超过目标同样计算差值。</li><li>局胜得 2 分，平局各 1 分。第二局朱红先手，三局积分定战役胜负。</li></ol><p>盘缘的小号是位置，格内的大号是数值。空格为浅色圆钮，靛蓝占位为方钮，朱红占位为红色圆钮。</p>`);
$('newBtn').onclick=()=>show('开始新战役',`<p>选择对手后，将替换本机当前战役。可先从棋谱导出进度。</p><div class="modes"><button id="cpuMode">对战电脑</button><button id="duoMode">同屏双人</button></div>`);
modals.addEventListener('click',e=>{
  if(['cpuMode','duoMode'].includes(e.target.id)){
    clearTimeout(timer); mode=e.target.id==='cpuMode'?'cpu':'duo'; states=[Rack.initial()];
    review=null; modals.close(); save(); resetPick(); render(); autoPlay();
  }
});
function coords(i,n,r){const a=i*2*Math.PI/n-Math.PI/2;return [250+r*Math.cos(a),250+r*Math.sin(a)];}
function instrument(s,m){
  const n=Rack.stages[s.stage].values.length;
  let svg='<circle cx="250" cy="250" r="235" fill="#344945" stroke="#c5be94" stroke-width="1.5"/><circle cx="250" cy="250" r="219" fill="none" stroke="#7d8c73"/><circle cx="250" cy="250" r="188" fill="none" stroke="#b1af86" stroke-dasharray="2 7"/><circle cx="250" cy="250" r="141" fill="#30443f" stroke="#9d9f76"/>';
  for(let i=0;i<n*5;i++){
    const a=coords(i,n*5,i%5===0?221:227), b=coords(i,n*5,232);
    svg+=`<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}" stroke="#c6c0a1" stroke-width="${i%5===0?2:1}"/>`;
  }
  // Separate concentric paths make a long-pitch rack readable near an occupied peg.
  if(m) {
    const a=coords(m.cells[0],n,171), b=coords(m.cells[2],n,171);
    const large=m.pitch*2>n/2?1:0;
    svg+=`<path d="M ${a} A171 171 0 ${large} ${m.dir===1?1:0} ${b}" fill="none" stroke="#edc983" stroke-width="6"/>`;
  }
  svg+='<circle cx="250" cy="250" r="112" fill="#d8ccac" stroke="#152b2a" stroke-width="5"/><circle cx="250" cy="250" r="101" fill="none" stroke="#8f886e" stroke-width="1.4"/>';
  for(let i=0;i<4;i++){const c=coords(i+.5,4,91);svg+=`<circle cx="${c[0]}" cy="${c[1]}" r="3" fill="#747866"/>`;}
  $('instrument').innerHTML=svg;
}
function actionButton(text,attrs,active){
  const b=document.createElement('button');b.textContent=text;
  for(const [k,v] of Object.entries(attrs)) b.setAttribute(k,v);
  b.setAttribute('aria-pressed',String(active));return b;
}
function operator(s){
  const m=review?review.mode:mode;
  return m==='cpu'&&s.turn===1?'电脑':'';
}
function showDial(s,m,enabled){
  instrument(s,m);
  const data=Rack.stages[s.stage], n=data.values.length;
  $('teeth').replaceChildren(...data.values.map((v,i)=>{
    const o=s.taken[0]&(1<<i)?0:s.taken[1]&(1<<i)?1:-1;
    const label=`位置 ${i+1}，数值 ${v}，${o<0?'空闲':names[o]+'占用'}`;
    const b=actionButton('',{'data-cell':i,'aria-label':label,title:label},!!m&&i===m.start);
    const pos=coords(i,n,190);
    b.style.left=pos[0]/5+'%';b.style.top=pos[1]/5+'%';
    b.className='tooth'+(o<0?'':' o'+o);
    if(m?.cells.includes(i)) b.classList.add(o<0?'active':'conflict');
    if(m?.start===i) b.classList.add('first');
    b.textContent=v;
    b.setAttribute('aria-disabled',String(!enabled));
    b.onclick=()=>{if(enabled) change('start',i,b);};
    const posLabel=document.createElement('span'), labelPos=coords(i,n,222);
    posLabel.setAttribute('aria-hidden','true');
    posLabel.className='slot-id';posLabel.textContent=String(i+1).padStart(2,'0');
    posLabel.style.left=labelPos[0]/5+'%';posLabel.style.top=labelPos[1]/5+'%';
    return [b,posLabel];
  }).flat());
}
function change(prop,value,b){
  pick[prop]=value;
  const attr=prop==='start'?'data-cell':prop==='dir'?'data-dir':'data-pitch';
  const focus=document.activeElement===b;
  render();
  if(focus) document.querySelector(`[${attr}="${value}"]`)?.focus({preventScroll:true});
}
function selectors(s,enabled){
  for(const [elem,prop,vals] of [['pitches','pitch',Rack.stages[s.stage].pitches],['dirs','dir',[1,-1]]]){
    $(elem).replaceChildren(...vals.map(v=>{
      const b=actionButton(prop==='pitch'?String(v):(v===1?'↻ 顺时针':'↺ 逆时针'),{['data-'+prop]:v},pick[prop]===v);
      b.disabled=!enabled; b.onclick=()=>change(prop,v,b);return b;
    }));
  }
}
function sentence(s,m) {
  const vals=Rack.stages[s.stage].values;
  return m.cells.map((c,i)=>(vals[c]<0?'('+vals[c]+')':String(vals[c]))+(i===0?'×2':'')).join(' + ')+' = '+m.points;
}
function tally(list){
  const pts=[0,0];
  for(const s of list) if(Rack.reason(s)){
    const margin=Rack.margin(s,0);
    if(!margin){pts[0]++;pts[1]++;}else pts[margin>0?0:1]+=2;
  }
  return pts;
}
function render(){
  const s=current(), stage=Rack.stages[s.stage], done=Rack.reason(s), ai=!!operator(s), enabled=!review&&!done&&!ai;
  const m=review||done||ai?null:Rack.find(s,pick);
  $('stageLine').textContent=(review?'棋谱回放':'齿条对弈')+'  /  第 '+(s.stage+1)+' 局 · 共 3 局';
  $('stageName').textContent=stage.name;
  $('progress').innerHTML=Rack.stages.map((_,i)=>'<span class="'+(i<=s.stage?'on':'')+'"></span>').join('');
  $('target').textContent=stage.target;
  $('takenLabel').textContent=`${s.moves.length*3} / ${stage.values.length} 格已锁`;
  $('storageState').textContent=saved;
  const effectiveMode=review?review.mode:mode;
  for(let i=0;i<2;i++){
    $('name'+i).textContent=names[i]+(effectiveMode==='cpu'?(i?' · 电脑':' · 你'):' · 玩家 '+(i+1));
    $('score'+i).textContent=s.scores[i];$('dist'+i).textContent='距目标 '+Rack.distances(s)[i];
  }
  showDial(s,m,enabled);
  $('playControls').hidden=!!done||!!review;
  $('endControls').hidden=!done&&!review;
  if(!done&&!review){
    $('turnText').textContent=ai?'电脑正在落齿…':names[s.turn]+'落齿';
    selectors(s,enabled);
    if(m){
      const overlap=m.cells.filter(c=>(s.taken[0]|s.taken[1])&(1<<c));
      $('path').textContent='位置 '+m.cells.map(c=>String(c+1).padStart(2,'0')).join(' → ');
      $('calc').textContent=sentence(s,m);
      $('analyze').hidden=overlap.length>0;
      const projected=s.scores[s.turn]+m.points;
      $('result').textContent='落齿后 '+projected+' 分 · 距目标 '+Math.abs(projected-stage.target);
      const next=overlap.length?null:Rack.place(s,m);
      const routes=next?Rack.options(next).length:0;
      $('block').textContent=overlap.length?'重叠位置 '+overlap.map(c=>c+1).join('、')+'，请换首齿或齿距。':
        s.moves.length===3?'落完这手即按目标距离结算。':routes?'将为对手留下 '+routes+' 种落法。':'这手将封死盘面，立即结算。';
      $('place').disabled=!!overlap.length;
      $('place').textContent=overlap.length?'落点重叠':'锁定这三齿 →';
    } else {
      $('path').textContent='';$('analyze').hidden=true;$('calc').textContent='—';$('result').textContent='';$('block').textContent='';
      $('place').disabled=true;$('place').textContent='等待电脑';
    }
  }
  if(review) renderReplay(s);
  else if(done){
    const margin=Rack.margin(s,0), sc=tally(states);
    $('endTitle').textContent=margin?(names[margin>0?0:1]+'赢下本局'):'本局平手';
    $('endText').textContent=done+'。靛蓝距目标 '+Rack.distances(s)[0]+'，朱红距目标 '+Rack.distances(s)[1]+'。';
    $('standing').textContent=(s.stage===2?'战役结束 · '+(sc[0]===sc[1]?'双方战平':names[sc[0]>sc[1]?0:1]+'获胜')+'。':'战役积分 · ')+'靛蓝 '+sc[0]+' / 朱红 '+sc[1];
    $('nextBtn').textContent=s.stage===2?'回看整场战役':'进入下一局 →';
    $('nextBtn').onclick=()=>{
      if(s.stage===2){enterReview(states,mode);return;}
      states.push(Rack.initial(s.stage+1));save();resetPick();render();autoPlay();
    };
  }
  const log=s.moves.map((raw,i)=>{
    const e=document.createElement('div'),move=Rack.find(s,raw),side=(stage.first+i)%2;
    e.className='entry';e.innerHTML='<b class="s'+side+'">'+names[side]+'</b><span>位置 '+move.cells.map(c=>c+1).join(' → ')+'</span><strong>+'+move.points+'</strong>';return e;
  });
  if(!log.length){const e=document.createElement('p');e.className='empty';e.textContent='尚未落齿';log.push(e);}
  $('ledger').replaceChildren(...log);
}
function routeLabel(m) {
  return '位置 '+m.cells.map(c=>String(c+1).padStart(2,'0')).join(' → ')+' · '+(m.dir===1?'顺时针':'逆时针')+' · 齿距 '+m.pitch;
}
$('analyze').onclick=()=>{
  const s=live(), chosen=Rack.find(s,pick), analysis=Rack.analyze(s,chosen);
  const after=Rack.place(s,chosen), opponent=1-s.turn, goal=Rack.stages[s.stage].target;
  const replies=analysis.replies.map(move=>{
    const total=after.scores[opponent]+move.points;
    return '<div class="response-row">'+routeLabel(move)+'<small>得 '+move.points+' 分，'+names[opponent]+'合计 '+total+'，距目标 '+Math.abs(total-goal)+'</small></div>';
  });
  const locks=analysis.locks.map((move,i)=>{
    const total=s.scores[s.turn]+move.points, diff=Math.abs(total-goal);
    const rival=Math.abs(s.scores[opponent]-goal);
    const outcome=diff===rival?'平局':(diff<rival?names[s.turn]:names[opponent])+'胜';
    return '<button class="response-row proposal" data-lock="'+i+'">'+routeLabel(move)+'<small>采用预览 · 距目标 '+diff+' · '+outcome+'</small></button>';
  });
  const full=s.moves.length===3;
  show('应手与封盘', '<p>当前预览 · '+chosen.cells.map(c=>String(c+1).padStart(2,'0')).join(' → ')+'</p><small>方向 '+(chosen.dir===1?'顺时针':'逆时针')+' · 齿距 '+chosen.pitch+'</small><b class="analysis-title">对手可走 '+replies.length+' 种</b>'+
    (replies.length?'<div class="response-list" id="replyRows">'+replies.join('')+'</div>':'<p class="analysis-empty">'+(full?'第四手后正常结算。':'三齿均无合法位置，将提前结算。')+'</p>')+
    '<b class="analysis-title">可提前封盘 '+locks.length+' 种</b>'+
    (locks.length?'<p class="analysis-body">点一行在表盘预览，仍需手动锁定。</p><div class="response-list" id="lockRows">'+locks.join('')+'</div>':'<p class="analysis-empty">'+(full?'此手已是末手。':'当前还没有一步提前封盘的走法。')+'</p>'));
  $('modalBody').querySelectorAll('[data-lock]').forEach(btn=>btn.onclick=()=>{
    pick=Rack.key(analysis.locks[Number(btn.dataset.lock)]);
    modals.close();render();$('place').focus({preventScroll:true});
  });
};
function commit(m){
  const s=live();states[states.length-1]=Rack.place(s,m);
  $('announce').textContent=names[s.turn]+'锁定位置 '+m.cells.map(c=>c+1).join('、')+'。';
  save();resetPick();render();autoPlay();
}
function autoPlay(){
  clearTimeout(timer);
  const s=live();
  if(!review&&!Rack.reason(s)&&operator(s)){
    timer=setTimeout(()=>{if(!review&&s===live())commit(Rack.computer(s));},320);
  }
}
$('place').onclick=()=>{if(!review&&!operator(live())&&!$('place').disabled) commit(Rack.find(live(),pick));};
function enterReview(list,m){
  clearTimeout(timer);review={states:list,mode:m,round:0,step:0};
  modals.close();resetPick();render();
}
function renderReplay(s){
  const r=review, full=r.states[r.round], finished=!!Rack.reason(s);
  $('endTitle').textContent='棋谱 · 第 '+(r.round+1)+' 局';
  $('endText').textContent='第 '+r.step+' / '+full.moves.length+' 手'+(finished?' · '+Rack.reason(s):'');
  $('standing').innerHTML='<div class="modes"><button id="backStep">← 上一步</button><button id="fwdStep">下一步 →</button></div>';
  $('backStep').disabled=r.round===0&&r.step===0;
  $('fwdStep').disabled=r.round===r.states.length-1&&r.step===full.moves.length;
  $('backStep').onclick=()=>{if(r.step)r.step--;else{r.round--;r.step=r.states[r.round].moves.length;}render();$('backStep').focus({preventScroll:true});};
  $('fwdStep').onclick=()=>{if(r.step<full.moves.length)r.step++;else{r.round++;r.step=0;}render();$('fwdStep').focus({preventScroll:true});};
  $('nextBtn').textContent='返回当前战役';
  $('nextBtn').onclick=()=>{review=null;resetPick();render();autoPlay();};
}
$('recordsBtn').onclick=()=>{
  const list=review?review.states:states, m=review?review.mode:mode;
  show('战役棋谱','<p>逐手回看已落棋局，或保存 JSON 文件。打开外部棋谱可回放，返回即可继续本机战役。</p><div class="modes"><button id="watch">逐手回放</button><button id="export">导出 JSON</button><button id="openFile">打开棋谱</button><input id="file" type="file" accept=".json,application/json" hidden></div><p id="fileMsg" role="status"></p>');
  $('watch').onclick=()=>enterReview(list,m);
  $('export').onclick=()=>{
    const url=URL.createObjectURL(new Blob([JSON.stringify(Rack.pack(list,m),null,2)],{type:'application/json'}));
    const a=document.createElement('a');a.href=url;a.download='rack-reckon.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
    $('fileMsg').textContent='已生成棋谱文件。';
  };
  $('openFile').onclick=()=>$('file').click();
  $('file').onchange=async()=>{
    try{
      const f=$('file').files[0];if(!f)return;
      if(f.size>100000) throw Error('文件超过 100 KB。');
      const data=JSON.parse(await f.text()), list=Rack.unpack(data);
      enterReview(list,data.mode);
    }catch(e){$('fileMsg').textContent='无法打开棋谱。'+e.message;}
  };
};
resetPick();render();autoPlay();

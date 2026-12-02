'use strict';
const byId = id => document.getElementById(id);
const names = {even:'等距快照',quantile:'成本等分',optimal:'窗口最优 DP'};
let current = 'optimal';
let costs, policies, reference;
function setText(id, value) { byId(id).textContent=value; }
function row(id, build) {
  const box=byId(id);
  box.replaceChildren(...costs.map((cost,i)=>{
    const cell=document.createElement('i');
    build(cell,cost,i);
    return cell;
  }));
}
function renderWindow() {
  const result=policies[current].result;
  const index=Number(byId('step').value)-1;
  const t=result.trace[index];
  row('window-bars',(cell,_,i)=>{
    if (i>=t.lo && i<t.end) cell.className='active';
    else if (i>=t.start && i<t.lo) cell.className='replay';
  });
  setText('step-count','逆传窗口 '+(index+1)+' / '+result.trace.length);
  setText('step-note','从快照 '+t.start+' 恢复，重算 '+t.terms+' 项，依次求导 '+(t.end-1)+' → '+t.lo+'。');
  byId('prev').disabled=index===0;
  byId('next').disabled=index===result.trace.length-1;
}
function inspect() {
  const {starts,result}=policies[current];
  const max=Math.max(...Object.values(policies).map(p=>p.result.terms));
  byId('comparison').replaceChildren(...Object.keys(names).map(key=>{
    const button=document.createElement('button');
    button.className='choice';
    button.dataset.policy=key;
    button.setAttribute('aria-pressed',String(key===current));
    const terms=policies[key].result.terms;
    button.innerHTML='<div><strong>'+names[key]+'</strong><span><b>'+terms+
      '</b> <small>项</small></span></div><span class="bar"><i></i></span>';
    button.querySelector('i').style.width=100*terms/Math.max(1,max)+'%';
    button.onclick=()=>{current=key;inspect();byId('comparison').querySelector('[aria-pressed=true]').focus();};
    return button;
  }));
  const baseline=policies.even.result.terms;
  const gain=baseline?(1-result.terms/baseline)*100:0;
  setText('advantage',gain===0?'与等距相同':('比等距'+(gain>0?'减少 ':'增加 ')+Math.abs(gain).toFixed(1)+'%'));
  setText('active-policy',names[current]);setText('terms',result.terms);
  setText('grad',result.gradient.toFixed(9));
  setText('err',Math.abs(result.gradient-reference.gradient).toExponential(1));
  setText('slots',result.peakSlots+' = '+starts.length+' + '+result.peakLocal);
  row('cut-bars',(cell,_,i)=>{ if(starts.includes(i)) cell.className='mark'; });
  byId('plot').setAttribute('aria-label','64 级真实成本与重放带；快照起点为 '+starts.join('、')+'。下方报告当前逆传窗口。');
  byId('step').max=result.trace.length;
  byId('step').value=1;
  renderWindow();
}
function recalculate() {
  costs=WindowTape.profile(byId('profile').value);
  const forecast=WindowTape.shifted(costs,Number(byId('shift').value));
  const k=Number(byId('k').value), w=Number(byId('w').value);
  reference=WindowTape.fullTape(costs);
  policies={};
  for(const p of Object.keys(names)){
    const starts=WindowTape.schedule(forecast,k,w,p);
    policies[p]={starts,result:WindowTape.execute(costs,starts,w)};
  }
  row('cost-bars',(cell,c)=>{cell.style.height=100*c/16+'%';if(c>1)cell.className='hot';});
  inspect();
}
for(const id of ['profile','k','w','shift'])byId(id).onchange=recalculate;
byId('step').oninput=renderWindow;
for(const [id,delta] of [['next',1],['prev',-1]]){
  byId(id).onclick=()=>{byId('step').value=Number(byId('step').value)+delta;renderWindow();};
}
recalculate();

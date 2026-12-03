'use strict';
const byId = id => document.getElementById(id);
const names = {even:'等距快照',quantile:'成本等分',optimal:'预测最优 DP'};
let current = 'optimal';
let costs, forecast, policies, reference;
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
  });
  row('replay-bars',(cell,_,i)=>{
    if (i>=t.start && i<t.end-1) cell.className='replay';
  });
  setText('step-count','逆传窗口 '+(index+1)+' / '+result.trace.length);
  const replay=t.start<t.end-1 ? (t.start+' → '+(t.end-2)) : '无需重算';
  setText('step-note','快照 '+t.start+' · 重算阶段 '+replay+' · 求导阶段 '+(t.end-1)+' → '+t.lo+
    ' · 本窗 '+t.terms+' 项 / 全程 '+result.terms+' 项。');
  byId('prev').disabled=index===0;
  byId('next').disabled=index===result.trace.length-1;
}
function inspect() {
  const {starts,result}=policies[current];
  const max=Math.max(...Object.values(policies).map(p=>p.result.terms));
  const minimum=Math.min(...Object.values(policies).map(p=>p.result.terms));
  const winners=Object.keys(names).filter(key=>policies[key].result.terms===minimum);
  setText('minimum','当前实测最低：'+winners.map(k=>names[k]).join('、')+'（'+minimum+' 项）。');
  byId('comparison').replaceChildren(...Object.keys(names).map(key=>{
    const button=document.createElement('button');
    button.className='choice';
    button.dataset.policy=key;
    button.setAttribute('aria-pressed',String(key===current));
    const terms=policies[key].result.terms;
    button.innerHTML='<div><strong>'+names[key]+'</strong><span><b>'+terms+
      '</b> <small>项</small></span></div><small class="pick">预测 '+policies[key].expected+' 项'+
      (terms===minimum?' · 实测最低':'')+'</small><span class="bar"><i></i></span>';
    button.querySelector('i').style.width=100*terms/Math.max(1,max)+'%';
    button.onclick=()=>{current=key;inspect();byId('comparison').querySelector('[aria-pressed=true]').focus();};
    return button;
  }));
  const baseline=policies.even.result.terms;
  const gain=baseline?(1-result.terms/baseline)*100:0;
  setText('advantage',gain===0?'与等距相同':('比等距'+(gain>0?'减少 ':'增加 ')+Math.abs(gain).toFixed(1)+'%'));
  byId('advantage').classList.toggle('loss',gain<0);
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
  forecast=WindowTape.shifted(costs,Number(byId('shift').value));
  const k=Number(byId('k').value), w=Number(byId('w').value);
  reference=WindowTape.fullTape(costs);
  policies={};
  for(const p of Object.keys(names)){
    const starts=WindowTape.schedule(forecast,k,w,p);
    policies[p]={starts,expected:WindowTape.execute(forecast,starts,w).terms,result:WindowTape.execute(costs,starts,w)};
  }
  const scale=Math.max(...costs);
  setText('cost-scale',scale===1?'每级 1 项':'1 或 '+scale+' 项');
  row('cost-bars',(cell,c)=>{cell.style.height=100*c/scale+'%';if(c>1)cell.className='hot';});
  renderBudget();
  inspect();
}
function renderBudget() {
  const budget=Number(byId('budget').value);
  const rows=WindowTape.budgetSweep(costs,forecast,budget);
  const minimum=Math.min(...rows.map(r=>r.observed)), predicted=Math.min(...rows.map(r=>r.expected));
  const pair=r=>r.k+' + '+r.w;
  setText('budget-summary','按预测应选 '+rows.filter(r=>r.expected===predicted).map(pair).join('、')+
    '；本次实测最低 '+rows.filter(r=>r.observed===minimum).map(pair).join('、')+'，共 '+minimum+' 项。');
  byId('allocations').replaceChildren(...rows.map(r=>{
    const tr=document.createElement('tr');
    if (r.observed===minimum) tr.className='best';
    const button=document.createElement('button');
    button.textContent=pair(r);button.setAttribute('aria-label','加载 '+r.k+' 个快照和 '+r.w+' 个窗口槽');
    button.onclick=()=>{
      byId('k').value=r.k; byId('w').value=r.w; current='optimal'; recalculate();
      byId('step').focus();
    };
    tr.insertCell().append(button);
    for (const value of [r.expected,r.observed,r.peak+' / '+budget]) tr.insertCell().textContent=value;
    return tr;
  }));
}
for (const id of ['k','w']) {
  const field=byId(id), selected=field.value;
  field.replaceChildren(...Array.from({length:16},(_,i)=>new Option(i+1,i+1)));
  field.value=selected;
}
byId('budget').onchange=renderBudget;
for(const id of ['profile','k','w','shift'])byId(id).onchange=recalculate;
byId('step').oninput=renderWindow;
for(const [id,delta] of [['next',1],['prev',-1]]){
  byId(id).onclick=()=>{byId('step').value=Number(byId('step').value)+delta;renderWindow();};
}
recalculate();

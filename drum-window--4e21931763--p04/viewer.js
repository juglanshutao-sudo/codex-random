'use strict';
const el = id => document.getElementById(id);
const labels = {source:'源码连续',greedy:'热后继优先',exact:'训练集最优',robust:'最小最坏后悔',refit:'当前频数最优'};
const stage = {startup:'寻找入口',read:'读取指令',execute:'执行指令',wait:'等待指令',boundary:'回到入口'};
let frames = [];
let cells = [];
function options(id, pairs) {
  el(id).replaceChildren(...pairs.map(([value, label]) => new Option(label, value)));
}
function selected() {return studies.find(s => s.id === el('case').value);}
function chooseCase() {
  const c = selected().case;
  options('phase', Array.from({length:c.slots}, (_, i) => [i, String(i)]));
  options('path', Object.keys(c.paths).map(name => [name, name]));
  const first=Object.keys(c.paths)[0], holdout=c.profiles.holdout;
  el('mix').value=Math.round(10*holdout[first]/Object.values(holdout).reduce((a,b)=>a+b));
  arrange();
}
function mixRow() {return selected().result.mix_scan[Number(el('mix').value)];}
function activeLayout() {
  const key=el('strategy').value;
  return key==='refit' ? mixRow().layout : selected().result.layouts[key];
}
function showMixture(c,r) {
  const row=mixRow(), paths=r.minimax.paths;
  const [p,q]=row.counts;
  el('mixlabel').textContent=paths[0]+' × '+p+' 圈　 /　'+paths[1]+' × '+q+' 圈';
  el('mixtures').replaceChildren(...Object.entries(labels).map(([key,label])=>{
    const tr=document.createElement('tr');
    if(key===el('strategy').value) tr.className='sel';
    const waits=key==='refit' ? row.waits : r.path_waits[key];
    const total=p*waits[0]+q*waits[1];
    const worst=Math.max(...waits.map((v,i)=>v-r.minimax.pure_floors[i]));
    const button=document.createElement('button');button.textContent=label;
    button.onclick=()=>{el('strategy').value=key;arrange();el('state').scrollIntoView({block:'center'});};
    const first=document.createElement('td');first.append(button);tr.append(first);
    for(const value of [total,total-row.floor,worst]) {
      const cell=document.createElement('td');cell.textContent=value;tr.append(cell);
    }
    return tr;
  }));
  const model=r.minimax;
  const patterns=model.primary_patterns.map(g=>'（'+g.waits.join('，')+'）× '+g.count).join('，');
  el('robustnote').textContent='当前频数有 '+row.ties+' 种最优布局。最小最坏后悔为 '+model.worst_regret+
    ' 拍/圈，第一级并列 '+model.primary_ties+' 种。它们在两条纯路径上的等待（'+paths.join('，')+
    '）及布局数为 '+patterns+'。按两条纯路径的后悔之和再筛选，剩 '+model.secondary_ties+' 种，回放取槽序最小者。';
}
function arrange() {
  const {case:c, result:r} = selected();
  const layout = activeLayout();
  const route = c.paths[el('path').value];
  let head = Number(el('phase').value);
  frames = [];
  const advance = (kind, symbol) => {
    frames.push({kind, symbol, head});
    head = (head + 1) % c.slots;
  };
  while (head !== layout[route[0]]) advance('startup',route[0]);
  for (let i=0; i<route.length-1; i++) {
    advance('read',route[i]);
    for (let j=0; j<c.instructions[route[i]]; j++) advance('execute',route[i]);
    while (head !== layout[route[i+1]]) advance('wait',route[i+1]);
  }
  frames.push({kind:'boundary', symbol:route.at(-1), head});
  cells.forEach(n => n.remove());
  cells = Array.from({length:c.slots}, (_,i) => {
    const div = document.createElement('div');
    div.className='cell';
    const name=Object.keys(layout).find(k => layout[k]===i) || '·';
    const symbol=document.createElement('b'), index=document.createElement('small');
    symbol.textContent=name; index.textContent=String(i).padStart(2,'0');
    div.append(symbol,index);
    const angle=2*Math.PI*i/c.slots;
    div.style.left=(50+36*Math.sin(angle))+'%';
    div.style.top=(50-36*Math.cos(angle))+'%';
    el('dial').append(div); return div;
  });
  el('route').textContent='路径 '+route.join(' → ');
  el('tick').max=frames.length-1; el('tick').value=0;
  el('bars').replaceChildren(...frames.slice(0,-1).map(f => {
    const marker=document.createElement('span');marker.className=f.kind;return marker;
  }));
  el('metrics').replaceChildren(...Object.entries(labels).filter(([key])=>key!=='refit').map(([key,label])=>{
    const tr=document.createElement('tr');
    if (key===el('strategy').value) tr.className='sel';
    const test=r.profiles.holdout[key];
    for (const val of [label,r.profiles.train[key].wait,test.wait,test.turns_per_cycle.toFixed(2)]) {
      const td=document.createElement('td'); td.textContent=val; tr.append(td);
    }
    return tr;
  }));
  const counts = p => Object.entries(c.profiles[p]).map(([k,v])=>k+' × '+v).join('，');
  el('note').textContent='训练：'+counts('train')+'。留出：'+counts('holdout')+'。固定入口穷举 '+r.placements+' 种布局，其中训练最优 '+r.ties+' 种，其留出空等范围 '+r.tie_ranges.holdout.join('–')+' 拍。表中空等按路径运行次数累计，剔除开机等待。';
  showMixture(c,r);
  show();
}
function show() {
  const i=Number(el('tick').value), f=frames[i];
  cells.forEach((n,j)=>n.classList.toggle('on',j===f.head));
  el('head').textContent=String(f.head).padStart(2,'0');
  el('state').textContent=stage[f.kind]+' '+f.symbol;
  const layout=activeLayout();
  const name=Object.keys(layout).find(k=>layout[k]===f.head) || '空槽';
  const near='读头在槽 '+f.head+'（'+name+'）。';
  const info={startup:'正在找入口槽 '+layout[f.symbol]+'。',read:'当前这一拍读取 '+f.symbol+'。',
    execute:'处理器继续执行已读入的 '+f.symbol+'，读头仍在转动。',wait:'目标 '+f.symbol+' 在槽 '+layout[f.symbol]+'，到达即读取。',
    boundary:'终点是下一圈读取前的边界，本拍不计入该圈。'};
  el('stage-detail').textContent=near+info[f.kind];
  Array.from(el('bars').children).forEach((mark,n)=>mark.classList.toggle('current',n===i));
  el('ticklabel').textContent='第 '+i+' 拍 / '+(frames.length-1)+' 拍';
  el('back').disabled=i===0;
  el('next').disabled=el('end').disabled=i===frames.length-1;
}
options('case',studies.map(s=>[s.id,s.case.name]));
el('case').onchange=chooseCase;
for (const key of ['strategy','phase','path']) el(key).onchange=arrange;
el('mix').oninput=arrange;
el('tick').oninput=show;
el('next').onclick=()=>{el('tick').stepUp();show();};
el('back').onclick=()=>{el('tick').stepDown();show();};
el('end').onclick=()=>{el('tick').value=el('tick').max;show();};
chooseCase();

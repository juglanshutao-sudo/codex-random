'use strict';
const el = id => document.getElementById(id);
const labels = {source:'源码连续',greedy:'热后继优先',exact:'训练集最优'};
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
  arrange();
}
function arrange() {
  const {case:c, result:r} = selected();
  const layout = r.layouts[el('strategy').value];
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
  el('metrics').replaceChildren(...Object.entries(labels).map(([key,label])=>{
    const tr=document.createElement('tr');
    if (key===el('strategy').value) tr.className='sel';
    const test=r.profiles.holdout[key];
    for (const val of [label,r.profiles.train[key].wait,test.wait,test.turns_per_cycle.toFixed(2)]) {
      const td=document.createElement('td'); td.textContent=val; tr.append(td);
    }
    return tr;
  }));
  const counts = p => Object.entries(c.profiles[p]).map(([k,v])=>k+' × '+v).join('，');
  el('note').textContent='训练：'+counts('train')+'。留出：'+counts('holdout')+'。固定入口穷举 '+r.placements+' 种布局，其中训练最优 '+r.ties+' 种。表中空等为整批路径之和，剔除开机等待。';
  show();
}
function show() {
  const i=Number(el('tick').value), f=frames[i];
  cells.forEach((n,j)=>n.classList.toggle('on',j===f.head));
  el('head').textContent=String(f.head).padStart(2,'0');
  el('state').textContent=stage[f.kind]+' '+f.symbol;
  el('ticklabel').textContent='第 '+i+' 拍 / '+(frames.length-1)+' 拍';
  el('back').disabled=i===0;
  el('next').disabled=el('end').disabled=i===frames.length-1;
}
options('case',studies.map(s=>[s.id,s.case.name]));
el('case').onchange=chooseCase;
for (const key of ['strategy','phase','path']) el(key).onchange=arrange;
el('tick').oninput=show;
el('next').onclick=()=>{el('tick').stepUp();show();};
el('back').onclick=()=>{el('tick').stepDown();show();};
el('end').onclick=()=>{el('tick').value=el('tick').max;show();};
chooseCase();

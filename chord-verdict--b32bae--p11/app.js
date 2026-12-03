'use strict';
const $=id=>document.getElementById(id);
const {simulate,validate,move,boundary,codes}=Chord;
const fmt=e=>e.key+(e.edge==='down'?' ↓':' ↑');
const stamp=t=>String(t)+' ms';
function sample(keys,times,release,nested=true) {
  const rules=nested?[{keys:keys.slice(0,2),action:'Esc'}]:[];
  rules.push({keys:[...keys],action:'Tab'});
  return {mode:'default',term:40,rules,events:[
    ...keys.map((key,i)=>({t:times[i],key,edge:'down'})),
    ...keys.map((key,i)=>({t:release+i*5,key,edge:'up'}))]};
}
const presets={
  nested:()=>sample([...'JKL'],[100,130,169],260),
  rolling:()=>sample([...'ABC'],[100,130,160],260,false),
  replay:()=>sample([...'ABC'],[100,148,196],260,false),
};
let s=presets.nested(), selected=2, activeStep=null, result, pair;
let playTimer=null, recording=null, drag=null, axes=null;
const summary=out=>out.filter(o=>o.edge==='down').map(o=>o.key).join(' + ') || '无按下输出';
function notify(msg='',error=false){$('status').textContent=msg;$('status').classList.toggle('error',error);}
function stopPlay(){clearInterval(playTimer);playTimer=null;$('play').textContent='▷ 回放';$('play').setAttribute('aria-pressed','false');}
function updated(next,index,custom=true) {
  stopPlay(); s=validate(next);selected=Math.max(0,Math.min(index,s.events.length-1));activeStep=null;
  if(custom)$('preset').value='custom';
  notify(); render();
}
function moveTo(n) {
  try {
    const m=move(s,selected,n);updated(m.session,m.index);
  } catch(error){notify(error.message,true);$('at').value=s.events[selected].t;}
}
function render() {
  result=simulate(s); pair=boundary(s,selected);
  $('term').value=s.term;
  for(const mode of ['default','strict']) $(mode).setAttribute('aria-pressed',String(s.mode===mode));
  $('edge').replaceChildren(...s.events.map((e,i)=>new Option(fmt(e),i)));
  $('edge').value=selected; $('at').value=s.events[selected].t;
  activeStep??=result.steps.findIndex(x=>x.source===selected);
  plot(); ledger(); verdict(); compare();
  $('rules').innerHTML=s.rules.map(r=>'<div class="rule">'+r.keys.map(k=>'<kbd>'+k+'</kbd>').join('<span>+</span>')+'<em>→</em><kbd>'+r.action+'</kbd></div>').join('');
}
function ledger() {
  $('steps').innerHTML=result.steps.map((st,i)=>{
    const normal=result.output.slice(0,st.sent).filter(o=>o.kind==='key').map(fmt).join(' ');
    const candidates=st.candidates.map(c=>c.keys+' '+c.state+(c.state==='收集中'?' ['+c.held.join(',')+']':'')).join(' · ');
    return '<button class="step '+(i===activeStep?'current':'')+'" data-step="'+i+'"><time>'+stamp(st.t)+'</time><b>'+st.label+'</b><span class="notes">'+st.notes.join('；')+'</span><span class="details">'+candidates+'<br>起点 '+(st.timer===null?'—':stamp(st.timer))+'　缓冲 '+(st.buffer.join(' ')||'∅')+'　已送普通键 '+(normal||'∅')+'</span></button>';
  }).join('');
}
function verdict() {
  const combos=result.output.filter(o=>o.kind==='combo'&&o.edge==='down');
  const text=combos.length?combos.map(o=>o.key).join(' / '):'普通键';
  $('result').innerHTML='<strong>'+text+'</strong><small>'+combos.length+' 次组合提交</small>';
  $('output').innerHTML=result.output.map(o=>'<div class="out"><time>'+stamp(o.t)+'</time><b>'+fmt(o)+'</b><small>'+(o.kind==='combo'?'组合键':'普通键')+'</small></div>').join('') || '<p class="empty">等待输入边沿</p>';
}
function cardOutput(p, all) {
  const short=summary(p.output);
  if(all.every(x=>summary(x.output)===short))
    return p.output.map(o=>fmt(o)+(o.kind==='combo'?'·组合':'·普通')).join(' ');
  return short;
}
function compare() {
  $('boundLabel').textContent='只移动 '+fmt(s.events[selected])+'，搜索前后各 200 ms。';
  $('pair').innerHTML=pair ? '<div class="comparison">'+pair.map(p=>'<button title="载入此刻的事件时间" data-time="'+p.t+'"><b>'+stamp(p.t)+'</b><span>'+cardOutput(p,pair)+'</span></button>').join('')+'</div>' : '<div class="empty">范围内没有改变输出顺序的相邻毫秒。</div>';
}
function plot() {
  const svg=$('chart'),width=Math.max(260,Math.round(svg.getBoundingClientRect().width));
  const keys=[...new Set(s.events.map(e=>e.key))],row=42,left=width<500?45:64,right=width<500?17:25,top=44;
  const low=drag?.bounds.low??Math.max(0,Math.floor((s.events[0].t-15)/10)*10);
  const high=drag?.bounds.high??Math.min(60501,Math.max(low+40,Math.ceil((Math.max(s.events.at(-1).t,result.steps.at(-1).t)+12)/10)*10));
  const height=top+row*keys.length+28, x=t=>left+(t-low)*(width-left-right)/(high-low);
  axes={low,high,left,right,width};
  svg.setAttribute('viewBox','0 0 '+width+' '+height);svg.setAttribute('height',height);
  const layers=[],grid=[],markers=[];
  const ideal=(high-low)/(width<500?4:7),power=10**Math.floor(Math.log10(ideal));
  const step=([1,2,5,10].find(v=>v*power>=ideal) || 10)*power;
  for(let t=Math.ceil(low/step)*step;t<=high;t+=step){
    grid.push('<line x1="'+x(t)+'" y1="29" x2="'+x(t)+'" y2="'+(height-16)+'" stroke="#354045" stroke-dasharray="2 4"/><text x="'+x(t)+'" y="20" text-anchor="middle" fill="#aebbbc" font-size="10">'+t+'</text>');
  }
  grid.push('<text x="12" y="20" fill="#aebbbc" font-size="10">ms</text>');
  const stidx=result.steps.findIndex(x=>x.source===selected);
  const prev=stidx>0?result.steps[stidx-1]:null;
  if(prev?.timer!=null) {
    const a=Math.max(low,prev.timer),b=Math.min(high,prev.timer+s.term);
    if(b>a) grid.push('<rect x="'+x(a)+'" y="30" width="'+(x(b)-x(a))+'" height="'+(height-46)+'" fill="#94bd56" opacity=".065"/><line x1="'+x(a)+'" y1="31" x2="'+x(b)+'" y2="31" stroke="#778957" stroke-width="2"/>');
  }
  const pos=s.events[selected],cursor=x(pos.t);
  keys.forEach((k,index)=>{
    const y=top+index*row+9, color=k===pos.key?'#d1ef79':'#83c5bc',fill=k===pos.key?'#445535':'#2d4545';
    layers.push('<rect x="9" y="'+(y-11)+'" width="'+(left-21)+'" height="23" rx="4" fill="#222c30" stroke="#445056"/><text text-anchor="middle" x="'+((left-3)/2)+'" y="'+(y+5)+'" fill="'+color+'" font-weight="bold" font-size="'+(k.length>2?8:13)+'">'+k+'</text><line x1="'+left+'" y1="'+(y+9)+'" x2="'+(width-right)+'" y2="'+(y+9)+'" stroke="#455052"/>');
    let opened=null;
    for(let i=0;i<s.events.length;i++){
      const e=s.events[i];if(e.key!==k)continue;
      const xx=x(e.t);
      if(e.edge==='down'){opened=xx;}else if(opened!==null){
        layers.push(pulse(opened,xx,y,color,fill));opened=null;
      }
      const chosen=i===selected;
      markers.push('<g class="edge" role="slider" tabindex="0" aria-label="'+fmt(e)+'，'+stamp(e.t)+'" aria-valuemin="0" aria-valuemax="60000" aria-valuenow="'+e.t+'" data-index="'+i+'"><title>'+fmt(e)+' · '+stamp(e.t)+'</title><circle class="draghit" cx="'+xx+'" cy="'+(y-5)+'" r="12" fill="transparent"/>'+(chosen?'<circle cx="'+xx+'" cy="'+(y-5)+'" r="8" fill="#141a1d" stroke="'+color+'"/>':'')+'<circle cx="'+xx+'" cy="'+(y-5)+'" r="4" stroke="'+color+'" stroke-width="2" fill="'+(e.edge==='down'?color:'#141a1d')+'"/></g>');
    }
    if(opened!==null)layers.push(pulse(opened,width-right,y,color,fill));
  });
  const cursorLabel=Math.max(left+26,Math.min(width-right-25,cursor));
  svg.innerHTML=grid.join('')+'<line x1="'+cursor+'" y1="32" x2="'+cursor+'" y2="'+(height-18)+'" stroke="#cce77e" stroke-dasharray="4 3"/>'+layers.join('')+markers.join('')+'<rect x="'+(cursorLabel-25)+'" y="'+(height-18)+'" width="50" height="15" rx="3" fill="#d1ef79"/><text x="'+cursorLabel+'" y="'+(height-7)+'" text-anchor="middle" font-size="10" font-weight="bold" fill="#223018">'+pos.t+' ms</text>';
}
function pulse(a,b,y,c,f){return '<rect x="'+a+'" y="'+(y-5)+'" width="'+Math.max(0,b-a)+'" height="14" fill="'+f+'"/><path d="M '+a+' '+(y+9)+' V '+(y-5)+' H '+b+' V '+(y+9)+'" stroke="'+c+'" stroke-width="2" fill="none"/>';}
$('chart').addEventListener('pointerdown',e=>{
  const node=e.target.closest('[data-index]');if(!node)return;
  e.preventDefault();selected=+node.dataset.index;activeStep=null;stopPlay();
  drag={id:e.pointerId,bounds:{...axes}};$('chart').setPointerCapture(e.pointerId);render();
});
$('chart').addEventListener('pointermove',e=>{
  if(!drag||drag.id!==e.pointerId)return;
  const a=drag.bounds,xx=e.clientX-$('chart').getBoundingClientRect().left;
  const time=Math.max(a.low,Math.min(a.high,Math.round(a.low+(xx-a.left)*(a.high-a.low)/(a.width-a.left-a.right))));
  if(time!==s.events[selected].t)moveTo(time);
});
function endDrag(){if(drag){drag=null;plot();}}
$('chart').addEventListener('pointerup',endDrag);$('chart').addEventListener('pointercancel',endDrag);
$('chart').addEventListener('keydown',e=>{
  const node=e.target.closest('[data-index]');if(!node||!['ArrowLeft','ArrowRight'].includes(e.key))return;
  e.preventDefault();selected=+node.dataset.index;moveTo(s.events[selected].t+(e.key==='ArrowLeft'?-1:1));$('chart').querySelector('[data-index="'+selected+'"]').focus();
});
$('pair').onclick=e=>{const b=e.target.closest('[data-time]');if(b)moveTo(+b.dataset.time);};
$('edge').onchange=e=>{stopPlay();selected=+e.target.value;activeStep=null;render();};
$('at').onchange=e=>moveTo(e.target.valueAsNumber);
$('less').onclick=()=>moveTo(s.events[selected].t-1);$('more').onclick=()=>moveTo(s.events[selected].t+1);
$('term').onchange=e=>{try{updated({...s,term:e.target.valueAsNumber},selected);}catch(err){notify(err.message,true);$('term').value=s.term;}};
for(const mode of ['default','strict']) $(mode).onclick=()=>updated({...s,mode},selected);
$('preset').onchange=e=>updated(presets[e.target.value](),2,false);
$('steps').onclick=e=>{const row=e.target.closest('[data-step]');if(!row)return;stopPlay();activeStep=+row.dataset.step;const step=result.steps[activeStep];if(step.source!==null)selected=step.source;render();};
$('play').onclick=()=>{
  if(playTimer){stopPlay();return;}
  activeStep=0;
  function show(){const st=result.steps[activeStep];if(st.source!==null)selected=st.source;render();const cur=$('steps').querySelector('.current');$('steps').scrollTop=cur.offsetTop-$('steps').firstElementChild.offsetTop; }
  show();$('play').textContent='Ⅱ 暂停';$('play').setAttribute('aria-pressed','true');
  playTimer=setInterval(()=>{if(activeStep+1>=result.steps.length){stopPlay();return;}activeStep++;show();},650);
};
const prettyRows=rows=>'[\n'+rows.map(r=>'  '+JSON.stringify(r)).join(',\n')+'\n]';
function editor(){stopPlay();$('ruleText').value=prettyRows(s.rules);$('eventText').value=prettyRows(s.events);$('editError').textContent='';$('editor').showModal();}
$('edit').onclick=editor;$('editRules').onclick=editor;
$('apply').onclick=()=>{try{const next=validate({...s,rules:JSON.parse($('ruleText').value),events:JSON.parse($('eventText').value)});updated(next,0);$('editor').close();notify('已应用规则与事件。');}catch(e){$('editError').textContent='未应用。'+e.message;}};
$('save').onclick=()=>{
  const data={format:'chord-verdict/1',session:s,selected,output:result.output,comparison:pair};
  const link=document.createElement('a'),url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
  link.href=url;link.download='chord-verdict.json';link.click();setTimeout(()=>URL.revokeObjectURL(url),1500);notify('已导出规则、事件、主机输出和毫秒对照。');
};
$('open').onclick=()=>$('file').click();
$('file').onchange=async e=>{const f=e.target.files[0];if(!f)return;try{
  if(f.size>200000)throw Error('记录超过 200 KB。');
  const data=JSON.parse(await f.text());if(data.format && data.format!=='chord-verdict/1')throw Error('记录版本不受支持。');
  const input=validate(data.session||data);
  const clean={mode:input.mode,term:input.term,rules:input.rules.map(r=>({keys:[...r.keys],action:r.action})),events:input.events.map(({t,key,edge})=>({t,key,edge}))};
  updated(clean,Number.isInteger(data.selected)?data.selected:0);notify('已打开记录并重新计算裁决。');
}catch(err){notify('打开失败。'+err.message,true);}finally{e.target.value='';}};
function finishRecording(){
  if(!recording)return;const take=recording;recording=null;
  $('record').textContent='开始录制';$('pad').classList.remove('on');$('pad').textContent='录制键区 · 等待开始';
  if(take.events.length){updated({...s,events:take.events},0);notify('已录入 '+take.events.length+' 个实际边沿。'+(take.held.size?'结束时仍按住 '+[...take.held].join('、')+'。':''));}
  else notify('录制结束，未采集到支持的按键。');
}
$('record').addEventListener('pointerdown',e=>{if(recording)e.preventDefault();});
$('record').onclick=()=>{if(recording){finishRecording();return;}stopPlay();notify();recording={at:performance.now(),events:[],held:new Set()};$('record').textContent='结束录制';$('pad').classList.add('on');$('pad').textContent='正在录制 · 请在此键区按键';$('pad').focus();};
$('pad').onblur=finishRecording;
function capture(e){
  if(!recording||e.repeat||e.ctrlKey||e.metaKey||e.altKey)return;
  const k=({Escape:'Esc',' ':'Space'})[e.key]||(e.key.length===1?e.key.toUpperCase():e.key);
  if(!codes.includes(k))return;
  e.preventDefault();
  const down=e.type==='keydown',t=Math.round(performance.now()-recording.at);
  if(t>60000){finishRecording();return;}
  if(down===recording.held.has(k))return;
  if(down)recording.held.add(k);else recording.held.delete(k);
  recording.events.push({t,key:k,edge:down?'down':'up'});
  $('pad').textContent='已录 '+recording.events.length+' 个边沿 · '+k+(down?' ↓':' ↑')+' · '+stamp(t);
  if(recording.events.length>=128)finishRecording();
}
$('pad').onkeydown=capture;$('pad').onkeyup=capture;
render();new ResizeObserver(plot).observe($('chart').parentElement);

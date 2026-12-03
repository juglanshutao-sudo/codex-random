'use strict';
const logPanel=document.getElementById('logbook'),seek=document.getElementById('inspectTime');
const byId=id=>document.getElementById(id);
const eventNames={spill:'首次溢出',exceed:'末次超幅',settle:'末段起稳'};
const timing=t=>(t/TeaSim.HZ).toFixed(2)+' s';
let selectedLog=null;
function logSamples(log,where,limit){
  const s=log.trace[where];
  return '摆幅 '+pct(s.amp)+'（'+(s.amp>limit?'超限':'限内')+'）　余茶 '+pct(s.fill)+'　稳住 '+timing(s.quiet);
}
function drawLogChart(){
  if(!selectedLog||logPanel.hidden)return;
  const {level,current,prior}=selectedLog;
  const canvas=byId('logPlot'),box=canvas.getBoundingClientRect();
  if(!box.width)return;
  const dpr=Math.min(2,devicePixelRatio||1),w=box.width,h=box.height;
  canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr);
  const g=canvas.getContext('2d');g.setTransform(dpr,0,0,dpr,0,0);
  const left=37,right=w-9,top=12,bottom=h-23,end=current.trace.length-1;
  const peak=Math.max(...current.trace.map(s=>s.amp),...(prior?prior.trace.map(s=>s.amp):[]),level.limit);
  const ceiling=Math.max(.1,Math.ceil(peak*10)/10),x=t=>left+(right-left)*t/end,y=a=>bottom-(bottom-top)*a/ceiling;
  const line=(x1,y1,x2,y2,color,width=1)=>{g.strokeStyle=color;g.lineWidth=width;g.beginPath();g.moveTo(x1,y1);g.lineTo(x2,y2);g.stroke();};
  const drive=level.beats*TeaSim.BEAT;
  g.fillStyle='#e2e7d8';g.fillRect(x(drive),top,right-x(drive),bottom-top);
  g.font='10px monospace';g.fillStyle='#53695b';g.textAlign='right';g.fillText(Math.round(ceiling*100)+'%',left-4,top+4);g.fillText('0%',left-4,bottom+2);
  for(let t=0;t<=end;t+=TeaSim.BEAT)line(x(t),top,x(t),bottom,'#cdd0bb');
  for(const [t,label,align] of [[0,'0 s','left'],[drive,'观察窗','center'],[end,timing(end),'right']]){
    g.textAlign=align;g.fillStyle='#52675a';g.fillText(label,x(t),h-4);
  }
  g.setLineDash([2,3]);line(left,y(level.limit),right,y(level.limit),'#886c38',1.6);g.setLineDash([]);
  function curve(log,color,dash){
    g.setLineDash(dash);g.strokeStyle=color;g.lineWidth=dash.length?1.8:2.3;g.beginPath();
    log.trace.forEach((s,i)=>{if(i)g.lineTo(x(i),y(s.amp));else g.moveTo(x(i),y(s.amp));});g.stroke();g.setLineDash([]);
  }
  if(prior)curve(prior,'#a94c32',[6,4]);curve(current,'#1d5b4b',[]);
  const t=Number(seek.value);line(x(t),top-2,x(t),bottom+2,'#32463b');
  for(const [log,color] of [[prior,'#a94c32'],[current,'#1d5b4b']]){
    if(!log)continue;
    g.beginPath();g.fillStyle=color;g.strokeStyle='#fff6df';g.lineWidth=1.2;g.arc(x(t),y(log.trace[t].amp),3.8,0,Math.PI*2);g.fill();g.stroke();
  }
}
function inspectAt(t){
  const {level,current,prior}=selectedLog;
  seek.value=t;seek.setAttribute('aria-valuetext',timing(t));byId('inspectStamp').textContent=timing(t);
  byId('currentSample').textContent=logSamples(current,t,level.limit);
  byId('priorSample').textContent=prior?logSamples(prior,t,level.limit):'完成下一趟后，可在这里对读。';
  byId('logPlot').setAttribute('aria-label','两趟共用时间轴，当前 '+timing(t)+'，本趟 '+logSamples(current,t,level.limit)+(prior?'，上趟 '+logSamples(prior,t,level.limit):''));
  logPanel.querySelectorAll('[data-tick]').forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.tick)===t)));
  drawLogChart();
}
function goToTickButton(t,text,label){
  const b=document.createElement('button');b.textContent=text;b.dataset.tick=String(t);b.setAttribute('aria-label',label+'，'+timing(t));
  b.onclick=()=>inspectAt(t);return b;
}
function showRunLog(level,current,prior){
  selectedLog={level,current,prior};logPanel.hidden=false;
  logPanel.querySelector('.prev-key').hidden=!prior;
  seek.max=current.trace.length-1;
  byId('logLimit').textContent='摆幅限值 '+pct(level.limit);
  const beats=byId('changedBeats');beats.replaceChildren();
  if(prior){
    for(let i=0;i<level.beats;i++){
      const was=prior.seq[i]||0,now=current.seq[i]||0;
      if(was!==now)beats.append(goToTickButton(i*TeaSim.BEAT,'第 '+(i+1)+' 拍　'+labels[was]+' → '+labels[now],'改动第 '+(i+1)+' 拍，'+labels[was]+' 改为 '+labels[now]));
    }
    if(!beats.children.length)beats.textContent='两趟推力相同。';
  }else beats.textContent='完成一趟改谱试跑后，这里会列出改动拍。';
  const rows=byId('logEvents');rows.replaceChildren();
  for(const [name,log] of [['本趟',current],['上趟',prior]]){
    if(!log)continue;
    const row=document.createElement('tr'),head=document.createElement('th');head.scope='row';head.textContent=name;row.append(head);
    for(const [key,title] of Object.entries(eventNames)){
      const t=log.events[key],cell=document.createElement('td');
      if(t>=0)cell.append(goToTickButton(t,timing(t),name+title));
      else cell.textContent=key==='settle'?'未持续至终点':'未发生';
      row.append(cell);
    }
    rows.append(row);
  }
  inspectAt(level.beats*TeaSim.BEAT);
}
seek.addEventListener('input',()=>inspectAt(Number(seek.value)));
logPanel.addEventListener('keydown',e=>e.stopPropagation());
new ResizeObserver(drawLogChart).observe(byId('logPlot'));

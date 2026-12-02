import {files,readData,defaults,lamp,makePair,inspect,pack,unpack,csv,contributionTerms,contributionBands} from './color.mjs';
const $=id=>document.getElementById(id);
const format=(v,d=2)=>(Math.abs(v)<0.5*10**(-d)?0:v).toFixed(d);
const state={...defaults};
let rows,pair,probe=550,mode='reflectance',axis='X';
const notice=message=>{$('notice').textContent=message;};
function make() {pair=makePair(rows,state.reference,state.target,state.variant);}
function statusText(delta) {
  if(state.target===0||state.target===100) return '边界目标 · 两谱重合';
  return delta<=1e-6?'数值匹配 ≤ 10⁻⁶':'数值有差异';
}
function render() {
  $('target').value=state.target;$('ref').value=state.reference;$('mix').value=state.mix;$('adapted').checked=state.adapted;
  $('day').setAttribute('aria-pressed',state.mix===0);$('tung').setAttribute('aria-pressed',state.mix===100);
  const lampName=state.mix===0?'D65':state.mix===100?'A':(100-state.mix)+'% D65 + '+state.mix+'% A';
  $('boothLamp').textContent=lampName;$('mixture').textContent=lampName;
  $('variant').textContent='PAIR / '+String(state.variant).padStart(3,'0');
  const {samples,delta}=inspect(pair,lamp(rows,state.mix),state.adapted);
  $('difference').textContent=delta<=1e-6?'0.00':delta<.01?delta.toPrecision(3):format(delta,2);$('stateText').textContent=statusText(delta);
  $('stateDot').style.background=delta>1e-6?'#d7ef9e':'transparent';
  for(const [i,s] of samples.entries()){
    $('chip'+i).style.background=s.hex;
    $('chip'+i).setAttribute('aria-label','样片 '+(i+1)+'，屏幕近似 '+s.hex);
  }
  const labels=['X','Y','Z','L*','a*','b*'];
  $('readout').replaceChildren(...labels.map((label,i)=>{
    const tr=document.createElement('tr'), th=document.createElement('th');
    th.scope='row';th.textContent=label;tr.append(th);
    for(const s of samples) {
      const td=document.createElement('td');
      td.textContent=format(i<3?s.xyz[i]:s.lab[i-3],3);
      tr.append(td);
    }
    return tr;
  }));
  const clipping=samples.flatMap((s,i)=>s.clipped?[i+1]:[]);
  $('gamut').textContent='sRGB 近似 · '+(clipping.length?'样片 '+clipping.join('、')+' 超出色域，预览已裁剪。':'两片均在显示色域内。')+(samples[0].hex===samples[1].hex?' 两片 8 位预览均为 '+samples[0].hex.toUpperCase()+'。':' 数值读数保留原值。');
  renderPlot();
}
function signed(v) {
  if(Math.abs(v)<.0005) return '0.000';
  return (v>0?'+':'−')+Math.abs(v).toFixed(3);
}
function renderPlot() {
  const analyzing=mode==='bands';
  $('spectrumView').hidden=analyzing;$('bandView').hidden=!analyzing;
  $('spectrumMode').setAttribute('aria-pressed',!analyzing);$('bandMode').setAttribute('aria-pressed',analyzing);
  $('axis').value=axis;
  if(!analyzing) {graph();return;}
  const base=contributionTerms(pair,lamp(rows,state.reference==='D65'?0:100));
  const view=contributionTerms(pair,lamp(rows,state.mix));
  const values=contributionBands(base,view,'XYZ'.indexOf(axis));
  const maxShift=Math.max(...values.map(b=>Math.abs(b.shift)));
  $('refCol').textContent='参考 '+state.reference;
  const lines=values.map(b=>{
    const tr=document.createElement('tr');
    const label=document.createElement('th');label.scope='row';label.textContent=b.start+'–'+b.end;
    tr.append(label);
    for(const val of [b.base,b.current,b.shift]) {
      const td=document.createElement('td');td.textContent=signed(val);tr.append(td);
    }
    const cell=tr.lastElementChild, bar=document.createElement('i');
    const size=maxShift?Math.abs(b.shift)/maxShift*48:0;
    bar.setAttribute('aria-hidden','true');bar.style.width=size+'%';
    bar.className=b.shift<0?'negative':'positive';cell.append(bar);
    return tr;
  });
  $('bandRows').replaceChildren(...lines);
  for(const [id,key] of [['sumRef','base'],['sumView','current'],['sumShift','shift']]) {
    $(id).textContent=signed(values.reduce((s,b)=>s+b[key],0));
  }
  const peak=values.find(b=>Math.abs(b.shift)===maxShift);
  let explanation=peak.start+'–'+peak.end+' nm 对 Δ'+axis+' 的改变量最大（'+signed(peak.shift)+'）。各带改变量相加，即换灯引起的总变化。';
  if(maxShift<1e-12) {
    explanation='所选坐标的各波段贡献在这两种观测条件下相同。';
    if(state.mix===(state.reference==='D65'?0:100)) explanation='观测光与参考光一致。各波段贡献相互抵消，换灯改变量为零。';
    if(pair[0].every((v,i)=>v===pair[1][i])) explanation='两条反射谱重合，各波段的贡献差均为零。';
  }
  $('bandExplanation').textContent=explanation;
}
const NS='http://www.w3.org/2000/svg';
function el(name,attrs,content) {
  const node=document.createElementNS(NS,name);
  for(const [key,value] of Object.entries(attrs))node.setAttribute(key,value);
  if(content!==undefined)node.textContent=content;
  return node;
}
function graph() {
  const graph=$('graph'),width=Math.max(270,graph.clientWidth),height=graph.clientHeight;
  const left=31,right=width-13,top=9,bottom=height-23;
  graph.setAttribute('viewBox','0 0 '+width+' '+height);
  const x=w=>left+(w-360)/470*(right-left),y=v=>bottom-v*(bottom-top);
  const nodes=[];
  for(const v of [0,.25,.5,.75,1]) {
    nodes.push(el('line',{x1:left,y1:y(v),x2:right,y2:y(v),stroke:'#dce2d6'}));
    nodes.push(el('text',{x:left-6,y:y(v)+4,'text-anchor':'end'},String(v*100)));
  }
  for(const w of [360,450,550,650,750,830]) {
    nodes.push(el('line',{x1:x(w),x2:x(w),y1:top,y2:bottom,stroke:'#e5e9df','stroke-dasharray':'2 4'}));
    nodes.push(el('text',{x:x(w),y:height-4,'text-anchor':'middle'},String(w)));
  }
  const colors=['#00775c','#aa4823'];
  for(const [i,r] of pair.entries()) {
    const p=r.map((v,j)=>(j?'L':'M')+x(j+360).toFixed(2)+' '+y(v).toFixed(2)).join(' ');
    nodes.push(el('path',{d:p,fill:'none',stroke:colors[i],'stroke-width':2.5,'stroke-dasharray':i?'6 4':'none','stroke-linejoin':'round'}));
  }
  nodes.push(el('line',{x1:x(probe),x2:x(probe),y1:top,y2:bottom,stroke:'#435747','stroke-dasharray':'3 3'}));
  for(const [i,r] of pair.entries()) {
    nodes.push(el('circle',{cx:x(probe),cy:y(r[probe-360]),r:3.5,fill:colors[i],stroke:'white','stroke-width':1.2}));
    $('r'+i).textContent='样片 '+(i+1)+' · '+format(r[probe-360]*100,2)+'%';
  }
  $('probeValue').textContent=probe+' nm';$('probe').value=probe;
  graph.replaceChildren(...nodes);
}
function download(name,body,type) {
  const url=URL.createObjectURL(new Blob([body],{type})),a=document.createElement('a');
  a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
async function start() {
  rows=readData(await Promise.all(files.map(async file=>{
    const result=await fetch('data/'+file);
    if(!result.ok)throw Error('无法读取离线 CIE 数据');
    return result.text();
  })));
  for(let n=0;n<=100;n++){
    const option=document.createElement('option');option.value=n;option.textContent=n+'%';$('target').append(option);
  }
  make();render();
  $('spectrumMode').onclick=()=>{mode='reflectance';notice('');renderPlot();};
  $('bandMode').onclick=()=>{mode='bands';notice('');renderPlot();};
  $('axis').onchange=e=>{axis=e.target.value;renderPlot();};
  const updateMix=value=>{state.mix=value;render();};
  $('mix').oninput=e=>updateMix(+e.target.value);$('day').onclick=()=>updateMix(0);$('tung').onclick=()=>updateMix(100);
  $('ref').onchange=e=>{state.reference=e.target.value;state.mix=state.reference==='D65'?0:100;make();render();notice('已按 '+state.reference+' 重新制片，并切回参考光。');};
  $('target').onchange=e=>{state.target=+e.target.value;make();render();};
  $('new').onclick=()=>{state.variant=state.variant%999999+1;make();render();notice('已生成样片组 '+state.variant+'。');};
  $('adapted').onchange=e=>{state.adapted=e.target.checked;render();};
  $('probe').oninput=e=>{probe=+e.target.value;graph();};
  const pick=e=>{
    const rect=$('graph').getBoundingClientRect();
    probe=Math.max(360,Math.min(830,360+Math.round(470*(e.clientX-rect.left-31)/(rect.width-44))));graph();
  };
  $('graph').onpointerdown=e=>{pick(e);$('graph').setPointerCapture(e.pointerId);};
  $('graph').onpointermove=e=>{if($('graph').hasPointerCapture(e.pointerId))pick(e);};
  new ResizeObserver(()=>{if(mode==='reflectance')graph();}).observe($('graph'));
  $('save').onclick=()=>{download('metamer-pair-'+state.variant+'.json',JSON.stringify({...pack(state,pair),probe_nm:probe,plot:{mode,axis}},null,2),'application/json');notice('已导出实验 JSON，可通过“打开实验”恢复。');};
  $('csv').onclick=()=>{download('metamer-spectra-'+state.variant+'.csv',csv(rows,pair,state),'text/csv;charset=utf-8');notice('已导出 471 行光谱数据。');};
  $('open').onclick=()=>$('loadfile').click();
  $('loadfile').onchange=async e=>{
    const file=e.target.files[0];if(!file)return;
    try {
      if(file.size>200000)throw Error('文件过大，请选择小于 200 KB 的实验 JSON');
      const obj=JSON.parse(await file.text());
      const opened=unpack(obj,rows), nextProbe=obj.probe_nm??550;
      if(!Number.isInteger(nextProbe)||nextProbe<360||nextProbe>830)throw Error('波长探针超出范围');
      const nextPlot=obj.plot??{mode:'reflectance',axis:'X'};
      if(!['reflectance','bands'].includes(nextPlot.mode)||!['X','Y','Z'].includes(nextPlot.axis))throw Error('光谱视图设置无效');
      Object.assign(state,opened.state);pair=opened.pair;probe=nextProbe;mode=nextPlot.mode;axis=nextPlot.axis;render();notice('已恢复实验、反射光谱和观测设置。');
    }catch(error){notice('打开失败。'+(error instanceof SyntaxError?'文件不是有效 JSON。':error.message));}
    e.target.value='';
  };
}
start().catch(e=>{notice(e.message+'。请从本地 HTTP 服务启动灯箱。');document.querySelectorAll('button,input,select').forEach(v=>v.disabled=true);});

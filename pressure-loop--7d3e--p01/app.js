const $=id=>document.getElementById(id);
const demo='reference,up,down\n0,0.12,0.26\n20,20.36,20.79\n40,40.47,41.19\n60,60.36,61.22\n80,80.29,80.76\n100,100.26,100.28';
const fmt=n=>n===0?'0':String(Number(n.toPrecision(5)));
let last=null, sample=false;
function blank(message,error=false) {
  last=null; $('export').disabled=true; $('status').textContent=message; $('status').toggleAttribute('data-error',error);
  for(const id of ['e-at','g-at','chart','details','rows']) $(id).replaceChildren();
  $('e-m').textContent=$('g-m').textContent='—';$('caption').textContent='测点明细';
}
function plot(r,len,unit){
  const s=$('chart'), N='http://www.w3.org/2000/svg';
  const add=(name,a,t)=>{const el=document.createElementNS(N,name); for(const [k,v] of Object.entries(a))el.setAttribute(k,v); if(t)el.textContent=t;s.append(el);};
  s.replaceChildren();
  const m=Math.max(len,r.maxError.value)||r.span*.01||Number.MIN_VALUE;
  const x=v=>70+(v-r.rows[0].x)/r.span*464, y=v=>133-v/m*103;
  add('rect',{x:70,y:y(len),width:464,height:Math.max(0,y(-len)-y(len)),fill:'#eee4d6'});
  for(let i=-2;i<=2;i++){const v=m*(i/2), at=y(v);add('line',{x1:70,x2:534,y1:at,y2:at,stroke:i===0?'#574a40':'#dbd0c3'});add('text',{x:65,y:at+4,'text-anchor':'end','font-size':14,fill:'#61574e'},fmt(v));}
  for(let i=0;i<=4;i++){const v=r.rows[0].x+r.span*(i/4), at=x(v);add('text',{x:at,y:253,'text-anchor':'middle','font-size':14,fill:'#61574e'},fmt(v));}
  add('text',{x:70,y:18,'font-size':14,fill:'#61574e'},'示值误差 / '+unit);
  add('text',{x:302,y:275,'font-size':14,'text-anchor':'middle',fill:'#61574e'},'参考压力 / '+unit);
  const q=r.rows.find(a=>a.x===r.maxGap.at);
  add('line',{x1:x(q.x),x2:x(q.x),y1:y(q.eu),y2:y(q.ed),stroke:'#534437','stroke-width':5,opacity:.42});
  for(const [key,color] of [['eu','#a63b1e'],['ed','#006b68']]){
    const a={points:r.rows.map(row=>x(row.x)+','+y(row[key])).join(' '),stroke:color,fill:'none','stroke-width':2.3};
    if(key==='ed')a['stroke-dasharray']='5 4';add('polyline',a);
    for(const row of r.rows){const cx=x(row.x),cy=y(row[key]);if(key==='eu')add('circle',{cx,cy,r:3.7,fill:color});
    else add('path',{d:['M',cx,cy-4,'L',cx+4,cy,cx,cy+4,cx-4,cy,'Z'].join(' '),fill:color});}
  }
}
function run(){
  blank('');
  const unit=$('unit').value,e=$('err').valueAsNumber,g=$('gap').valueAsNumber;
  try{
    const r=analyze($('raw').value,$('err').value,$('gap').value);
    for(const [id,k] of [['e','maxError'],['g','maxGap']]){
      const q=r[k];$(id+'-m').textContent=fmt(q.percent)+'%';$(id+'-at').textContent=fmt(q.value)+' '+unit+' @ '+fmt(q.at)+' '+unit;
    }
    plot(r,e/100*r.span,unit);
    $('status').textContent=(sample?'合成示例':'用户输入')+' · '+r.rows.length+' 个配对点。示值误差超阈值 '+r.overError+' 点，方向差超阈值 '+r.overGap+' 点。';
    $('details').textContent='两端（降程−升程）：'+r.endpointOffsets.map(n=>fmt(n)+' '+unit).join(' / ')+'。若端点不闭合，请留意零点漂移、未稳定等可能，勿把全部方向差都归因于滞回。';
    $('caption').textContent='测点明细 / '+unit+' · 参考跨度 '+fmt(r.span)+' '+unit;
    for(const row of r.rows){const tr=document.createElement('tr');for(const n of [row.x,row.eu,row.ed,row.gap]){const td=document.createElement('td');td.textContent=fmt(n);tr.append(td);} $('rows').append(tr);}
    last={r,unit,sample};$('export').disabled=false;
  }catch(err){blank(err.message,true);}
}
$('form').onsubmit=ev=>{ev.preventDefault();run();};
$('form').addEventListener('input',ev=>{if(ev.target===$('raw'))sample=false;blank('输入已修改，请重新分析。');});
function loadExample(){$('raw').value=demo;$('unit').value='kPa';$('err').value='1';$('gap').value='0.6';sample=true;run();}
$('example').onclick=loadExample;
$('export').onclick=()=>{
  if(!last)return;
  const {r,unit,sample}=last;
  const csv='dataset,unit,reference,up,down,error_up,error_down,direction_gap,reference_span\n'+r.rows.map(q=>[sample?'synthetic':'user',unit,q.x,q.up,q.down,q.eu,q.ed,q.gap,r.span].join(',')).join('\n')+'\n';
  const url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='pressure-loop.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
};
loadExample();

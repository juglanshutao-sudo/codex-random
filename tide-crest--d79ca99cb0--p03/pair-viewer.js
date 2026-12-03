'use strict'
const el=id=>document.getElementById(id)
let run
function draw(){
  const p=run, svg=el('chart'), w=svg.clientWidth,h=svg.clientHeight
  const center=3*Tide.T,lo=-120,hi=175, left=43,right=12,top=22,bottom=25
  const x=m=>left+(m-lo)/(hi-lo)*(w-left-right)
  const y=v=>top+(1.3-v)/(1.3+.05)*(h-top-bottom)
  const text=(xx,yy,str,anchor='start')=>'<text x="'+xx+'" y="'+yy+'" text-anchor="'+anchor+'" font-size="10" font-family="monospace, Noto Sans CJK SC" fill="#445f63">'+str+'</text>'
  const line=(fn,color,dash)=>'<path d="'+Array.from({length:296},(_,i)=>(i?'L':'M')+x(lo+i).toFixed(1)+' '+y(fn(center+lo+i)).toFixed(1)).join(' ')+'" stroke="'+color+'" stroke-width="2.2" stroke-dasharray="'+dash+'" fill="none"/>'
  let out='<title>同一组观测下的两条真实潮面</title><rect x="'+x(25)+'" y="'+top+'" width="'+(x(145)-x(25))+'" height="'+(h-top-bottom)+'" fill="#e7ede5"/>'
  out+=text(1,12,'潮位 / m')
  for(const v of [0,.3,.6,.9,1.2])out+='<path d="M'+left+' '+y(v)+'H'+(w-right)+'" stroke="#d3ddd4"/>'+text(left-6,y(v)+3,v.toFixed(1),'end')
  for(const m of [-100,-50,0,50,100,150])out+=text(x(m),h-5,m,'middle')
  out+=line(p.waterB,'#ad552f','')+line(p.waterA,'#2f787a','5 4')
  for(const r of p.rowsA.filter(s=>s.t>=center+lo && s.t<=center+hi))out+='<circle cx="'+x(r.t-center)+'" cy="'+y(r.h)+'" r="3.6" fill="white" stroke="#143f49" stroke-width="1.6"/>'
  svg.innerHTML=out
}
function update(save){
  const n=Number(el('pulse').value)
  run=TidePair(n)
  const s=run.results, cls=b=>b?'双峰':'单峰'
  el('value').textContent=n.toFixed(2)+' m'
  el('classes').textContent=cls(s.aDouble)+' / '+cls(s.bDouble)
  el('fits').textContent=cls(s.fitADouble)+' / '+cls(s.fitBDouble)
  el('sample-diff').textContent=(s.sampleDifferenceM*1000)+' mm'
  el('fit-diff').textContent=(s.predictionDifferenceM*1000)+' mm'
  el('interpret').textContent=s.aDouble!==s.bDouble?'脉冲使第二次高潮达到 15 mm 回落和 30 分钟间隔门槛。同一回归方法两次收到完全相同的时间与潮位，均报单峰。':'两条真值在本实验的判读门槛下都为单峰。提高脉冲幅值，观察峰间回落。'
  if(save)history.replaceState(null,'','#pulse='+n.toFixed(2))
  draw()
}
function restore(){
  const raw=new URLSearchParams(location.hash.slice(1)).get('pulse'),n=Number(raw)
  el('pulse').value=raw!==null && raw.trim()!=='' && Number.isFinite(n) && n>=0 && n<=.5?n:.35
  update(false)
}
el('pulse').addEventListener('input',()=>update(true))
window.addEventListener('hashchange',restore)
restore()
new ResizeObserver(draw).observe(el('chart'))

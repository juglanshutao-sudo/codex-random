'use strict'
const el=id=>document.getElementById(id)
let method='quadratic', zoom=true, current
function restore() {
  el('ratio').value=Tide.defaults.b
  el('cadence').value=Tide.defaults.cadence
  el('gap').checked=true
  method='quadratic'
  const qs=new URLSearchParams(location.hash.slice(1))
  const b=Number(qs.get('b')), cadence=Number(qs.get('step'))
  if (b>=.12 && b<=.48) el('ratio').value=b
  if ([15,45,75].includes(cadence)) el('cadence').value=cadence
  if (['0','1'].includes(qs.get('gap'))) el('gap').checked=qs.get('gap')==='1'
  el('anomaly').checked=qs.get('surge')==='1'
  if (Tide.METHODS.includes(qs.get('method'))) method=qs.get('method')
  zoom=qs.get('zoom')!=='0'
}
function update(persist=true) {
  const p={b:+el('ratio').value,cadence:+el('cadence').value,gap:el('gap').checked?120:0,anomaly:el('anomaly').checked}
  current=Tide.run(p)
  const s=current.methods[method].score, ps=s.pairs
  for (const b of el('method').children) b.setAttribute('aria-pressed',b.dataset.id===method)
  el('ratio-out').value=p.b.toFixed(2)
  const actualDouble=Tide.hasDouble(current.actual,3), estimatedDouble=Tide.hasDouble(current.methods[method].events,3)
  const verdict=estimatedDouble ? (actualDouble?'正确报双峰':'误报双峰') : (actualDouble?'漏报双峰':'正确报单峰')
  el('status').textContent=actualDouble?'真值 · 双高潮':'真值 · 未达双峰门槛'
  el('verdict').textContent=Tide.names[method]+' · '+verdict
  el('verdict').classList.toggle('warning',actualDouble!==estimatedDouble)
  el('double').textContent=verdict
  document.querySelector('.fit-line').hidden=!current.methods[method].fn
  el('miss').textContent=s.miss+' / '+s.extra
  const mean=fn=>ps.length ? (ps.reduce((a,q)=>a+fn(q),0)/ps.length).toFixed(1) : '—'
  el('mae').innerHTML=mean(q=>Math.abs(q.truth.t-q.pred.t))+' <small>min</small>'
  el('height').innerHTML=mean(q=>1000*Math.abs(q.truth.h-q.pred.h))+' <small>mm</small>'
  el('interpret').textContent='三周期内共 '+current.actual.length+' 个真值极值，'+Tide.names[method]+' 命中 '+ps.length+' 个。断测时段内有 '+s.gapTruth+' 个真值极值，匹配 '+s.gapTruthMatched+' 个，其中估算时刻也在缺口内的有 '+s.gapBothInside+' 个。'
  el('support').textContent=(p.gap?'阴影为已知断测时段':'全程在线')+' · 原始观测含 6 mm 标准差噪声'
  el('zoom').textContent=zoom?'查看整周期':'放大峰顶';el('zoom').setAttribute('aria-pressed',zoom)
  if (persist) {
    const qs=new URLSearchParams({b:p.b.toFixed(2),step:p.cadence,gap:+!!p.gap,surge:+p.anomaly,method,zoom:+zoom})
    history.replaceState(null,'','#'+qs)
  }
  draw()
}
function draw() {
  if (!current) return
  const svg=el('chart'), width=svg.clientWidth,height=svg.clientHeight, pad={l:43,r:12,t:21,b:24}
  const {p,rows,methods}=current, center=3*Tide.T, half=zoom?145:Tide.T/2
  const lo=center-half, hi=center+half
  const truth=Tide.dense(t=>Tide.sea(t,p),lo,hi,1)
  const selected=methods[method], visible=rows.filter(r=>r.t>=lo && r.t<=hi)
  const curve=selected.fn ? Tide.dense(selected.fn,lo,hi,1) : []
  const levels=[...truth,...visible,...curve].map(r=>r.h)
  const min=Math.min(...levels),max=Math.max(...levels), extra=Math.max(.01,.1*(max-min))
  const ymin=min-extra, ymax=max+extra, w=width-pad.l-pad.r,h=height-pad.t-pad.b
  const x=t=>pad.l+(t-lo)/(hi-lo)*w, y=v=>pad.t+(ymax-v)/(ymax-ymin)*h
  const path=ar=>ar.map((r,i)=>(i?'L':'M')+x(r.t).toFixed(2)+' '+y(r.h).toFixed(2)).join(' ')
  let out='<title id="charttitle">第三周期潮位剖面</title><desc id="chartdesc">'+el('status').textContent+'，'+el('double').textContent+'，当前采用'+Tide.names[method]+'。</desc><defs><clipPath id="clip"><rect x="'+pad.l+'" y="'+pad.t+'" width="'+w+'" height="'+h+'"/></clipPath><pattern id="hatch" width="7" height="7" patternUnits="userSpaceOnUse"><path d="M-2 2L2 -2 M0 7L7 0 M5 9L9 5" stroke="#ccd5cb" stroke-width="1"/></pattern></defs>'
  const txt=(xx,yy,t,align='start',fill='#52696d')=>'<text x="'+xx+'" y="'+yy+'" text-anchor="'+align+'" font-family="monospace, Noto Sans CJK SC" font-size="10" fill="'+fill+'">'+t+'</text>'
  out+=txt(1,12,'潮位 / m')
  for(let k=0;k<=4;k++){
    const v=ymin+(ymax-ymin)*k/4, yy=y(v)
    out+='<path d="M'+pad.l+' '+yy+'h'+w+'" stroke="#d6ded8"/>'+txt(pad.l-5,yy+3,v.toFixed(2),'end')
  }
  for(let hour=zoom?-2:-6;hour<=(zoom?2:6);hour+=(zoom?1:2)){
    const xx=x(center+60*hour)
    out+='<path d="M'+xx+' '+pad.t+'v'+h+'" stroke="#e0e5dd"/>'+txt(xx,height-4,(hour>0?'+':'')+hour,'middle')
  }
  out+='<g clip-path="url(#clip)">'
  if (p.gap) {
    const [a,b]=Tide.gapBounds(p)
    out+='<rect x="'+x(a)+'" y="'+pad.t+'" width="'+(x(b)-x(a))+'" height="'+h+'" fill="url(#hatch)"/>'
  }
  if (curve.length) out+='<path d="'+path(curve)+'" stroke="#b75b34" stroke-width="2" fill="none"/>'
  out+='<path d="'+path(truth)+'" stroke="#38787a" stroke-width="2.3" stroke-dasharray="5 4" fill="none"/>'
  for (const r of visible) out+='<circle cx="'+x(r.t)+'" cy="'+y(r.h)+'" r="3.2" fill="#fff" stroke="#164958" stroke-width="1.7"/>'
  for(const r of selected.events.filter(r=>r.t>=lo && r.t<=hi)){
    const xx=x(r.t),yy=y(r.h)
    out+='<path d="M'+xx+' '+(yy-5)+'l5 5 -5 5 -5 -5Z" fill="#b45731" stroke="#fffbef" stroke-width="1"/>'
  }
  svg.innerHTML=out+'</g>'
}
for (const id of Tide.METHODS) {
  const b=document.createElement('button');b.textContent=Tide.names[id];b.dataset.id=id
  b.addEventListener('click',()=>{method=id;update()});el('method').append(b)
}
for(const id of ['ratio','cadence','gap','anomaly']) el(id).addEventListener('input',()=>update())
el('zoom').addEventListener('click',()=>{zoom=!zoom;update()})
restore();update(false)
new ResizeObserver(draw).observe(el('chart'))

document.querySelector('a[href="#evidence"]').addEventListener('click', event=>{
  event.preventDefault()
  el('evidence').focus({preventScroll:true})
  el('evidence').scrollIntoView()
})
window.addEventListener('hashchange',()=>{if(location.hash!=='#evidence'){restore();update(false)}})

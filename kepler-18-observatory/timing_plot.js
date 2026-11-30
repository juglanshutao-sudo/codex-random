(function () {
  'use strict';
  const data = JSON.parse(document.getElementById('timing-data').textContent);
  const canvas = document.getElementById('timing-canvas');
  const raw = document.getElementById('timing-raw');
  const context = canvas.getContext('2d');
  const colors = {c: '#22685e', d: '#a3402a'};
  const bins = data.comparison.bins;
  const start = data.comparison.origin_bkjd;
  const end = Math.max(...Object.values(data.series).map(s => s.time_range_bkjd[1]));
  const checkboxReadout = document.getElementById('timing-view');
  const chartLabel = '凌星时刻偏差（分钟）';

  function line(x1,y1,x2,y2) {
    context.beginPath();
    context.moveTo(x1,y1);
    context.lineTo(x2,y2);
    context.stroke();
  }
  function marker(planet,x,y,radius) {
    context.beginPath();
    if (planet === 'c') context.arc(x,y,radius,0,2*Math.PI);
    else context.rect(x-radius,y-radius,radius*2,radius*2);
    context.fill();
  }
  function draw() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (w < 60 || h < 80) return;
    const ratio = Math.min(window.devicePixelRatio || 1, 3);
    canvas.width = Math.round(w*ratio); canvas.height = Math.round(h*ratio);
    context.setTransform(ratio,0,0,ratio,0,0);
    const left = w < 480 ? 34 : 48, right = w-9, top=36, bottom=h-46;
    const x = t => left+(t-start)/(end-start)*(right-left);
    const y = m => (top+bottom)/2-m/20*(bottom-top);
    context.fillStyle = '#56645d';
    context.font = '12px system-ui, sans-serif';
    context.textAlign='left'; context.fillText(chartLabel,4,17);
    context.font='11px ui-monospace,monospace';
    for (const v of [-10,-5,0,5,10]) {
      context.strokeStyle = v === 0 ? '#7d897e' : '#dfe1d6';
      context.lineWidth = v === 0 ? 1.25 : 0.8;
      line(left,y(v),right,y(v));
      context.fillStyle='#56645d';context.textAlign='right';
      context.fillText(v>0?'+'+v:String(v),left-7,y(v)+4);
    }
    for (let day=250;day<end;day+=w<540?500:250) {
      context.textAlign='center';context.fillText(String(day),x(day),bottom+16);
    }
    context.font='12px system-ui,sans-serif';context.textAlign='center';
    context.fillText('观测时间（BKJD，天）',(left+right)/2,h-6);
    for (const key of ['c','d']) {
      const series = data.series[key];
      if (raw.checked) {
        context.fillStyle=colors[key]; context.globalAlpha=0.34;
        for (const e of series.events) marker(key,x(e.time_bkjd),y(e.oc_min),2.1);
        context.globalAlpha=1;
      }
      context.strokeStyle=colors[key];context.fillStyle=colors[key];context.lineWidth=1.5;
      let previous=null;
      for(const bin of bins) {
        const value=bin[key], xx=x(bin.mid_bkjd), yy=y(value.oc_min);
        if(previous && bin.start_bkjd-previous.end_bkjd<0.01)
          line(x(previous.mid_bkjd),y(previous[key].oc_min),xx,yy);
        context.globalAlpha=0.65;
        line(xx,y(value.oc_min-value.sigma_min),xx,y(value.oc_min+value.sigma_min));
        context.globalAlpha=1;
        marker(key,xx,yy,key==='c'?3.8:3.1);
        previous=bin;
      }
    }
    checkboxReadout.textContent=raw.checked?'已显示单次测量和分组均值':'当前显示分组均值';
  }
  raw.addEventListener('change',draw);
  if(window.ResizeObserver) new ResizeObserver(draw).observe(canvas);
  else window.addEventListener('resize',draw);
  draw();
})();

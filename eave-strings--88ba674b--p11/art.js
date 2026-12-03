const Art = (() => {
  function brush(canvas){
    const rect=canvas.getBoundingClientRect(), ratio=window.devicePixelRatio||1;
    const w=Math.max(1,Math.round(rect.width*ratio)),h=Math.max(1,Math.round(rect.height*ratio));
    if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
    const ctx=canvas.getContext('2d');ctx.setTransform(ratio,0,0,ratio,0,0);return [ctx,rect.width,rect.height];
  }
  function plate(c,w,h,score,trace,legend=true){
    c.fillStyle='#192a29';c.fillRect(0,0,w,h);
    const x0=20, x1=w-20, ytop=45,ybase=h*.78;
    const width=x1-x0;
    c.lineWidth=.6;
    for(let i=0;i<=19;i++){
      const x=x0+i/19*width;c.strokeStyle=i%4?'#2c3b37':'#405047';
      c.beginPath();c.moveTo(x,ytop);c.lineTo(x,h-47);c.stroke();
    }
    for(let i=0;i<5;i++){
      const y=ytop+i/4*(h-38-ytop);c.strokeStyle='#32433d';
      c.beginPath();c.moveTo(x0,y);c.lineTo(x1,y);c.stroke();
    }
    // Each etched contour belongs to the actual envelope and selected partial.
    for(let k=3;k>=0;k--){
      if(score.solo!==undefined&&score.solo!==k)continue;
      const base=ybase-k*(h*.055);const col=Eave.COLORS[k];
      for(let line=0;line<26;line++){
        const f=line/25;c.strokeStyle=col;c.globalAlpha=.28+.45*Math.sin(f*Math.PI);c.lineWidth=.62;
        c.beginPath();
        for(let n=0;n<=260;n++){
          const frac=n/260,t=frac*19, idx=Math.min(trace.length-1,Math.floor(t*20));
          const a=trace[idx],b=trace[Math.min(trace.length-1,idx+1)],mix=t*20-Math.floor(t*20);
          const energy=a.levels[k]+(b.levels[k]-a.levels[k])*mix;
          const x=x0+width*frac;
          const lift=Math.pow(energy,.68)*h*.55;
          const tremor=(.09+energy)*Math.sin((frac*8+f*1.3+k*.23)*Math.PI)*h*.055;
          const y=base+(f-.5)*h*.038-lift*(.12+.95*f)+tremor+
            energy*h*.026*Math.sin(frac*32+f*2+a.partials[k]*.2);
          if(n)c.lineTo(x,y);else c.moveTo(x,y);
        }
        c.stroke();
      }
    }
    c.globalAlpha=1;c.fillStyle='#e4e3cc';c.textAlign='left';
    c.font='12px "Noto Sans CJK SC", sans-serif';c.fillText('泛 音 轨 迹',x0,26);
    c.font='10px monospace';c.fillStyle='#aebfb0';c.textAlign='right';c.fillText('0 — 19 s',x1,26);
    c.fillStyle='#c9d5c9';c.font='12px monospace';
    for(const sec of [0,4,8,12,16,19]){
      c.textAlign=sec===0?'left':sec===19?'right':'center';
      c.fillText(sec+'s',x0+width*sec/19,h-(legend?36:17));
    }
    if(!legend){c.textAlign='left';return;}
    const names=['杉','竹','桐','松'];
    c.font='12px "Noto Sans CJK SC", sans-serif';c.textAlign='left';
    let x=x0;
    for(let i=0;i<4;i++){if(score.solo!==undefined&&score.solo!==i)continue;c.fillStyle=Eave.COLORS[i];c.fillRect(x,h-20,12,2);c.fillText(names[i],x+17,h-16);x+=Math.min(61,width/4.3);}
    if(w>480){c.textAlign='right';c.font='10px monospace';c.fillStyle='#b8c8ba';c.fillText('WIND / HARMONICS',x1,h-16);}
    c.textAlign='left';
  }
  function editor(canvas,score,mode,cell,time){
    const [c,w,h]=brush(canvas);
    const ys=score.wind.map(p=>(1-(mode==='angle'?p[1]/360:p[0]))*(h-8)+4);
    c.fillStyle='#e9e7dc';c.fillRect(0,0,w,h);
    c.strokeStyle='#c8c8b9';c.lineWidth=.65;
    for(let i=0;i<=16;i++){c.beginPath();c.moveTo(w*i/16,0);c.lineTo(w*i/16,h);c.stroke();}
    for(let i=0;i<5;i++){c.beginPath();c.moveTo(0,4+i*(h-8)/4);c.lineTo(w,4+i*(h-8)/4);c.stroke();}
    const path=new Path2D();
    const seams=[];
    path.moveTo(0,ys[0]);
    for(let i=1;i<ys.length;i++){
      const x0=(i-1)*w/(ys.length-1),x=i*w/(ys.length-1);
      if(mode!=='angle'){path.lineTo(x,ys[i]);continue;}
      const a=score.wind[i-1][1],b=score.wind[i][1];
      const delta=Eave.arc(a,b)+360*(score.turns?.[i-1]||0);
      const unwrapped=a+delta;
      if(Math.abs(unwrapped-b)>.01){
        const top=delta>0,edge=top?360:0;
        const seam=delta?x0+(x-x0)*(edge-a)/delta:x0;
        const before=top?4:h-4,after=top?h-4:4;
        path.lineTo(seam,before);path.moveTo(seam,after);seams.push(seam);
      }
      path.lineTo(x,ys[i]);
    }
    if(mode!=='angle'){
      const fill=new Path2D(path);fill.lineTo(w,h);fill.lineTo(0,h);fill.closePath();c.fillStyle='#d7be9e';c.fill(fill);
    }
    c.lineWidth=2.3;c.strokeStyle=mode==='angle'?'#315e57':'#9b442b';c.stroke(path);
    if(mode==='angle'){
      c.fillStyle='#315e57';
      for(const x of seams){for(const y of [4,h-4]){c.beginPath();c.arc(x,y,2.5,0,Math.PI*2);c.fill();}}
    }
    if(time>0&&time<=Eave.DURATION){
      const x=w*time/Eave.DURATION;c.save();c.strokeStyle='#263c3a';c.setLineDash([4,3]);c.lineWidth=1.3;
      c.beginPath();c.moveTo(x,0);c.lineTo(x,h);c.stroke();c.restore();
    }
    c.fillStyle=mode==='angle'?'#315e57':'#9b442b';c.beginPath();c.arc(cell*w/96,ys[cell],4,0,Math.PI*2);c.fill();
  }
  return {brush,plate,editor};
})();

/* Original procedural linocut landscapes. All decoration has a fixed seed. */
(function () {
  const palettes=[
    ['#9ab3a4','#e9cc91','#f1a86f','#899f85','#587c6c','#355d52','#22493f'],
    ['#afb1aa','#eac390','#e99766','#a0a089','#767f6d','#565d51','#373e35'],
    ['#7e929e','#ceb2a9','#e9a885','#7c9390','#586e75','#384f5b','#263e48']
  ];
  function landscape(ctx,w,h,stage) {
    let seed=1781+stage*641;
    function random(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
    const p=palettes[stage], col=(s)=>{ctx.fillStyle=s;ctx.strokeStyle=s;};
    function fill(poly,c) {col(c);ctx.beginPath();poly.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.closePath();ctx.fill();}
    function line(points,c,l=1){ctx.strokeStyle=c;ctx.lineWidth=l;ctx.beginPath();points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.stroke();}
    const grad=ctx.createLinearGradient(0,0,0,h);grad.addColorStop(0,p[0]);grad.addColorStop(.58,p[1]);grad.addColorStop(.82,p[2]);grad.addColorStop(1,p[4]);ctx.fillStyle=grad;ctx.fillRect(0,0,w,h);
    // The setting sun loses strips of light in the sea mist.
    const sx=w*(.7-stage*.09),sy=h*(.47+stage*.035),radius=h*.13;
    ctx.save();ctx.beginPath();ctx.arc(sx,sy,radius,0,2*Math.PI);ctx.clip();col('#ffecc0');ctx.fillRect(sx-radius,sy-radius,radius*2,radius*2);
    for(let i=0;i<13;i++){col(i%3?p[1]:p[2]);ctx.globalAlpha=.33;ctx.fillRect(sx-radius,sy+radius*(i/9-.33),radius*2,1+i/7);}ctx.restore();
    for(let i=0;i<68;i++){const x=random()*w,y=random()*h*.75;ctx.globalAlpha=.08+random()*.12;line([[x,y],[x+(7+random()*82)*w/900,y]],i%2?'#fff6df':p[4],.65);}ctx.globalAlpha=1;
    for(let k=0;k<3;k++){const hill=[];let drift=0;for(let i=-10;i<w+10;i+=5){drift=.87*drift+(random()-.5)*h*.011;hill.push([i,h*(.71+k*.055+.032*Math.sin(i/w*9+k*1.3)+.016*Math.cos(i/w*19-k))+drift]);}fill([...hill,[w,h],[0,h]],p[3+k]);}
    if(stage===1){
      const x=w*.66,b=h*.86;col(p[5]);ctx.fillRect(x-h*.023,b-h*.19,h*.046,h*.19);fill([[x-h*.06,b-h*.22],[x-h*.047,b-h*.13],[x+h*.047,b-h*.13],[x+h*.06,b-h*.22]],p[6]);fill([[x-h*.065,b-h*.22],[x,b-h*.256],[x+h*.065,b-h*.22]],p[5]);
      for(let i=0;i<5;i++){let a=w*(.12+i*.109);fill([[a,b],[a,b-h*.1],[a+w*.095,b-h*.145],[a+w*.095,b]],p[6]);col(p[2]);for(let j=0;j<3;j++)ctx.fillRect(a+w*(.015+j*.021),b-h*.073,w*.008,h*.014);}
    }
    if(stage===2){
      const x=w*.76,b=h*.81;fill([[x-h*.115,b-h*.014],[x+h*.13,b-h*.014],[x+h*.07,b+h*.034],[x-h*.07,b+h*.034]],p[6]);col(p[5]);ctx.fillRect(x-h*.03,b-h*.058,h*.065,h*.05);line([[x+h*.015,b-h*.053],[x+h*.015,b-h*.23]],p[6],2);line([[x-h*.075,b-h*.02],[x+h*.015,b-h*.19],[x+h*.106,b-h*.017]],p[6],1);col('#ffe9ae');ctx.fillRect(x+h*.008,b-h*.21,h*.014,h*.009);
    }
    // Water and foreground vegetation use the same ink as each plate.
    const water=ctx.createLinearGradient(0,h*.83,0,h);water.addColorStop(0,p[3]);water.addColorStop(1,p[5]);ctx.fillStyle=water;ctx.fillRect(0,h*.845,w,h*.155);
    for(let i=0;i<98;i++){const x=random()*w,y=h*(.85+random()*.148);line([[x,y],[x+w*(.003+random()*.05),y]],i%3?p[4]:p[1],.65);}
    for(const side of [0,1]){for(let i=0;i<100;i++){const dist=random()**2*.17*w, x=side?w-dist:dist, len=h*(.02+.16*random())*(1-dist/(w*.24));const lean=(random()-.43)*h*.07;
      line([[x,h],[x+lean*.3,h-len*.56],[x+lean,h-len]],p[6],Math.max(.65,h*.0025));
      if(i%3===0){ctx.strokeStyle=p[6];ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(x+lean,h-len);ctx.lineTo(x+lean+2,h-len-5);ctx.stroke();}
    }}
    // Sparse, deterministic print grain on the plate.
    for(let i=0;i<Math.round(w*h/110);i++){ctx.fillStyle=i%2?'rgba(35,58,48,.12)':'rgba(255,244,205,.18)';ctx.fillRect(random()*w,random()*h,1,.8);}
  }
  let stamp=null,lastKey='';
  function draw(canvas,stage,state,next) {
    const box=canvas.getBoundingClientRect(),w=box.width,h=box.height;
    if(!w||!h) return;
    const dpr=Math.min(window.devicePixelRatio||1,2), key=[stage,w,h,dpr].join(':');
    if(key!==lastKey){stamp=document.createElement('canvas');stamp.width=Math.round(w*dpr);stamp.height=Math.round(h*dpr);const bg=stamp.getContext('2d');bg.scale(dpr,dpr);landscape(bg,w,h,stage);lastKey=key;}
    canvas.width=stamp.width;canvas.height=stamp.height;const c=canvas.getContext('2d');c.scale(dpr,dpr);c.drawImage(stamp,0,0,w,h);
    const l=Flock.levels[stage],x=t=>w*(.095+.80*t/l.winds.length),y=n=>h*(.12+.60*n/12);
    c.font='bold '+(w<440?10:12)+'px monospace';
    // Every third altitude is marked; the hatching has the same vertical scale.
    c.save();c.font='bold '+(w<440?10:12)+'px monospace';c.textAlign='right';
    for(let n=0;n<=12;n+=3){const row=y(n);
      c.strokeStyle='rgba(35,62,48,.22)';c.lineWidth=.65;c.setLineDash([2,6]);c.beginPath();c.moveTo(w*.061,row);c.lineTo(w*.97,row);c.stroke();
      c.fillStyle='#263c33';c.fillText(String(n),w*.045,row+3);
    }
    c.restore();
    for(const gate of l.gates){
      const gx=x(gate.at),top=y(gate.min-.5),btm=y(gate.max+.5),bw=w*.067;
      c.fillStyle='rgba(249,238,186,.6)';c.fillRect(gx-bw/2,top,bw,btm-top);c.save();c.beginPath();c.rect(gx-bw/2,top,bw,btm-top);c.clip();
      c.strokeStyle='rgba(49,92,66,.48)';c.lineWidth=.8;for(let j=-(btm-top);j<bw;j+=6){c.beginPath();c.moveTo(gx-bw/2+j,btm);c.lineTo(gx-bw/2+j+btm-top,top);c.stroke();}c.restore();
      c.lineWidth=1.4;c.strokeStyle='#30523b';c.strokeRect(gx-bw/2,top,bw,btm-top);c.fillStyle='#344438';c.textAlign='center';const label='第'+gate.at+'拍',labelWidth=c.measureText(label).width;
      c.fillStyle='#334939';c.fillRect(gx-labelWidth/2-3,top-17,labelWidth+6,15);c.fillStyle='#fff6d8';c.fillText(label,gx,top-5);
    }
    function pos(b,s){return [x(b.roost||s.turn)+((b.id%3)-1)*w*.013, y(b.y)+((b.id%3)-1)*h*.009];}
    if(next){for(const b of state.birds){if(b.roost)continue;const [a,d]=pos(b,state),[e,f]=pos(next.birds[b.id],next);c.strokeStyle='#3e5349';c.lineWidth=.95;c.setLineDash([3,4]);c.beginPath();c.moveTo(a,d);c.lineTo(e,f);c.stroke();c.setLineDash([]);c.beginPath();c.arc(e,f,3.4,0,Math.PI*2);c.fillStyle='#f9edc9';c.fill();c.stroke();}}
    for(const b of state.birds){
      const [a,d]=pos(b,state),s=Math.max(3.3,Math.min(6.5,w*.007));c.save();c.translate(a,d);
      c.fillStyle=b.roost?'#825134':'#172e2c';c.strokeStyle='#f5e6c0';c.lineWidth=.65;c.beginPath();c.moveTo(-s*1.6,-s*.32);c.quadraticCurveTo(-s*.7,-s*.82,s*.14,-s*.02);c.quadraticCurveTo(s*.67,-s*.79,s*1.45,-s*.56);c.quadraticCurveTo(s*.73,-s*.31,s*.20,s*.39);c.lineTo(-s*.37,s*.30);c.closePath();c.fill();c.stroke();c.restore();
    }
  }
  window.paintFlight=draw;
})();

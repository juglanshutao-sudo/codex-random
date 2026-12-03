const e=require('../engine.js');
for(const l of e.levels) {
  const rows=[];
  for(let n=0;n<3**l.beats;n++) {
    let pos=0,vel=0,k=n,seq=[];
    for(let i=0;i<l.beats;i++,k=Math.floor(k/3)){const a=[0,1,-1][k%3];seq.push(a);pos+=vel+a/2;vel+=a;}
    if(pos!==l.target||vel!==0)continue;
    const trace=e.replay(l,seq),s=trace.at(-1),r=e.judge(l,s);
    rows.push({seq:seq.map(x=>x===1?'+':x<0?'-':'.').join(''),win:r.win,stars:r.stars,amp:+s.amp.toFixed(3),fill:+s.fill.toFixed(3),park:+trace[l.beats*e.BEAT].amp.toFixed(3),quiet:s.quiet});
  }
  console.log(l.name,JSON.stringify(rows.filter(r=>r.win).sort((a,b)=>b.stars-a.stars||a.amp-b.amp).slice(0,8)));
  console.log('fail',JSON.stringify(rows.filter(r=>!r.win).sort((a,b)=>b.amp-a.amp).slice(0,8)));
}

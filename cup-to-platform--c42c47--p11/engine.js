(function (host) {
  const HZ=100, BEAT=60, REST=120, HOLD=30, dt=1/HZ;
  const levels=[
    {name:'松间月',tea:'桂花乌龙',cup:'白瓷直口杯',table:'04',beats:6,target:4,freq:6.4,drag:.51,fill:.89,min:.71,limit:.071,color:'#f3b049'},
    {name:'渡江灯',tea:'焙火岩茶',cup:'青釉阔口盏',table:'07',beats:7,target:6,freq:4.6,drag:.43,fill:.92,min:.71,limit:.080,color:'#d98b48'},
    {name:'雪岭晨星',tea:'茉莉银针',cup:'薄胎高足杯',table:'09',beats:8,target:8,freq:7.6,drag:.38,fill:.94,min:.77,limit:.085,color:'#e4c877'}
  ];
  function initial(l) {return {tick:0,x:0,v:0,slope:0,rate:0,fill:l.fill,lost:0,amp:0,quiet:0};}
  function advance(l,seq,s) {
    const beat=Math.floor(s.tick/BEAT),command=seq[beat]||0,a=command/(BEAT*dt)**2;
    const x=s.x+s.v*dt+.5*a*dt*dt,v=s.v+a*dt;
    const f=l.freq,rate=s.rate+dt*(-f*f*(s.slope+.105*command)-2*l.drag*s.rate),slope=s.slope+dt*rate;
    const fill=Math.max(0,Math.min(s.fill,1-Math.abs(slope))),amp=Math.hypot(slope,rate/f);
    const quiet=beat>=l.beats&&amp<=l.limit&&Math.abs(v)<=.04&&Math.abs(x-l.target)<=.16?s.quiet+1:0;
    return {tick:s.tick+1,x,v,slope,rate,fill,lost:l.fill-fill,amp,quiet};
  }
  function replay(l,seq) {
    const out=[initial(l)];
    for(let i=0;i<l.beats*BEAT+REST;i++)out.push(advance(l,seq,out[i]));
    return out;
  }
  function judge(l,s) {
    const checks={position:Math.abs(s.x-l.target)<=.16,speed:Math.abs(s.v)<=.04,tea:s.fill+1e-10>=l.min,rest:s.quiet>=HOLD};
    const win=Object.values(checks).every(Boolean);
    return {checks,win,stars:win?1+Number(s.fill>=l.min+.025)+Number(s.amp<=l.limit*.58):0};
  }
  const api={HZ,BEAT,REST,HOLD,levels,initial,advance,replay,judge};
  if(typeof module!=='undefined')module.exports=api;
  host.TeaSim=api;
})(globalThis);

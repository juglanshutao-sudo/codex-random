// Flat paper-cut figures. Each key pose describes two arms, knees, feet and a torso lean.
const Stage = (() => {
  const {colors,dancers,sample,moves}=Quartet;
  const neutral=[
    [-25,-79,-39,-62,27,-86,38,-109,-11,-30,-20,-1,15,-30,21,-1,-5],
    [-25,-71,-35,-54,24,-83,37,-73,-18,-29,-31,-1,14,-31,20,-1,4],
    [-26,-85,-36,-108,23,-76,39,-65,-10,-29,-12,-1,20,-28,30,-1,-6],
    [-20,-78,-12,-60,26,-92,36,-110,-20,-27,-25,-1,13,-30,12,-1,5]
  ];
  const accent={
    drop:[-18,-60,-16,-40,20,-59,17,-37,-19,-25,-24,-1,17,-26,25,-1,6],
    step:[-36,-96,-52,-109,31,-89,51,-83,-28,-26,-48,-1,20,-32,16,-1,-10],
    turn:[7,-79,24,-83,12,-94,-12,-97,-1,-34,15,-1,17,-38,-12,-1,2],
    reach:[-27,-94,-46,-84,22,-126,30,-151,-11,-26,-23,-1,11,-32,8,-1,8]
  };
  const prep={
    drop:[-22,-111,-14,-135,25,-112,22,-139,-11,-31,-18,-1,12,-30,18,-1,-3],
    step:[-17,-75,-12,-64,10,-87,-2,-96,-10,-29,-13,-1,26,-25,15,-13,8],
    turn:[-28,-84,-48,-80,27,-88,45,-92,-16,-28,-24,-1,16,-30,22,-1,-7],
    reach:[-27,-73,-33,-65,23,-71,15,-66,-15,-21,-23,-1,17,-26,24,-1,-4]
  };
  const f=n=>+n.toFixed(2);
  const xml=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]));
  function pose(i,c,age) {
    if(!c) return neutral[i];
    const signal=moves[c.move].beat;
    const keys=[[0,neutral[i]],[signal*.42,prep[c.move]],[signal,accent[c.move]],[signal+.38,accent[c.move]],[4,neutral[i]]];
    const k=keys.findIndex(pt=>pt[0]>=age);
    if(k<1)return neutral[i];
    const [from,a]=keys[k-1],[to,b]=keys[k];
    const t=(age-from)/(to-from),e=t*t*(3-2*t);
    return a.map((v,j)=>v+(b[j]-v)*e);
  }
  function limb(a,b,w1,w2,color){
    const dx=b[0]-a[0],dy=b[1]-a[1],l=Math.hypot(dx,dy)||1,n=[-dy/l,dx/l];
    const pts=[[a,w1],[b,w2],[b,-w2],[a,-w1]].map(([p,w])=>[f(p[0]+n[0]*w),f(p[1]+n[1]*w)].join(','));
    return '<polygon points="'+pts.join(' ')+'" fill="'+color+'"/>';
  }
  function body(i,p){
    const ink=colors[i],shadow=['#b95f55','#7961a9','#628f62','#b3884c'][i],skin=['#ffd5a6','#ce997c','#eac39b','#c89679'][i];
    const tilt=p[16],l=[tilt-11,-94],r=[tilt+12,-95],neck=[tilt+1,-104];
    const leg=(hip,knee,foot,col)=>limb(hip,knee,8,5.2,col)+limb(knee,foot,5.4,2.8,col)+limb([foot[0]-2,foot[1]],[foot[0]+9,foot[1]-1],2.6,1.7,col);
    const arm=(shoulder,e,h,col)=>limb(shoulder,e,5.3,3.7,col)+limb(e,h,3.8,2.2,skin)+'<circle cx="'+f(h[0])+'" cy="'+f(h[1])+'" r="2.7" fill="'+skin+'"/>';
    const torso='<path d="M'+f(l[0]-2)+' -94 Q'+f(tilt-3)+' -102 '+f(r[0]+2)+' -95 L8 -63 13 -51 -10 -52 -10 -63Z" fill="'+ink+'"/>';
    const head='<g transform="translate('+f(tilt+1)+' -112) rotate('+f(tilt)+')"><path d="M-8 -4 Q-9 -12 0 -12 Q10 -11 9 -3 L11 0 8 1 Q7 9 1 9 L-5 6Z" fill="'+skin+'"/><path d="M-8 3 Q-14 -13 -2 -15 Q8 -15 10 -8 L4 -7 0 -3 -4 -2 -5 5Z" fill="#312332"/></g>';
    return leg([7,-55],[p[12],p[13]],[p[14],p[15]],shadow)+arm(r,[p[4],p[5]],[p[6],p[7]],shadow)+
      leg([-5,-53],[p[8],p[9]],[p[10],p[11]],ink)+limb([tilt,-97],neck,5,4,skin)+torso+head+arm(l,[p[0],p[1]],[p[2],p[3]],ink);
  }
  function backdrop(top=false) {
    if(top) {
      let lines='';
      for(let x=80;x<=720;x+=64) lines+='<path d="M'+x+' 31v197"/>';
      for(let y=31;y<=229;y+=39.4) lines+='<path d="M80 '+y+'h640"/>';
      return '<rect width="800" height="270" fill="#332936"/><rect x="80" y="31" width="640" height="197" fill="#49384a" stroke="#ad97a6"/><g stroke="#705a6d" stroke-width=".75">'+lines+'</g><text x="400" y="253" text-anchor="middle" fill="#e4cfd8" font-family="monospace" font-size="11" letter-spacing="3">AUDIENCE</text>';
    }
    let grid='';
    for(let x=-160;x<=960;x+=80) grid+='<path d="M'+(400+(x-400)*.62)+' 166L'+x+' 270"/>';
    for(const y of [176,194,219,250]) grid+='<path d="M0 '+y+'h800"/>';
    return '<defs><linearGradient id="scrim" x2="0" y2="1"><stop stop-color="#241e30"/><stop offset="1" stop-color="#604055"/></linearGradient><linearGradient id="lamp" x2=".25" y2="1"><stop stop-color="#f6c09d" stop-opacity=".19"/><stop offset="1" stop-color="#edac98" stop-opacity=".045"/></linearGradient><linearGradient id="boards" x2=".1" y2="1"><stop stop-color="#705064"/><stop offset="1" stop-color="#443447"/></linearGradient></defs><rect width="800" height="270" fill="url(#scrim)"/><path d="M-70 0H43L394 167H51Z M199 0H249L591 167H353Z M693 0H749L541 167H338Z" fill="url(#lamp)"/><path d="M0 155L50 166H750L800 155V270H0Z" fill="url(#boards)"/><g stroke="#dbc3c8" stroke-opacity=".14" fill="none">'+grid+'</g><path d="M0 155L50 166H750L800 155" fill="none" stroke="#d7a8ac" stroke-opacity=".55"/>';
  }
  function project(x,y,top=false){
    return top?[80+6.4*x,31+1.97*y]:[65+6.7*x,178+.67*y];
  }
  function figures(s,plan,t,top=false,select=null) {
    const states=dancers.map((_,i)=>({...sample(s,plan,i,t),i})).sort((a,b)=>a.y-b.y);
    return states.map(({x,y,c,age,i})=>{
      const [px,py]=project(x,y,top),scale=.75+y*.0024;
      const title=dancers[i]+(c?' · '+moves[c.move].name:' · hold');
      const label='<text text-anchor="middle" y="4" fill="#2b2330" font-family="Arial,sans-serif" font-size="11" font-weight="bold">'+dancers[i]+'</text>';
      if(top) return '<g transform="translate('+f(px)+' '+f(py)+')"><title>'+xml(title)+'</title><circle r="14" fill="'+colors[i]+'"/>'+label+'</g>';
      return '<g transform="translate('+f(px)+' '+f(py)+') scale('+f(scale)+')"><title>'+xml(title)+'</title><ellipse cy="0" rx="34" ry="5" fill="#251d2b" opacity=".43"/>'+body(i,pose(i,c,age))+'<g transform="translate(0 16)"><circle r="8" fill="'+colors[i]+'"/>'+label+'</g></g>';
    }).join('');
  }
  function loop(s,plan) {
    // One native animated strip of sampled frames. The reusable theatre backdrop stays fixed.
    const frames=128,strip=[],steps=[],secs=16*60/s.bpm;
    for(let j=0;j<frames;j++){
      strip.push('<g transform="translate('+j*800+' 0)"><svg width="800" height="270" overflow="hidden">'+figures(s,plan,1+j*16/frames)+'</svg></g>');
      steps.push(-j*800+' 0');
    }
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 270" width="800" height="270" role="img"><title>'+xml(s.title)+' · sixteen-count loop</title>'+backdrop()+'<g><animateTransform attributeName="transform" type="translate" calcMode="discrete" values="'+steps.join(';')+'" dur="'+secs+'s" repeatCount="indefinite"/>'+strip.join('')+'</g></svg>';
  }
  return {figures,backdrop,project,loop,xml};
})();

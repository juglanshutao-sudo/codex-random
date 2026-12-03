const Chart = (() => {
  const S = Sphere;
  const coastlineVectors = coastlines.map(line => line.map(([lon,lat]) => S.vector(lat,lon)));
  function sample(n, fn) { return Array.from({length:n+1}, (_,i) => fn(i/n)); }
  const graticule = [];
  for (let lon=-180;lon<180;lon+=15) graticule.push(sample(90,u => S.vector(-90+180*u,lon)));
  for (let lat=-75;lat<=75;lat+=15) graticule.push(sample(180,u => S.vector(lat,-180+360*u)));
  const f = n => n.toFixed(2);
  const axes = ['#f3c16c','#63dbc1','#c2d4e4'];
  function visiblePath(lines, map, cx, cy, radius) {
    const result = [];
    function pair(p) { return f(cx+p[0]*radius)+' '+f(cy+p[1]*radius); }
    for (const line of lines) {
      let prev = null;
      for (const p of line) {
        const q=map(p), inside=q[2]>=0;
        if (!prev) {
          if (inside) result.push('M'+pair(q));
        } else {
          const wasVisible=prev[2]>=0;
          if (wasVisible!==inside) {
            const t=prev[2]/(prev[2]-q[2]);
            const x=prev[0]+t*(q[0]-prev[0]), y=prev[1]+t*(q[1]-prev[1]), r=Math.hypot(x,y);
            result.push((inside?'M':'L')+pair([x/r,y/r]));
          }
          if (inside) result.push('L'+pair(q));
        }
        prev=q;
      }
    }
    return result.join('');
  }
  function render(sky, state, solve, third, compact=false) {
    const width=compact?490:760, height=compact?279:310, radius=compact?98:123;
    const cy=compact?122:141, centers=[width*.252,width*.748];
    const defs='<defs><radialGradient id="sea" cx="34%" cy="24%" r="82%"><stop stop-color="#26494c"/><stop offset=".74" stop-color="#17383e"/><stop offset="1" stop-color="#122e35"/></radialGradient><pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r=".65" fill="#567376"/></pattern></defs>';
    let svg=defs+'<rect width="100%" height="100%" fill="#102a31"/><rect width="100%" height="100%" fill="url(#dots)" opacity=".62"/>';
    const circles=[state.a,state.b].map(s => S.smallCircle(s));
    if (state.applied) circles.push(S.smallCircle({...third,h:state.observed}));
    const names=['甲','乙'];
    for (let i=0;i<2;i++) {
      const lat=i?-state.view.lat:state.view.lat, lon=i?S.wrap(state.view.lon+180):state.view.lon;
      const project=S.projection(lat,lon), cx=centers[i];
      const path=(lines,color,w,extra='')=>'<path fill="none" stroke="'+color+'" stroke-width="'+w+'" '+extra+' d="'+visiblePath(lines,project,cx,cy,radius)+'"/>';
      svg+='<circle cx="'+cx+'" cy="'+cy+'" r="'+radius+'" fill="url(#sea)" stroke="#89a99f" stroke-width="1.2"/>';
      svg+=path(graticule,'#708f86',.6,'opacity=".65"')+path(coastlineVectors,'#93aa94',1.05,'opacity=".89"');
      for (let angle=0;angle<360;angle+=5) {
        const m=angle*S.rad, len=angle%30===0?5:2;
        svg+='<path stroke="#749089" stroke-width=".7" d="M'+f(cx+Math.cos(m)*(radius+3))+' '+f(cy+Math.sin(m)*(radius+3))+'l'+f(Math.cos(m)*len)+' '+f(Math.sin(m)*len)+'"/>';
      }
      circles.forEach((c,j)=>{svg+=path([c],axes[j],j===2?1.6:2.8,j===2?'stroke-dasharray="5 4"':'');});
      [state.a,state.b].forEach((s,j)=>{
        const p=project(S.vector(s.lat,s.lon)); if (p[2]<0) return;
        const x=cx+radius*p[0], y=cy+radius*p[1];
        svg+='<g fill="'+axes[j]+'"><path d="M'+f(x)+' '+f(y-4)+'l1.5 2.5 3 1.5 -3 1.5 -1.5 2.5 -1.5 -2.5 -3 -1.5 3 -1.5Z"/><text x="'+f(x+6)+'" y="'+f(y-4)+'" font-family="monospace" font-size="11">'+('AB'[j])+'</text></g>';
      });
      solve.points.forEach((pt,j)=>{
        const p=project(pt); if (p[2]<-1e-12) return;
        const x=cx+radius*p[0],y=cy+radius*p[1],size=5;
        const symbol=j===0?'<circle cx="'+f(x)+'" cy="'+f(y)+'" r="'+size+'"/>':'<path d="M'+f(x)+' '+f(y-6)+'l6 6 -6 6 -6 -6Z"/>';
        const left=p[0]>.78;
        svg+='<g fill="#f6edd2" stroke="#122d32" stroke-width="1.8">'+symbol+'</g><text paint-order="stroke" stroke="#102a31" stroke-width="3" fill="#fff5dd" font-size="13" font-family="sans-serif" text-anchor="'+(left?'end':'start')+'" x="'+f(x+(left?-10:10))+'" y="'+f(y+4)+'">'+names[j]+'</text>';
      });
      svg+='<g text-anchor="middle"><text fill="#e2e8d8" font-size="'+(compact?16:14)+'" font-family="sans-serif" x="'+cx+'" y="'+(cy+radius+25)+'">'+(i?'背向半球':'正向半球')+'</text><text fill="#a3b9b2" font-size="'+(compact?12:11)+'" font-family="monospace" x="'+cx+'" y="'+(cy+radius+42)+'">'+Math.abs(lat).toFixed(0)+'°'+(lat<0?'S':'N')+' / '+Math.abs(lon).toFixed(0)+'°'+(lon<0?'W':'E')+'</text></g>';
    }
    sky.setAttribute('viewBox','0 0 '+width+' '+height);
    sky.setAttribute('width',width); sky.setAttribute('height',height);
    sky.style.height='auto';
    sky.innerHTML=svg;
  }
  return {render};
})();

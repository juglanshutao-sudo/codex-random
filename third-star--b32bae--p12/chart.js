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
      const markers=[];
      solve.points.forEach((pt,j)=>{
        const p=project(pt);
        if(p[2]<-1e-12) return;
        markers.push({x:cx+radius*p[0],y:cy+radius*p[1],label:names[j],candidate:true,index:j});
      });
      [state.a,state.b].forEach((s,j)=>{
        const p=project(S.vector(s.lat,s.lon));
        if(p[2]>=0) markers.push({x:cx+radius*p[0],y:cy+radius*p[1],label:'AB'[j],candidate:false,index:j});
      });
      const occupied=markers.map(m=>({x:m.x,y:m.y,w:5,h:5}));
      for(const m of markers) {
        const {x,y,candidate,index}=m, size=candidate?13:11;
        const side=x>cx+.78*radius?-1:1;
        const offsets=[[16*side,0],[-16*side,0],[0,-17],[0,17],[20*side,-14],[-20*side,14],[0,-31],[0,31]];
        const offset=offsets.find(([dx,dy])=>occupied.every(b=>
          Math.abs(x+dx-b.x)>b.w+size/2+2 || Math.abs(y+dy-b.y)>b.h+size/2+2)) || offsets[0];
        const lx=x+offset[0],ly=y+offset[1];
        occupied.push({x:lx,y:ly,w:size/2,h:size/2});
        const color=candidate?'#f6edd2':axes[index];
        svg+='<path stroke="'+color+'" opacity=".72" d="M'+f(x)+' '+f(y)+'L'+f(lx)+' '+f(ly)+'"/>';
        let shape;
        if(!candidate) shape='<path d="M'+f(x)+' '+f(y-4)+'l1.5 2.5 3 1.5 -3 1.5 -1.5 2.5 -1.5 -2.5 -3 -1.5 3 -1.5Z"/>';
        else if(index===0) shape='<circle cx="'+f(x)+'" cy="'+f(y)+'" r="5"/>';
        else shape='<path d="M'+f(x)+' '+f(y-6)+'l6 6 -6 6 -6 -6Z"/>';
        svg+='<g fill="'+color+'" stroke="#122d32" stroke-width="1">'+shape+'</g><text data-marker="'+m.label+'" paint-order="stroke" stroke="#102a31" stroke-width="3" fill="'+color+'" font-size="'+size+'" font-family="sans-serif" text-anchor="middle" x="'+f(lx)+'" y="'+f(ly+4)+'">'+m.label+'</text>';
      }
      svg+='<g text-anchor="middle"><text fill="#e2e8d8" font-size="'+(compact?16:14)+'" font-family="sans-serif" x="'+cx+'" y="'+(cy+radius+25)+'">'+(i?'背向半球':'正向半球')+'</text><text fill="#a3b9b2" font-size="'+(compact?12:11)+'" font-family="monospace" x="'+cx+'" y="'+(cy+radius+42)+'">'+Math.abs(lat).toFixed(0)+'°'+(lat<0?'S':'N')+' / '+Math.abs(lon).toFixed(0)+'°'+(lon<0?'W':'E')+'</text></g>';
    }
    sky.setAttribute('viewBox','0 0 '+width+' '+height);
    sky.setAttribute('width',width); sky.setAttribute('height',height);
    sky.style.height='auto';
    sky.innerHTML=svg;
  }
  return {render};
})();

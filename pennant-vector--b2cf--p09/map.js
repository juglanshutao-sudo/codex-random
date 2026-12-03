const drawMap=(()=>{
  const X=x=>66+27*x,Y=y=>48+27*y, xy=(x,y)=>X(x)+","+Y(y);
  const framesPath=frames=>frames.map(f=>xy(f.state.x,f.state.y)).join(" ");
  const base=new Map();
  function terrain(t){
    if(base.has(t.id)) return base.get(t.id);
    const outline=t.polygon.map(p=>xy(...p)).join(" ");
    let out='<defs><pattern id="grid" width="27" height="27" patternUnits="userSpaceOnUse" x="66" y="48"><path d="M27 0H0V27" fill="none" stroke="#b9c2a1" stroke-width="1.25"/><circle r="1.8" fill="#9aa88c"/></pattern><clipPath id="road"><polygon points="'+outline+'"/></clipPath><g id="tree"><path d="m0 -9 -4 7h2l-4 6h12l-4-6h2z" fill="#667e60"/><path d="M0 4v3" stroke="#445d49" stroke-width="1.4"/></g></defs><rect width="750" height="448" fill="#bfccac"/>';
    const offset=["larch","split","hook"].indexOf(t.id)*11;
    const hills=[[-24,-8,180,84],[235,-50,140,80],[580,-9,150,71],[755,66,100,92],[737,405,215,146],[342,469,180,95],[-33,340,98,123]];
    hills.forEach(([cx,cy,rx,ry],hi)=>{
      for(let i=0;i<14;i++){
        const scale=2.0-i*.133;
        const points=[];
        for(let j=0;j<144;j++){
          const a=2*Math.PI*j/144;
          const wob=1+.13*Math.sin(3*a+hi+.09*i)+.09*Math.cos(4*a-hi*.44)+.035*Math.sin(7*a+i*.04);
          points.push((cx+offset+rx*scale*Math.cos(a)*wob).toFixed(1)+","+(cy+ry*scale*Math.sin(a)*wob).toFixed(1));
        }
        const fill=i===0?"#b8c7a2":i===4?"#b1c19a":i===9?"#a8ba95":"none";
        out+='<polygon points="'+points.join(" ")+'" fill="'+fill+'" stroke="'+(i%4===0?"#879c77":"#9aae87")+'" stroke-width="'+(i%4===0?1.5:.8)+'"/>';
      }
    });
    let seed=453+offset; const rand=()=>((seed=(seed*1664525+1013904223)>>>0)/4294967296);
    for(let k=0;k<18;k++){
      let cx=rand()*740,cy=rand()*440;for(let j=0;j<4;j++){let x=cx+rand()*28,y=cy+rand()*24;out+='<use href="#tree" transform="translate('+x+' '+y+') scale('+(.47+rand()*.35)+')" opacity=".76"/>';}
    }
    out+='<polygon points="'+outline+'" fill="#6b8067" stroke="#657a61" stroke-width="11" stroke-linejoin="round"/><polygon points="'+outline+'" fill="#f0ecd0" stroke="#374e3c" stroke-width="2.7"/><rect width="750" height="448" fill="url(#grid)" clip-path="url(#road)"/>';
    out+='<g fill="#385140" font-family="monospace" font-size="10" opacity=".85"><text x="18" y="22">N</text><path d="m22 29 -5 15 5-3 5 3z" fill="#395540"/><path d="M22 29v12l5 3z" fill="#f3efd8"/></g>';
    const names=[["LARCH RIDGE",96,100],["NORTH SADDLE",95,122],["KESTREL RIDGE",292,404]];
    const [name,x,y]=names[["larch","split","hook"].indexOf(t.id)];
    out+='<text transform="translate('+x+' '+y+') rotate(-11)" font-family="Georgia,serif" font-style="italic" font-size="13" letter-spacing="2.2" fill="#496447">'+name+'</text>';
    out+='<g transform="translate(621 424)" stroke="#405641" fill="#405641"><path d="M0 0h81m-81-3v6m27-6v6m54-6v6"/><text y="-7" font-family="monospace" font-size="10" stroke="none">0</text><text x="70" y="-7" font-family="monospace" font-size="10" stroke="none">3 格</text></g>';
    base.set(t.id,out);return out;
  }
  return function(t,frames,idx,ghost,preview,chosen){
    const s=frames[idx].state, origin=frames[0].state;
    let out=terrain(t);
    for(let i=0;i<t.stages.length;i++) for(const g of t.stages[i]){
      const v=g.axis==="x", x=v?X(g.at):X(g.lo),y=v?Y(g.lo):Y(g.at), x2=v?x:X(g.hi),y2=v?Y(g.hi):y;
      const active=i===s.stage, done=i<s.stage, finish=i===t.stages.length-1, ink=active?"#b53e24":done?"#7a8b74":"#45614c";
      out+='<line x1="'+x+'" y1="'+y+'" x2="'+x2+'" y2="'+y2+'" stroke="'+ink+'" stroke-width="'+(finish?6:2.7)+'" '+(finish?'':'stroke-dasharray="5 3"')+'/>';
      if(finish) out+='<line x1="'+x+'" y1="'+y+'" x2="'+x2+'" y2="'+y2+'" stroke="#faf5d9" stroke-dasharray="6 6" stroke-width="4"/>';
      const tag=finish?"FIN":String(i+1).padStart(2,"0")+(g.lock?" "+g.lock:"");
      const w=tag.length*8+10;
      out+='<g transform="translate('+x+' '+y+')"><circle r="3" fill="'+ink+'"/><g class="gate-label'+(t.id==="hook"&&i===2?" stagger":"")+'"><rect x="2" y="-16" width="'+w+'" height="15" fill="'+ink+'" rx="1"/><text x="7" y="-5" fill="#fff9e6" font-family="monospace" font-size="11" font-weight="bold">'+tag+'</text></g></g>';
      const midX=(x+x2)/2,midY=(y+y2)/2;
      out+='<path d="m-3 -4 5 4-5 4" fill="none" stroke="'+ink+'" stroke-width="2" transform="translate('+midX+' '+midY+') rotate('+(v?(g.dir===1?0:180):(g.dir===1?90:-90))+')"/>';
    }
    if(ghost){
      const gi=Math.min(idx,ghost.length-1),gs=ghost[gi].state;
      out+='<polyline points="'+framesPath(ghost)+'" fill="none" stroke="#39818a" stroke-width="2.4" stroke-dasharray="4 5"/><circle cx="'+X(gs.x)+'" cy="'+Y(gs.y)+'" r="7" fill="none" stroke="#39818a" stroke-width="2"/>';
    }
    const passed=frames.slice(0,idx+1);
    out+='<polyline points="'+framesPath(passed)+'" fill="none" stroke="#9c412a" stroke-linejoin="round" stroke-width="3"/>';
    for(const f of passed.slice(0,-1)) out+='<circle r="3.4" cx="'+X(f.state.x)+'" cy="'+Y(f.state.y)+'" fill="#fbefc7" stroke="#a94a31" stroke-width="1.8"/>';
    out+='<text x="'+(X(origin.x)-12)+'" y="'+(Y(origin.y)+21)+'" fill="#405741" font-family="monospace" font-size="10" font-weight="bold">START</text>';
    if(preview){
      for(const a of Rally.moves){if((s.lock==="X"&&a[0])||(s.lock==="Y"&&a[1])) continue;
        out+='<circle cx="'+X(s.x+s.vx+a[0])+'" cy="'+Y(s.y+s.vy+a[1])+'" r="2.7" fill="#a65832" opacity=".65"/>';}
      const p=preview.state,xx=X(p.x),yy=Y(p.y);
      out+='<path d="M'+xy(s.x,s.y)+' L'+xx+','+yy+'" stroke="#c04729" stroke-width="2.7" stroke-dasharray="5 4"/><circle cx="'+xx+'" cy="'+yy+'" r="6.4" fill="none" stroke="#b34028" stroke-width="2"/>';
    }
    const heading=Math.atan2(s.vy,s.vx)*180/Math.PI;
    out+='<g transform="translate('+X(s.x)+' '+Y(s.y)+')"><circle r="10" fill="#fff4d8" opacity=".95"/><g transform="rotate('+heading+')"><path d="M9 0 -6 -6 -4 0 -6 6z" fill="#b33822" stroke="#752f22" stroke-width="1.2"/></g></g>';
    document.querySelector("#map").innerHTML=out;
  };
})();

(function(root) {
  "use strict";
  const G=root.KnotGeometry || require('./geometry.js');
  const inks={
    indigo:{name:"Ultramarine", bg:"#28286d",fg:"#f7eac5",line:"#6667a0",shadow:"#666181",glint:"#ffefc0",shade:"#b8a582"},
    rose:{name:"Oxblood", bg:"#642e42",fg:"#ffecd3",line:"#99697e",shadow:"#a46f72",glint:"#fff4db",shade:"#dba99c"},
    ivory:{name:"Graphite", bg:"#ebe6d6",fg:"#282820",line:"#b2af9f",shadow:"#969587",glint:"#686756",shade:"#34352d"}
  };
  const presets={Axial:[0,0],Oblique:[28,36],Low:[92,68]};
  const defaults={specimen:"trefoil",azimuth:0,tilt:0,mirror:false,gap:5,ink:"indigo",layout:"captioned"};
  const round=n=>String(Number(n.toFixed(2)));
  function vectorPath(points,offset=0) {
    return points.map((p,i)=>{
      const prev=points[Math.max(i-1,0)], next=points[Math.min(i+1,points.length-1)];
      const dx=next.x-prev.x, dy=next.y-prev.y, length=Math.hypot(dx,dy)||1;
      return (i===0?"M":"L")+round(p.x-offset*dy/length)+" "+round(p.y+offset*dx/length);
    }).join("");
  }
  function frame(spec, state) {
    const raw=G.project(spec,state.azimuth,state.tilt,state.mirror);
    const xs=raw.map(p=>p.x), ys=raw.map(p=>p.y);
    const minX=Math.min(...xs), maxX=Math.max(...xs),minY=Math.min(...ys),maxY=Math.max(...ys);
    const captioned=state.layout==="captioned", cx=400, cy=captioned?268:300;
    const scale=Math.min((captioned?528:600)/(maxX-minX || 1), (captioned?350:454)/(maxY-minY || 1));
    return raw.map(p=>({x:cx+(p.x-(minX+maxX)/2)*scale,y:cy+(p.y-(minY+maxY)/2)*scale,z:p.z*scale}));
  }
  function fiber(runs,fit,palette) {
    const width=fit.width;
    const center=runs.map(r=>vectorPath(r)).join("");
    let out='<g fill="none" stroke-linejoin="round" stroke-linecap="butt">';
    out+='<path d="'+center+'" stroke="'+palette.glint+'" stroke-width="'+width+'"/>';
    // Lines of unequal widths turn the planar silhouette into an engraved cable.
    const threads=[[-.46,1.5,'shade'],[-.39,1.15,'shadow'],[-.31,1.3,'shade'],[-.22,.8,'shadow'],[-.13,.65,'shade'],[.10,.55,'shade'],[.22,.7,'shade'],[.30,.85,'shadow'],[.37,1.0,'shade'],[.435,1.55,'shadow']];
    for(const [fraction,weight,color] of threads) {
      out+='<path d="'+runs.map(r=>vectorPath(r,fraction*width)).join("")+'" stroke="'+palette[color]+'" stroke-width="'+round(weight*fit.scale)+'"/>';
    }
    return out+'</g>';
  }
  function register(pal) {
    let out='<g stroke="'+pal.line+'" fill="none" stroke-width="1">';
    out+='<circle cx="400" cy="268" r="198" stroke-dasharray="1 8" opacity=".72"/>';
    for(let a=0;a<360;a+=15) {
      const r=a*Math.PI/180, c=Math.cos(r),s=Math.sin(r),l=a%90===0?8:3;
      out+='<path d="M'+round(400+c*201)+' '+round(268+s*201)+'l'+round(c*l)+' '+round(s*l)+'"/>';
    }
    for(const [x,y] of [[45,47],[755,47],[45,554],[755,554]]) {
      out+='<path d="M'+(x-6)+' '+y+'h12m-6 -6v12"/>';
    }
    return out+'</g>';
  }
  function render(state) {
    const spec=G.specs.find(s=>s.id===state.specimen), idx=G.specs.indexOf(spec)+1;
    const pal=inks[state.ink], analysis=G.analyze(frame(spec,state)),width=spec.p===3?21:27;
    const fit=G.fitEngraving(analysis,state.gap,width);
    // Below 0.9 mm pen width the fine filaments disappear on a small print.
    if(fit.width<3) analysis.issues.push("insufficient print clearance");
    const runs=G.visibleRuns(analysis,fit.gap,fit.width), captioned=state.layout==="captioned";
    const metadata=JSON.stringify({generator:"Knot Cabinet 2",...state,crossings:analysis.hits.length,printedGapMm:Number((fit.gap*.3).toFixed(3)),printedWidthMm:Number((fit.width*.3).toFixed(3)),issues:analysis.issues});
    const family=spec.p?'TORUS  ('+spec.p+', '+spec.q+')':'FIGURE-EIGHT KNOT';
    const catalog=String(idx).padStart(2,'0');
    const label=(x,y,size,content,anchor='start')=>'<text x="'+x+'" y="'+y+'" text-anchor="'+anchor+'" font-family="monospace" font-size="'+size+'" letter-spacing="1.8">'+content+'</text>';
    let artwork='<svg xmlns="http://www.w3.org/2000/svg" width="240mm" height="180mm" viewBox="0 0 800 600" role="img" aria-labelledby="plate-title plate-desc"><title id="plate-title">'+spec.name+' projection</title><desc id="plate-desc">Engraved spatial knot, '+analysis.hits.length+' projected crossings. Gaps remove the lower strand.</desc><metadata>'+metadata+'</metadata>';
    artwork+='<rect width="800" height="600" fill="'+pal.bg+'"/>';
    if(captioned) artwork+=register(pal)+'<g fill="'+pal.fg+'">'+label(65,51,12,'PLATE '+catalog+'  /  04')+label(735,51,12,'SPATIAL STUDIES','end')+'</g>';
    artwork+=fiber(runs,fit,pal);
    if(captioned) artwork+='<g fill="'+pal.fg+'"><path d="M45 480H755" fill="none" stroke="'+pal.line+'"/><text x="52" y="539" font-family="Georgia, serif" font-size="52" font-style="italic">'+spec.name+'</text>'+label(745,512,12,family,'end')+label(745,535,12,String(analysis.hits.length).padStart(2,'0')+' CROSSINGS','end')+'</g>';
    return {artwork:artwork+'</svg>',analysis,spec,catalog,fit};
  }
  function thumbnail(spec) {
    const pts=G.project(spec), xs=pts.map(p=>p.x),ys=pts.map(p=>p.y);
    const s=Math.min(41/(Math.max(...xs)-Math.min(...xs)),30/(Math.max(...ys)-Math.min(...ys)));
    const cx=(Math.max(...xs)+Math.min(...xs))/2,cy=(Math.max(...ys)+Math.min(...ys))/2;
    const plot=G.analyze(pts.map(p=>({x:28+(p.x-cx)*s,y:19+(p.y-cy)*s,z:p.z*s})));
    return '<svg aria-hidden="true" viewBox="0 0 56 38" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"><path d="'+G.visibleRuns(plot,.7,1.7).map(r=>vectorPath(r)).join("")+'"/></svg>';
  }
  const api={inks,presets,defaults,render,thumbnail,frame};
  root.KnotPrint=api;
  if(typeof module!=="undefined" && module.exports) module.exports=api;
})(globalThis);

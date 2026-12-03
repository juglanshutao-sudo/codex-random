(function(root){
  const {analyze,y}=root.PressCore;
  const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]));
  const n=v=>Number(v.toFixed(3));
  const field={x:46,y:35,w:708,h:314};
  const X=t=>n(field.x+t*field.w), Y=v=>n(field.y+v/100*field.h);
  const swatches=[[0,'solid'],[1,'rule'],[1,'solid'],[2,'tone'],[0,'rule'],[2,'solid'],[1,'tone'],[0,'solid'],[1,'rule'],[2,'tone']];
  const paper='#f5efdd';
  function sheet(work,{live=false,plate=-1,id='proof'}={}) {
    const {events,slabs,lines}=analyze(work.lines);
    const p=id+'-',ink=i=>plate<0?work.inks[i]:'#242322';
    let defs='', layers=[[],[],[]], guide='';
    work.inks.forEach((_,i)=>{
      const c=ink(i),angle=[-21,28,-45][i];
      defs+='<pattern id="'+p+'rule'+i+'" width="4.2" height="4.2" patternUnits="userSpaceOnUse" patternTransform="rotate('+angle+')"><path d="M0 0V4.2" stroke="'+c+'" stroke-width="2.2"/></pattern>';
      defs+='<pattern id="'+p+'tone'+i+'" width="3.2" height="3.2" patternUnits="userSpaceOnUse" patternTransform="rotate('+(-angle)+')"><circle cx="1.2" cy="1.2" r=".92" fill="'+c+'"/></pattern>';
    });
    // Keep uninterrupted neighbours in one polygon so SVG antialiasing
    // cannot leave a pale hairline at an unrelated crossing.
    const bands=[],last=new Map();
    for(const {a,b,order} of slabs) {
      if(a>=work.scan)break;
      const end=Math.min(b,work.scan);
      for(let k=0;k<order.length-1;k++){
        const i=order[k],j=order[k+1],key=i+','+j,prior=last.get(key);
        if(prior && prior.end===a){prior.end=end;continue;}
        const band={i,j,a,end};last.set(key,band);bands.push(band);
      }
    }
    for(const {i,j,a,end} of bands){
      const [color,texture]=swatches[i%swatches.length];
      if(plate>=0&&plate!==color)continue;
      const corners=[[X(a),Y(y(lines[i],a))],[X(end),Y(y(lines[i],end))],[X(end),Y(y(lines[j],end))],[X(a),Y(y(lines[j],a))]];
      const fill=texture==='solid'?ink(color):'url(#'+p+texture+color+')';
      layers[color].push('<path d="M'+corners.map(c=>c.join(' ')).join('L')+'Z" fill="'+fill+'"/>');
    }
    if(live) {
      for(const l of lines)guide+='<path d="M'+X(work.scan)+' '+Y(y(l,work.scan))+'L'+X(1)+' '+Y(l[1])+'" stroke="#908779" stroke-width=".8"/>';
      let prev=20;
      const endpoints=lines.map((l,i)=>({y:Y(l[1]),i})).sort((a,b)=>a.y-b.y);
      for(const point of endpoints){point.labelY=Math.max(point.y,prev+10);prev=point.labelY;}
      let limit=353;
      for(const point of [...endpoints].reverse()){
        point.labelY=Math.min(point.labelY,limit);limit=point.labelY-10;
        guide+='<path d="M754 '+point.y+'L761 '+point.labelY+'" fill="none" stroke="#827969" stroke-width=".5"/><text x="764" y="'+(point.labelY+3)+'" fill="#665c4d" font-size="8.5" font-family="monospace">'+String.fromCharCode(65+point.i)+'</text>';
      }
      const sx=X(work.scan);
      guide+='<path d="M'+sx+' 29V355" stroke="#402f20" stroke-width="1.6"/><path d="M'+(sx-4)+' 25h8l-4 6zM'+(sx-4)+' 359h8l-4-6z" fill="#402f20"/>';
      const event=events.find(e=>Math.abs(e.x-work.scan)<1e-10);
      if(event){
        const rows=new Set(event.pairs.map(([i])=>Y(y(lines[i],work.scan))));
        for(const row of rows)guide+='<circle cx="'+sx+'" cy="'+row+'" r="3.4" fill="#f5efdd" stroke="#372f25" stroke-width="1.7"/>';
      }
    }
    const cross=[[33,25],[767,25],[33,359],[767,359]].map(([x,y])=>'<path d="M'+(x-5)+' '+y+'h10m-5 -5v10" fill="none" stroke="#827969" stroke-width=".76"/>').join('');
    const passed=events.filter(e=>e.x<=work.scan+1e-12).length;
    const bars=work.inks.map((c,i)=>'<rect x="'+(674+26*i)+'" y="377" width="24" height="5" fill="'+(plate<0?c:i===plate?'#242322':'#ded8ca')+'"/>').join('');
    let noise='';
    for(let i=0;i<67;i++){
      const x=(i*101.71)%49,y=(i*i*2.219+7)%43;
      noise+='<circle cx="'+n(x)+'" cy="'+n(y)+'" r="'+n(.28+(i%4)*.09)+'"/>';
    }
    return '<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" viewBox="0 0 800 404" width="240mm" height="121.2mm" role="img" aria-label="'+esc(work.title)+'"><title>'+esc(work.title)+'</title><defs>'+defs+'<pattern id="'+p+'grain" width="49" height="43" patternUnits="userSpaceOnUse"><g fill="'+paper+'">'+noise+'</g></pattern></defs><rect width="800" height="404" fill="'+(plate<0?paper:'#fff')+'"/>'+layers.map((v,i)=>v.length?'<g id="'+p+'ink-'+(i+1)+'" inkscape:groupmode="layer" inkscape:label="'+(i+1)+'-ink">'+v.join('')+'</g>':'').join('')+(plate<0?'<rect x="46" y="35" width="708" height="314" fill="url(#'+p+'grain)" opacity=".47"/>':'')+guide+cross+'<g fill="#484135" font-family="Georgia, Noto Serif CJK SC, serif"><text x="46" y="381" font-size="15"'+(Array.from(work.title).length>19?' textLength="288" lengthAdjust="spacingAndGlyphs"':'')+'>'+esc(work.title)+'</text></g><text x="400" text-anchor="middle" y="381" font-family="monospace" fill="#675e51" font-size="9" letter-spacing="1.3">'+(plate<0?'IMPRESSION':'PLATE '+(plate+1))+' · '+String(passed).padStart(2,'0')+' / '+String(events.length).padStart(2,'0')+'</text>'+bars+'</svg>';
  }
  root.PressPrint={sheet,field};
})(globalThis);

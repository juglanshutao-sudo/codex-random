(function(scope){
  'use strict';
  const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]));
  const code=i=>'S'+String(i+1).padStart(2,'0');
  function tilePath(rows) {
    return rows.flatMap((row,y)=>[...row].flatMap((cell,x)=>cell==='1' ? ['M'+x+' '+y+'h1v1h-1z'] : [])).join('');
  }
  const measure=document.createElement('canvas').getContext('2d');
  function fitLabel(value, family, weight, baseSize, space) {
    measure.font=weight+' 100px '+family;
    const emWidth=measure.measureText(value).width/100;
    const size=Math.min(baseSize,space/Math.max(emWidth,0.01));
    const width=Math.min(space,emWidth*size);
    // Specify a physical advance so fallback fonts on the print host also fit.
    return 'font-family="'+family+'" font-weight="'+weight+'" font-size="'+size.toFixed(4)+'" textLength="'+width.toFixed(4)+'" lengthAdjust="spacingAndGlyphs"';
  }
  function plate(p, interactive=false){
    const ink='#20251f', paper=interactive?'#fffef7':'white';
    const cols=3, rowCount=Math.max(2,Math.ceil(p.tiles.length/cols)), gap=5, left=12, top=48, width=(297-2*left-2*gap)/3, h=(142-gap*(rowCount-1))/rowCount;
    const defs=p.tiles.map((t,i)=>'<pattern id="repeat'+i+'" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="scale(.76)"><path fill="'+ink+'" d="'+tilePath(t.rows)+'"/></pattern>').join('');
    const marks=[[6,6,1,1],[291,6,-1,1],[6,204,1,-1],[291,204,-1,-1]].map(([x,y,dx,dy])=>'<path d="M'+(x+dx*3)+' '+y+'h'+(-4*dx)+'M'+x+' '+(y+dy*3)+'v'+(-4*dy)+'"/>').join('');
    const cards=p.tiles.map((t,i)=>{
      const x=left+(i%cols)*(width+gap),y=top+Math.floor(i/cols)*(h+gap), selected=interactive&&p.selected===t.id;
      const props=interactive?' role="button" tabindex="0" aria-label="Edit '+esc(t.name)+'" aria-pressed="'+selected+'" data-tile="'+esc(t.id)+'"':'';
      return '<g'+props+'><rect x="'+x+'" y="'+y+'" width="'+width+'" height="'+h+'" fill="'+paper+'" stroke="'+ink+'" stroke-width=".35"/><rect x="'+(x+1.6)+'" y="'+(y+1.6)+'" width="'+(width-3.2)+'" height="'+(h-12.4)+'" fill="url(#repeat'+i+')" shape-rendering="crispEdges"/><path d="M'+x+' '+(y+h-9.4)+'h'+width+'" stroke="'+ink+'" stroke-width=".35"/><text x="'+(x+2.6)+'" y="'+(y+h-3.1)+'" font-size="3.4" font-family="monospace">'+code(i)+'</text><text x="'+(x+14)+'" y="'+(y+h-2.8)+'" '+fitLabel(t.name,'Arial,sans-serif','bold',4.1,width-16.5)+'>'+esc(t.name)+'</text>'+(selected?'<rect x="'+(x-.7)+'" y="'+(y-.7)+'" width="'+(width+1.4)+'" height="'+(h+1.4)+'" fill="none" stroke="#ac4628" stroke-width=".9"/><path d="M'+(x+width-6)+' '+y+'h6v6z" fill="#ac4628"/>':'')+'</g>';
    }).join('');
    return '<svg xmlns="http://www.w3.org/2000/svg" width="297mm" height="210mm" viewBox="0 0 297 210" aria-label="'+esc(p.title)+' specimen plate" role="'+(interactive?'group':'img')+'"><title>'+esc(p.title)+' — repeat specimen plate</title><defs>'+defs+'</defs><rect width="297" height="210" fill="'+paper+'"/><g fill="none" stroke="'+ink+'" stroke-width=".3">'+marks+'</g><g fill="'+ink+'"><text x="12" y="16" font-family="monospace" letter-spacing=".6" font-size="3.1">NOTCH CABINET  /  SPECIMEN PLATE</text><text x="285" y="16" text-anchor="end" font-family="monospace" font-size="3.1">A4  /  LANDSCAPE</text><text x="11.5" y="36" '+fitLabel(p.title,'Georgia,serif','normal',15,244)+'>'+esc(p.title)+'</text><text x="285" y="37" text-anchor="end" font-family="monospace" font-size="3.4">'+p.tiles.length+' SPECIMENS</text><path d="M12 41h273" stroke="'+ink+'" stroke-width=".6"/>'+cards+'<path d="M12 195h273" stroke="'+ink+'" stroke-width=".3"/><text x="12" y="200" font-size="2.8" font-family="monospace">REPEAT UNIT  /  8 × 8 CELLS</text><text x="285" y="200" text-anchor="end" font-family="monospace" font-size="2.8">PLATE  01 / 01</text></g></svg>';
  }
  scope.Plate={plate,esc,tilePath,code};
})(globalThis);

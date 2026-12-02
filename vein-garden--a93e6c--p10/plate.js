(function () {
  'use strict';
  const {rng,geometry,forms} = VeinGarden;
  const f = n => n.toFixed(1);
  const xy = p => f(p.x)+' '+f(p.y);
  function bed(recipe) {
    const g = geometry(recipe), form=forms[recipe.form], random=rng(recipe.seed ^ 39967);
    const sides=[1,-1].map(side => Array.from({length:271},(_,i)=>g.point(side===1?i/270:1-i/270,side)));
    const outline='M'+sides.flat().map(xy).join('L')+'Z';
    const stipples=['','',''];
    for(let i=0;i<3600;i++){
      const t=random(), u=random()*2-1, p=g.point(t,u);
      const length=0.25+random()*0.85;
      stipples[i%3]+='M'+xy(p)+'l'+f(length)+' -'+f(length*0.85);
    }
    let ticks='';
    for(let i=40;i<=760;i+=10){
      const h=i%50===0?6:2;
      ticks+='M'+i+' 19v'+h+'M'+i+' 541v-'+h;
    }
    for(let i=40;i<=520;i+=10){
      const w=i%50===0?6:2;
      ticks+='M19 '+i+'h'+w+'M781 '+i+'h-'+w;
    }
    return `<defs>
      <radialGradient id="paper" cx="53%" cy="45%" r="78%"><stop stop-color="#244a46"/><stop offset=".53" stop-color="#143936"/><stop offset="1" stop-color="#082a2b"/></radialGradient>
      <linearGradient id="membrane" x1="0" y1="1" x2="1" y2="0" gradientUnits="objectBoundingBox">
        <stop stop-color="#31604a"/><stop offset=".44" stop-color="#396b55"/><stop offset="1" stop-color="#49775c"/>
      </linearGradient>
      <linearGradient id="sap" x1="175" y1="520" x2="638" y2="58" gradientUnits="userSpaceOnUse">
        <stop stop-color="#c88d52"/><stop offset=".29" stop-color="#f0c987"/><stop offset=".66" stop-color="#d8e1aa"/><stop offset="1" stop-color="#c7f0c5"/>
      </linearGradient>
      <pattern id="grain" width="71" height="67" patternUnits="userSpaceOnUse"><path d="${Array.from({length:40},()=> 'M'+f(random()*71)+' '+f(random()*67)+'h.65').join('')}" stroke="#d1e0bd" opacity=".20" stroke-width=".6"/></pattern>
    </defs><rect width="800" height="560" fill="url(#paper)"/>
    <rect width="800" height="560" fill="url(#grain)"/>
    <path d="${ticks}" stroke="#8ba698" stroke-width=".7" opacity=".49"/>
    <g fill="none" stroke="#aac1aa" opacity=".7"><path d="M19 29v-10h10m742 0h10v10M19 531v10h10m742 0h10v-10" /></g>
    <path d="${outline}" fill="url(#membrane)" fill-opacity=".65" stroke="#b7ce94" stroke-width="1.05" stroke-opacity=".9"/>
    ${stipples.map((d,i)=>'<path d="'+d+'" fill="none" stroke="'+['#b4bc82','#94a87f','#c9cd95'][i]+'" stroke-width=".65" opacity=".58"/>').join('')}
    <g font-family="monospace" font-size="12" fill="#ced7c4" letter-spacing="2">
      <text x="39" y="47">FOL. ${form.plate}</text><text x="760" y="47" text-anchor="end">SEED / ${String(recipe.seed).padStart(6,'0')}</text>
    </g>
    <g fill="#e1e5c7">
      <text x="38" y="491" font-family="Georgia,serif" font-size="42" font-style="italic">${form.name}</text>
      <text x="41" y="513" font-family="monospace" font-size="9" letter-spacing="2.1">VEIN GARDEN</text>
    </g>
    <g stroke="#afc4af" fill="none"><path d="M708 511v5h50v-5m-25 3v2"/></g>
    <text x="733" y="502" text-anchor="middle" font-size="9" letter-spacing="1" font-family="monospace" fill="#b6c4ae">50 u</text>`;
  }
  function living(state, showSources) {
    const {nodes, sources}=state;
    const mass=new Uint32Array(nodes.length).fill(1), branches=Array.from({length:11},()=>[]);
    for(let i=nodes.length-1;i>0;i--) mass[nodes[i].p]+=mass[i];
    const tips=[];
    for(let i=1;i<nodes.length;i++) {
      const n=nodes[i], p=nodes[n.p];
      const grade=Math.min(10, Math.floor(Math.log2(mass[i])));
      branches[grade].push('M'+xy(p)+'L'+xy(n));
      if(mass[i]===1) tips.push('M'+xy(n)+'h.1');
    }
    let image='<path d="M159 512 Q207 493 248 457" stroke="url(#sap)" fill="none" stroke-width="'+(1.2+Math.sqrt(nodes.length)*.07).toFixed(2)+'" stroke-linecap="round"/>';
    image+=branches.map((b,i)=> b.length ? '<path d="'+b.join('')+'" fill="none" stroke="url(#sap)" opacity="'+(.85+i*.014).toFixed(2)+'" stroke-linecap="round" stroke-width="'+(.78+0.12*i+0.022*i*i).toFixed(2)+'"/>' : '').join('');
    image+='<path d="'+tips.join('')+'" stroke="#e8e8b1" stroke-width="1.4" stroke-linecap="round" opacity=".86"/>';
    const dots=[[],[]];
    for(const s of sources) if(s.ink || showSources) dots[+s.ink].push('M'+xy(s)+'h.13');
    for(let i=0;i<2;i++) if(dots[i].length) image+='<path d="'+dots[i].join('')+'" stroke="'+['#c5dca1','#ffad71'][i]+'" stroke-width="'+[1.65,2.2][i]+'" stroke-linecap="round" opacity="'+[.72,.97][i]+'"/>';
    return image;
  }
  function comparison(delta, event) {
    const segments = edges => edges.map(([a,b]) => 'M'+xy(a)+'L'+xy(b)).join('');
    const colors = { added:'#ff9a64', absent:'#93d7ed' };
    const marks = '<g id="difference-edges" fill="none" stroke-linecap="round">'
      + '<path id="absent-edges" stroke="'+colors.absent+'" stroke-dasharray="2.2 2.5" stroke-width="2.1" d="'+segments(delta.absent)+'"/>'
      + '<path id="added-edges" stroke="'+colors.added+'" stroke-width="1.6" d="'+segments(delta.added)+'"/></g>';
    if (!event) return marks;
    const {x,y,at,tool}=event;
    // Put the loupe on the opposite side if the brush was placed inside its usual position.
    const cx = x < 240 && y < 260 ? 675 : 122, cy=157, r=68;
    return marks+`<g fill="none" stroke="#eddeb4" opacity=".83" stroke-width="1">
      <circle cx="${x}" cy="${y}" r="29" stroke-dasharray="2 6"/>
      <path d="M${x-34} ${y}h9 M${x+25} ${y}h9 M${x} ${y-34}v9 M${x} ${y+25}v9"/>
    </g><defs><clipPath id="lens"><circle cx="${cx}" cy="${cy}" r="${r}"/></clipPath></defs>
    <g clip-path="url(#lens)"><circle cx="${cx}" cy="${cy}" r="${r}" fill="#0c302e"/>
      <g transform="translate(${cx} ${cy}) scale(2.4) translate(${-x} ${-y})">
        <use href="#living"/><use href="#difference-edges"/>
      </g>
    </g><g fill="none" stroke="#c5cba5"><circle cx="${cx}" cy="${cy}" r="${r+.5}"/><circle cx="${cx}" cy="${cy}" r="${r+4}" opacity=".35"/></g>
    <g text-anchor="middle" font-family="monospace" fill="#dddfbf">
      <text x="${cx}" y="${cy+r+24}" font-size="11" letter-spacing="1.7">DETAIL / ×2.4</text>
      <text x="${cx}" y="${cy+r+40}" font-size="10" letter-spacing=".8">F${String(at).padStart(3,'0')} · ${tool==='add'?'DEPOSIT':'LIFT'}</text>
    </g><g font-family="monospace" font-size="11" letter-spacing=".6">
      <path d="M40 386h18" stroke="${colors.added}" stroke-width="2"/>
      <text x="66" y="390" fill="#ecc4a3">GROWN · ${delta.added.length}</text>
      <path d="M40 407h18" stroke="${colors.absent}" stroke-width="2" stroke-dasharray="3 3"/>
      <text x="66" y="411" fill="#bddbe1">WILD · ${delta.absent.length}</text>
    </g>`;
  }
  window.Plate={bed,living,comparison};
})();

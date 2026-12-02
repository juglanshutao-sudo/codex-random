/* Glyph Kiln · grammar and vector plate engine. Shared by the browser and Node. */
(function (root) {
  'use strict';
  const alphabet = 'ABCD';
  const palettes = {
    ember: { name: 'Ember', colors: ['#221f24','#f05330','#ec9cba'], paper:'#faeacc' },
    lagoon: { name: 'Lagoon', colors: ['#173b46','#26a49b','#f5ba43'], paper:'#f2e8cf' },
    dusk: { name: 'Dusk', colors: ['#322940','#756bc7','#e8a166'], paper:'#f6e7d9' }
  };
  const presets = [
    {title:'Signal Bloom', seed:214, depth:2, palette:'ember', axiom:'aBca/bAdD',
      rules:{A:'aB/ca',B:'bA/db',C:'cD/bc',D:'dC/ad'}},
    {title:'Night Transit', seed:3973, depth:3, palette:'dusk', axiom:'BBbd/bbBB',
      rules:{A:'dB/aB',B:'bA/bb',C:'dB/cB',D:'bD/ab'}},
    {title:'Tidal Score', seed:817, depth:3, palette:'lagoon', axiom:'cAcd/CCac',
      rules:{A:'cA/dc',B:'cD/ba',C:'ac/Cc',D:'cD/ac'}}
  ].map(p=>({format:'glyph-kiln',version:1,...p}));
  const clone = v=>JSON.parse(JSON.stringify(v));
  function validate(s) {
    if (!s || s.format!=='glyph-kiln' || s.version!==1) throw Error('Open a Glyph Kiln version 1 recipe.');
    if (typeof s.title!=='string' || !s.title.trim() || [...s.title].length>30 ||
       /[\u0000-\u001f\u007f-\u009f\ud800-\udfff\ufffe\uffff]/u.test(s.title)) throw Error('Use a title of 1–30 printable characters.');
    if (!Number.isInteger(s.seed) || s.seed<0 || s.seed>999999) throw Error('Seed must be a whole number from 0 to 999999.');
    if (!Number.isInteger(s.depth) || s.depth<0 || s.depth>4) throw Error('Passes must be 0–4.');
    if (typeof s.palette!=='string' || !Object.hasOwn(palettes,s.palette)) throw Error('Choose a listed ink set.');
    if (typeof s.axiom!=='string' || !/^[A-Da-d.]{4}\/[A-Da-d.]{4}$/.test(s.axiom)) throw Error('Starting grid needs two rows of four symbols separated by /.');
    const rules={};
    for (const a of alphabet) {
      if (typeof s.rules?.[a]!=='string' || !/^[A-Da-d.]{2}\/[A-Da-d.]{2}$/.test(s.rules[a])) throw Error('Rule '+a+' needs two rows of two symbols separated by /.');
      rules[a]=s.rules[a];
    }
    return {format:'glyph-kiln',version:1,title:s.title.trim(),seed:s.seed,depth:s.depth,palette:s.palette,axiom:s.axiom,rules};
  }
  function hash(seed, path) {
    let h=(2166136261 ^ seed)>>>0;
    for (const c of path) h=Math.imul(h ^ c.charCodeAt(0),16777619);
    h=Math.imul(h^(h>>>16),0x7feb352d);
    h=Math.imul(h^(h>>>15),0x846ca68b);
    return (h^(h>>>16))>>>0;
  }
  function compile(input) {
    const s=validate(input), side=2**s.depth, tiles=[];
    function visit(symbol,x,y,size,path) {
      if(symbol==='.') return;
      if(symbol===symbol.toUpperCase() && size>1) {
        const children=s.rules[symbol].replace('/',''), half=size/2;
        [...children].forEach((c,i)=>visit(c,x+(i%2)*half,y+(i>>1)*half,half,path+i));
        return;
      }
      const n=hash(s.seed,path);
      const pairs=[[3,0],[3,1],[0,2],[1,3],[2,0],[1,0],[3,2],[0,1],[2,3],[2,1]];
      const [bg,fg]=pairs[n%pairs.length];
      tiles.push({x,y,size,mark:symbol.toUpperCase(),rotation:(n>>>12)%4,bg,fg,path});
    }
    [...s.axiom.replace('/','')].forEach((c,i)=>visit(c,(i%4)*side,(i>>2)*side,side,String(i)));
    return {tiles,side};
  }
  const square='M0 0H64V64H0Z';
  // Each shape is disjoint and contained in a 64-unit tile. Its even/odd inverse is its ground plate.
  const marks={
    A:'M64 0A64 64 0 0 1 0 64V57A57 57 0 0 0 57 0Z M49 0A49 49 0 0 1 0 49V42A42 42 0 0 0 42 0Z M34 0A34 34 0 0 1 0 34V27A27 27 0 0 0 27 0Z M19 0A19 19 0 0 1 0 19V12A12 12 0 0 0 12 0Z M5 0A5 5 0 0 1 0 5V0Z',
    B:[0,13,26,39,52].map(x=>'M'+x+' 0h6v64h-6Z').join(' '),
    C:'M0 0H64A64 64 0 0 1 0 64Z',
    D:'M0 0H64V16H48V32H32V48H16V64H0Z'
  };
  function escapeXML(value) {
    return String(value).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]));
  }
  function layer(id,label,fill,body) {
    return '<g id="'+id+'" inkscape:groupmode="layer" inkscape:label="'+label+'" fill="'+fill+'">'+body+'</g>';
  }
  function render(input,film=0) {
    if(!Number.isInteger(film)||film<0||film>3)throw Error('Film index must be 0–3.');
    const s=validate(input), {tiles,side}=compile(s), pal=palettes[s.palette], inkPaths=[[],[],[]];
    for(const t of tiles) {
      const k=160/side, x=40+t.x*k, y=115+t.y*k;
      const tr='translate('+x+' '+y+') scale('+(t.size*k/64)+') rotate('+(90*t.rotation)+' 32 32)';
      for(const [ink,path] of [[t.bg,square+' '+marks[t.mark]],[t.fg,marks[t.mark]]]) {
        if(ink===3) continue;
        inkPaths[ink].push('<path transform="'+tr+'" fill-rule="evenodd" d="'+path+'"/>');
      }
    }
    const n=String(s.seed).padStart(6,'0'), text=escapeXML(s.title);
    const reg='<path d="M16 25h10m-5 -5v10 M694 25h10m-5 -5v10 M16 493h10m-5 -5v10 M694 493h10m-5 -5v10" fill="none" stroke="currentColor" stroke-width="1"/>';
    const footer='<path fill="none" stroke="currentColor" d="M40 454H680"/><g font-family="monospace" font-size="10" letter-spacing="1.0"><text x="40" y="477">GLYPH KILN  /  MODULAR STUDIES</text><text x="680" y="477" text-anchor="end">SEED '+n+'  ·  P'+s.depth+'</text></g>';
    // Explicit advance keeps the filename-independent title inside its reserved box
    // across viewer fonts, wide capitals, emoji, and writing systems.
    const advance=[...s.title].reduce((n,c)=>n+(/[ilI.,'!| ]/.test(c)?0.3:/[MW@]/.test(c)?0.96:/[A-Z]/.test(c)?0.71:/[a-z0-9]/.test(c)?0.53:1),0);
    const titleSize=Math.min(53,550/Math.max(1,advance));
    const titleWidth=(titleSize*advance).toFixed(2);
    const head='<g font-family="monospace" font-size="10" letter-spacing="1.25"><text x="40" y="37">GK  /  PRINT EDITION</text><text x="680" y="37" text-anchor="end">THREE-INK SERIES</text></g><text x="38" y="94" font-family="Georgia,serif" font-style="italic" font-size="'+titleSize.toFixed(2)+'" textLength="'+titleWidth+'" lengthAdjust="spacingAndGlyphs">'+text+'</text>';
    const output=film?' – ink '+film+' film':'';
    const artwork=inkPaths.map((paths,i)=>{
      if(film && film!==i+1)return '';
      const color=film?'#000000':pal.colors[i];
      const swatch='<rect x="'+(625+i*18)+'" y="78" width="15" height="15"/>';
      const furniture='<g color="'+color+'">'+(i===0?head+footer:'')+((film||i===0)?reg:'')+'</g>';
      return layer('ink-'+(i+1),'Ink '+(i+1),color,paths.join('')+swatch+furniture);
    }).join('');
    const paper=film?'':layer('paper','Paper',pal.paper,'<rect width="720" height="516"/>');
    return '<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" viewBox="0 0 720 516" width="360mm" height="258mm" role="img" aria-label="'+text+output+' generative print"><title>'+text+output+'</title><metadata id="glyph-kiln-recipe">'+escapeXML(JSON.stringify(s))+'</metadata>'+paper+artwork+'</svg>';
  }
  const api={alphabet,palettes,presets,clone,validate,compile,render,marks,square};
  if(typeof module!=='undefined' && module.exports) module.exports=api; else root.Kiln=api;
})(globalThis);

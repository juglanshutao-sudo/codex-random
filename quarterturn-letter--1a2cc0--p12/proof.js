'use strict';

// One proof is derived from the actual fixed letter sheet and current aperture paths.
const AuthorProof = (() => {
  const symbols=['▲','▶','▼','◀'];
  function panel(d,turn) {
    const cells=Quarterturn.compile(d);
    const positions=Quarterturn.positions(d,turn);
    const visible=positions.map(n=>cells[n]);
    const side=(turn*d.direction+4)%4;
    const svg=['<svg class="proofgrid" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 146 146" aria-hidden="true">',
      '<rect x=".5" y=".5" width="145" height="145" fill="#f3f1e7" stroke="#536255"/>'];
    const arrows=['M69 8L73 2 77 8Z','M138 69L144 73 138 77Z','M69 138L73 144 77 138Z','M8 69L2 73 8 77Z'];
    svg.push('<path fill="#90442e" d="'+arrows[side]+'"/>');
    for (let n=0;n<36;n++) {
      const x=13+(n%6)*20,y=13+Math.floor(n/6)*20;
      const seq=positions.indexOf(n);
      if(seq===-1) {
        svg.push('<rect x="'+x+'" y="'+y+'" width="20" height="20" fill="#e3e3d6" stroke="#b4b9a8" stroke-width=".4"/>');
        continue;
      }
      svg.push('<rect x="'+(x+1)+'" y="'+(y+1)+'" width="18" height="18" fill="white" stroke="#526858" stroke-width=".7"/>',
        '<text x="'+(x+2.4)+'" y="'+(y+6)+'" fill="#88442e" font-size="4.8" font-family="sans-serif">'+(seq+1)+'</text>');
      if(cells[n]) svg.push('<text class="proofglyph" x="'+(x+10.7)+'" y="'+(y+15.2)+'" fill="#1e3027" font-size="12" text-anchor="middle" font-family="Noto Serif CJK SC, SimSun, serif">'+Quarterturn.esc(cells[n])+'</text>');
    }
    svg.push('</svg>');
    const coord=positions.map(n=>String.fromCharCode(65+Math.floor(n/6))+(n%6+1));
    return {svg:svg.join(''),line:visible.join(''),coordinates:coord.join(' '),side:symbols[side]};
  }
  function figure(d,turn,action=false) {
    const proof=panel(d,turn),title='第'+Quarterturn.numerals[turn]+'向';
    const tag=action?'button':'div';
    return '<'+tag+' class="proofcard" '+(action?'type="button" data-proof-turn="'+turn+'" aria-label="单独试读'+title+'"':'')+'>'+
      '<span class="proofhead">'+title+'<small>'+proof.side+'　'+((turn*d.direction+4)%4*90)+'°</small></span>'+
      proof.svg+'<span class="proofline">'+Quarterturn.esc(proof.line || '（空稿）')+'</span><span class="proofcoords">'+proof.coordinates+'</span></'+tag+'>';
  }
  function cards(d,action=false) {
    return [0,1,2,3].map(i=>figure(d,i,action)).join('');
  }
  return {cards};
})();

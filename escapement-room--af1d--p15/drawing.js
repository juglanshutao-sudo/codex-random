/* Original clockwork engraving: no images, fonts or services are fetched. */
(() => {
  "use strict";
  const tau = 2 * Math.PI;
  const p = (r, a) => [r * Math.cos(a), r * Math.sin(a)].map(n => n.toFixed(2)).join(" ");
  function outline(teeth, r) {
    const points = [];
    for (let t=0;t<teeth;t++) {
      for (const [part,depth] of [[0,.91],[.16,.91],[.25,1],[.58,1],[.7,.91]]) {
        points.push(p(r*depth, (t+part)*tau/teeth));
      }
    }
    return 'M'+points.join(' L')+' Z';
  }
  function holes(r, n) {
    let path = "";
    for (let k=0;k<n;k++) {
      const a=(k+.09)*tau/n, b=(k+.9)*tau/n, outer=r*.74, inner=r*.32;
      path += ' M'+p(inner,a)+' L'+p(outer,a)+' A'+outer+' '+outer+' 0 0 1 '+p(outer,b)+' L'+p(inner,b)+' A'+inner+' '+inner+' 0 0 0 '+p(inner,a)+' Z';
    }
    return path;
  }
  function wheel(x,y,r,n,id,color,pin) {
    const outer = outline(n,r)+holes(r,6), tint=color==="brass"?"#e3b970":"#bdc6b9";
    return '<g transform="translate('+x+' '+y+')"><g id="'+id+'"><path d="'+outer+'" transform="translate(2.3 4)" fill="#090f13" stroke="#090f13" stroke-width="3" fill-rule="evenodd"/><path d="'+outer+'" fill="url(#'+color+')" stroke="'+tint+'" stroke-width="1.1" fill-rule="evenodd"/><circle r="'+(r*.84)+'" fill="none" stroke="#4e4436"/><circle r="'+(r*.80)+'" fill="none" stroke="'+tint+'" opacity=".75"/><circle r="'+(r*.26)+'" fill="none" stroke="'+tint+'"/><path d="M0 '+(-r*.91)+'V'+(-r*.77)+'" stroke="#faf1cf" stroke-width="2.2"/></g>'+bearing(0,0,pin)+'</g>';
  }
  function bearing(x,y,r) {
    return '<g transform="translate('+x+' '+y+')"><circle r="'+r+'" fill="url(#silver)" stroke="#1a2428" stroke-width="2"/><circle r="'+r*.69+'" fill="#323a3b" stroke="#b9a477"/><circle r="'+r*.32+'" fill="#a15844" stroke="#d5a386" stroke-width=".7"/></g>';
  }
  function screw(x,y) {
    return '<g transform="translate('+x+' '+y+')"><circle r="4.6" fill="#172026" stroke="#809091" stroke-width=".7"/><path d="M-2.8 1.8L2.8 -1.8" stroke="#a9aaa0" stroke-width="1.2"/></g>';
  }
  function dial(x,y,r) {
    let out = '<g transform="translate('+x+' '+y+')" fill="none">';
    for (let i=0;i<60;i++) {
      out += '<path d="M0 '+(-r)+'v'+(i%5===0?7:3)+'" transform="rotate('+i*6+')" stroke="'+(i%5===0?'#a69163':'#6a7369')+'" stroke-width=".9"/>';
    }
    return out+'</g>';
  }
  function coil() {
    let path = "";
    for (let i=0;i<=300;i++) {
      const a=i/300*tau*4.7;
      path+=(i?" L":"M")+p(5+i*.135,a);
    }
    return '<g transform="translate(139 147)"><g id="spring"><circle r="51" fill="url(#deep)" stroke="#778176" stroke-width="1.4"/><circle r="48" fill="none" stroke="#c0a878"/><path d="'+path+'" fill="none" stroke="#171c1c" stroke-width="4"/><path d="'+path+'" fill="none" stroke="#baa47b" stroke-width="1.8"/></g>'+bearing(0,0,6)+'</g>';
  }
  function bell(silver) {
    return '<g transform="translate(511 139)"><g id="bell"><path d="M-42 27Q-30 18 -28 1Q-27 -26 -6 -32Q-7 -40 0 -41Q8 -40 7 -32Q28 -26 29 1Q31 18 44 27L45 31Q1 43 -44 31Z" fill="url(#'+(silver?'silverBell':'bellMetal')+')" stroke="#d1b487" stroke-width="1.5"/><path d="M-40 28Q0 37 42 28M-33 22Q0 30 33 22M-19 -6Q-18 -20 -9 -24" fill="none" stroke="#edd3a0" opacity=".85"/><path d="M-23 4Q-22 -17 -12 -25M24 4Q23 -15 15 -20" fill="none" stroke="#645940"/><ellipse cx="0" cy="31" rx="40" ry="4.8" fill="#42423b" stroke="#d3be96"/><circle cy="34" r="4.5" fill="url(#brass)"/></g><g id="rings" fill="none" stroke="#b9e1c9" stroke-width="2" opacity="0"><path d="M-45 -13q-7 12 -7 23m-1 -29q-9 14 -10 28M44 -13q8 11 8 23m0 -30q9 14 10 28"/></g></g>';
  }
  function render(bellIndex,route) {
    const src = bellIndex && route === "brass" ? "BRASS FEED" : "MASTER SPRING";
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 278" role="img" aria-label="Movement cutaway: '+src.toLowerCase()+', ratio wheel, gated pawl, and '+(bellIndex?'silver':'brass')+' bell.">'+
      '<defs><pattern id="dots" width="15" height="15" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".7" fill="#9bb2a5" opacity=".27"/></pattern><linearGradient id="brass" x2=".9" y2="1" gradientUnits="objectBoundingBox"><stop stop-color="#e7c387"/><stop offset=".24" stop-color="#c49e61"/><stop offset=".55" stop-color="#9f7949"/><stop offset=".82" stop-color="#cba674"/><stop offset="1" stop-color="#aa8959"/></linearGradient><linearGradient id="silver" x2=".85" y2="1"><stop stop-color="#c9cec0"/><stop offset=".42" stop-color="#8c9991"/><stop offset="1" stop-color="#b6b9a8"/></linearGradient><linearGradient id="bellMetal"><stop stop-color="#877652"/><stop offset=".21" stop-color="#d6bb83"/><stop offset=".42" stop-color="#ead0a1"/><stop offset=".62" stop-color="#c3a36d"/><stop offset="1" stop-color="#8a744e"/></linearGradient><linearGradient id="silverBell"><stop stop-color="#75847e"/><stop offset=".36" stop-color="#d9d9c9"/><stop offset=".69" stop-color="#afb6a9"/><stop offset="1" stop-color="#7c857c"/></linearGradient><radialGradient id="deep"><stop stop-color="#253337"/><stop offset="1" stop-color="#141e24"/></radialGradient></defs>'+
      '<rect width="640" height="278" fill="#1d292e"/><rect width="640" height="278" fill="url(#dots)"/><path d="M10 29V15l5 -5h610l5 5v248l-5 5H15l-5 -5V29Z" stroke="#66716e" stroke-width=".6" fill="none"/>'+
      '<g stroke="#67766e" fill="none" opacity=".45"><path stroke-dasharray="6 4 1 4" d="M40 147H594M275 51V227M139 72V213M511 81V203"/><circle cx="276" cy="147" r="85" stroke-dasharray="10 5"/></g>'+
      '<path d="M76 164Q63 150 79 134L102 110Q111 100 130 103L202 113Q217 114 240 98L268 81Q285 70 300 82L386 163Q403 176 429 177L528 177Q544 177 544 192Q544 204 527 204L369 200Q349 201 336 188L285 162Q274 154 259 161L202 181Q184 188 165 179L134 164Q125 160 115 167L101 174Q89 181 76 164Z" fill="#303b3d" stroke="#707c72" stroke-width="1.2"/>'+
      '<path d="M81 162Q71 151 82 137L106 112M291 83L380 168Q397 184 431 182L522 182" fill="none" stroke="#96a097" opacity=".56"/>'+
      screw(89,151)+screw(525,191)+screw(371,187)+dial(139,147,62)+dial(275,146,79)+
      wheel(139,147,65,32,'barrel','silver',8)+coil()+wheel(275,146,74,38,'ratioWheel','brass',12)+wheel(371,161,33,17,'escapeWheel','silver',7)+
      '<g id="pawl"><path d="M355 124l-1 -10 13 0 19 -15 12 9 -7 22 -13 12 -3 -7 11 -13 1 -8 -8 -2 -12 10Z" fill="url(#brass)" stroke="#dfc28d"/><path d="M354 116l6 -1 1 7 -6 1zm21 18l6 2 -4 8 -5 -3z" fill="#a76c59"/></g>'+bearing(391,108,6)+
      '<path d="M394 107L452 87Q459 86 463 93L473 114" fill="none" stroke="#22292a" stroke-width="6"/><path d="M394 106L452 86Q459 85 463 92L473 113" fill="none" stroke="#c2af87" stroke-width="2.8"/><circle cx="475" cy="117" r="6.3" fill="url(#silver)" stroke="#cfc8a8"/>'+
      '<path d="M511 98V85Q511 75 522 75h10v-5h-14q-13 0 -13 12v17" fill="url(#silver)" stroke="#95a196"/>'+bell(bellIndex)+
      '<g fill="none" stroke="#a79d80" stroke-width=".9"><path d="M114 82L99 57H53m219 14 19 -22h52m47 36 16 -27h47m61 118 16 34h48"/></g><g fill="#d7d3bc" font-family="monospace" font-size="10" letter-spacing="1"><text x="50" y="50">'+src+'</text><text x="286" y="42">RATIO WHEEL</text><text x="405" y="52">PAWL</text><text x="507" y="224">'+(bellIndex?'SILVER':'BRASS')+' BELL</text></g>'+
      '<g fill="none" stroke="#94a597" opacity=".7"><path d="M60 227h75m-74 -3v6m15 -6v6m15 -6v6m15 -6v6m15 -6v6m15 -6v6"/></g>'+
      screw(19,19)+screw(621,19)+screw(19,258)+screw(621,258)+'</svg>';
  }
  function pose(frame, tick, ratio) {
    const set = (id, v) => document.getElementById(id)?.setAttribute("transform",v);
    const count = frame?.count || 0;
    set("spring","rotate("+count*9+")");
    set("barrel","rotate("+count*9+")");
    set("ratioWheel","rotate("+(-count*360/ratio)+")");
    set("escapeWheel","rotate("+Math.floor(count/ratio)*17+")");
    set("pawl","rotate("+(frame?.open?0:8)+" 391 108)");
    set("bell","rotate("+(frame?.strike?5:0)+" 0 -39)");
    document.getElementById("rings")?.setAttribute("opacity",frame?.strike?"1":"0");
  }
  window.MovementDrawing = { render, pose };
})();

/* Tidepost's chart is entirely vector artwork so the same plate can go to sea or to print. */
(function (global) {
  'use strict';

  const ink = '#234f4e';
  const sea = '#dcebe3';
  const shore = '#f3eed4';
  const red = '#a94e39';
  const ids = new WeakMap();
  const liveCharts = new WeakMap();
  const pocketPositions = [[60,213], [132,100], [140,313], [226,207], [288,73], [320,313], [398,178]];
  let nextId = 0;

  const coastline = [
    [[-48,7],[-44,1],[-47,-5],[-36,-11],[-29,-12],[-25,-22],[-15,-18],[-9,-24],[3,-21],[10,-15],[23,-18],[29,-11],[41,-10],[48,-3],[43,1],[49,5],[35,10],[31,17],[16,15],[11,21],[0,18],[-12,22],[-18,18],[-31,21],[-30,15],[-42,16]],
    [[-40,7],[-39,-1],[-31,-4],[-31,-13],[-24,-12],[-17,-21],[-8,-19],[-3,-27],[9,-24],[12,-17],[22,-20],[28,-11],[37,-8],[34,-1],[42,5],[32,9],[34,14],[21,14],[11,20],[1,16],[-9,20],[-16,15],[-27,15],[-25,10]],
    [[-50,6],[-44,-1],[-36,-2],[-34,-9],[-21,-10],[-19,-17],[-8,-19],[0,-15],[9,-17],[16,-12],[28,-14],[31,-9],[44,-7],[41,0],[50,5],[41,8],[37,14],[22,13],[17,19],[7,17],[-4,20],[-17,15],[-26,17],[-29,10],[-43,12]],
    [[-49,5],[-40,-1],[-38,-11],[-28,-8],[-25,-17],[-14,-18],[-7,-24],[2,-19],[13,-23],[21,-15],[34,-14],[34,-7],[46,-6],[44,0],[49,4],[37,9],[32,17],[20,13],[9,22],[-2,17],[-8,21],[-19,16],[-31,18],[-30,12],[-42,13]],
    [[-42,7],[-38,-2],[-29,-5],[-27,-15],[-17,-14],[-10,-25],[-1,-22],[7,-27],[14,-18],[24,-17],[25,-10],[35,-11],[38,-4],[45,1],[38,7],[40,11],[27,12],[22,18],[10,16],[1,23],[-9,16],[-17,19],[-21,13],[-36,15],[-31,10]],
    [[-51,6],[-41,0],[-43,-6],[-32,-8],[-25,-15],[-17,-13],[-13,-21],[-3,-18],[2,-23],[14,-18],[21,-19],[27,-11],[36,-12],[42,-5],[39,0],[49,4],[45,11],[32,10],[28,18],[16,17],[10,24],[-1,18],[-15,21],[-23,15],[-35,18],[-33,12],[-45,13]],
    [[-43,9],[-40,0],[-33,-3],[-34,-10],[-24,-10],[-20,-19],[-11,-17],[-4,-26],[7,-24],[12,-17],[23,-18],[27,-10],[36,-6],[33,0],[43,6],[34,9],[31,16],[17,14],[10,21],[0,17],[-10,22],[-15,15],[-26,17],[-28,11]]
  ];

  function escapeText(value) {
    return String(value).replace(/[&<>"']/g, (character) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[character]));
  }

  function randomFor(seed, salt) {
    let value = 2166136261;
    for (const character of `${seed}/${salt}`) value = Math.imul(value ^ character.charCodeAt(0), 16777619);
    return function random() {
      value = (Math.imul(value, 1664525) + 1013904223) >>> 0;
      return value / 4294967296;
    };
  }

  function number(value) { return Number(value.toFixed(1)); }

  function smoothCoast(points) {
    let result = '';
    for (let i = 0; i < points.length; i++) {
      const [x, y] = points[i];
      const [nx, ny] = points[(i + 1) % points.length];
      if (i === 0) {
        const [lx, ly] = points[points.length - 1];
        result = `M${number((x + lx) / 2)},${number((y + ly) / 2)}`;
      }
      result += `Q${number(x)},${number(y)} ${number((x + nx) / 2)},${number((y + ny) / 2)}`;
    }
    return result + 'Z';
  }

  function trees(x, y, size, count) {
    const positions = [[0,0,1],[-7,2,.69],[7,2,.82],[-12,3,.50]];
    return `<g transform="translate(${x} ${y}) scale(${size})" stroke="${ink}" stroke-width=".8" stroke-linejoin="round">${positions.slice(0,count).map(([dx,dy,s]) => `<g transform="translate(${dx} ${dy}) scale(${s})"><path d="M0,-15 -3.3,-8.7 -1.8,-9 -5.6,-3.8 -3.1,-4.3 -6.5,-.2 Q-3.5,.8 -.5,-.4L0,3 .6,0Q3.3,.7 5.8,-.6L2.5,-4 4.4,-3.7 1.8,-8.7 3.1,-8.2Z" fill="#708778"/><path d="M-.3,-11.8 -1.5,-7M-1,-5 -3.4,-2.2" fill="none" stroke="#d2d4b6"/></g>`).join('')}</g>`;
  }

  function house(x, y, size, roof) {
    return `<g transform="translate(${x} ${y}) scale(${size})" stroke="${ink}" stroke-width="1.05" stroke-linejoin="round"><path d="M-7,0 1,1 1,-6 -7,-7Z" fill="#e4dcbc"/><path d="M1,1 8,-1 8,-7 4,-10 1,-6Z" fill="#f4edcf"/><path d="M-9,-6 -5,-11 5,-10 1,-5Z" fill="${roof || '#62796b'}"/><path d="M-3,-4v2m2.5,-1.7v1.8M4,0v-4h1.8v3.3" fill="none" stroke-width="1.1"/></g>`;
  }

  function landmark(index) {
    const buildings = [
      `${trees(-22,1,.93,3)}${house(18,5,.78)}<g stroke="${ink}" stroke-width="1.15" stroke-linejoin="round"><path d="M-13,7 7,9 7,-3 -13,-4Z" fill="#f5e9ca"/><path d="M7,9 15,6 15,-3 11,-10 7,-3Z" fill="#d4ccaa"/><path d="M-16,-4 -10,-13 12,-11 7,-2Z" fill="#687966"/><path d="M-9,-8 8,-6M-8,-11 3,-10" stroke="#b9bd9f" stroke-width=".75"/><path d="M-8,5v-5h3v5m7,-3v-3h2v4" fill="${ink}" stroke="none"/><path d="M4,-12v-16" fill="none"/><path d="M4,-28q5,-3 11,.5l-3.1,2.5 2,2q-5,-2 -9.9,-.1Z" stroke="none" fill="${red}"/><path d="M-13,8 7,10 16,7" fill="none"/></g>`,
      `${trees(20,5,.82,2)}${house(-12,5,.8)}<g stroke="${ink}" stroke-linejoin="round"><path d="M-4,6 -2,-19 4,-19 7,6Z" fill="#f6efd2" stroke-width="1.2"/><path d="M-2.9,-9 5,-10 5.6,-5 -3.5,-4Z" fill="#a8614b" stroke="none"/><path d="M-3.4,-20v-5H5v5Z" fill="#d3dfd1" stroke-width="1.1"/><path d="m-5,-25 6,-5.2 6,5.2Z" fill="#597463" stroke-width="1.1"/><path d="M1,-30v-3m-.2,8v4M-5,-19h12M-4,-17h10M1,6v-4M1,-13v2" fill="none" stroke-width="1.1"/><path d="M-6,7h15" fill="none" stroke-width="1.6"/></g>`,
      `${trees(-26,2,.61,2)}${house(-14,5,.9,'#788276')}${house(20,7,.64)}<g stroke="${ink}" stroke-linecap="round" stroke-linejoin="round"><path d="M-3,8v-23M18,5v-23" stroke-width="1.35"/><path d="M-3,-14q8,4 21,-3m-21,9q9,4 21,-3" fill="none" stroke-width=".7"/><path d="M-2,-13q3,1.5 7,1.3l-.6,8.5q-4,1 -7,-1Z" fill="#527d81" stroke-width=".7"/><path d="M7,-12q4,-.1 9,-3.4l.4,8.7q-4,3 -9,2.8Z" fill="#859fa0" stroke-width=".7"/><path d="M.2,-11v6M3,-11v6m6,-6v5m3,-6v5" fill="none" stroke="#c2cfbb" stroke-width=".6"/></g>`,
      `${trees(-24,0,.7,2)}${house(-15,4,.89,'#8b7963')}${house(15,0,.88)}${house(23,9,.66,'#8b7963')}<g stroke="${ink}" stroke-width="1.05" stroke-linejoin="round"><path d="M-5,7 -5,-14 2,-15 6,-11 6,7Z" fill="#ece3c2"/><path d="M-7,-13 -.5,-22 7,-12 2,-13Z" fill="#647963"/><path d="M-.5,-22v-4M-1,6V1h2v5" fill="none"/><circle cx="-.1" cy="-8" r="3.2" fill="#f6efd5" stroke-width=".8"/><path d="M-.1,-10v2.2l1.5,.8" fill="none" stroke-width=".75"/></g>${house(-5,10,.74)}`,
      `<g stroke="${ink}" stroke-linejoin="round" stroke-linecap="round"><path d="M-31,5 -23,-4 -17,-6 -8,-19 -5,-18 0,-24 12,-7 16,-10 30,5Q12,0 3,4Q-9,4 -20,6Z" fill="#d0d1b3" stroke-width="1.05"/><path d="m0,-24 1,11 4,10 -8,-8 -6,12 1,-15 -7,6 -5,9M12,-7l3,5 2,-6 4,7" fill="#97aa91" stroke-width=".7"/><path d="m-20,-2 4,-2m9,-8 -3,7m12,-13 3,6m0,6 4,3m-19,0 5,-3" fill="none" stroke-width=".7"/></g><g transform="translate(-1 -18)" stroke="${ink}" stroke-linejoin="round" stroke-width="1"><path d="M-3.7,2 -2,-12 2,-12 4,2Z" fill="#edf0d3"/><path d="M-2.5,-4h5l.3,2h-5.6Z" fill="#7a8b70" stroke="none"/><path d="M-2.7,-12v-4.5h5.4v4.5Z" fill="#e3d6a0"/><path d="m-4,-16.5 4,-4 4,4Z" fill="#637668"/><path d="M-4,-11.5h8m-4,-4.4v3" fill="none"/></g>${trees(-20,8,.68,3)}${trees(23,10,.62,2)}`,
      `${trees(-25,2,.72,2)}${house(-15,5,.96,'#8d8069')}${house(23,5,.75)}<g stroke="${ink}" stroke-linecap="round" stroke-linejoin="round"><path d="M-11,9Q-13,-12 2,-24q-10,15 -9,33Z" fill="#f5ecd3" stroke-width="1"/><path d="M14,8Q17,-9 4,-22q9,17 6,31Z" fill="#f5ecd3" stroke-width="1"/><path d="M-7,8Q-7,-5 -1,-11m11,17q.6,-7 -1.5,-12" fill="none" stroke="#a79e82" stroke-width=".8"/><path d="M-12,10q13,2 27,-1m-25,4q12,1 21,-1" fill="none" stroke="#7a8b73" stroke-width=".65"/></g>`,
      `${house(-17,7,.7,'#8b7963')}<g stroke="${ink}" stroke-linejoin="round" stroke-width="1.15"><path d="M-4,8 2,-11 7,-15 6,-7 13,-13 18,-15 14,-9 8,-5 5,8Z" fill="#888a6d"/><path d="M-14,-11q3,-4 5,-4 0,-5 7,-5 4,-5 9,-2 6,-2 9,3l-2,3q-7,4 -14,1 -5,4 -14,4Zm15,-11q4,-7 10,-8 6,0 9,4 5,1 6,4 -10,2 -16,-1L6,-20Z" fill="#788b72"/><path d="M-8,-14q9,-4 17,-4m0,-7q7,-2 13,1" fill="none" stroke="#bec7a8" stroke-width=".85"/><path d="M-10,10q8,-3 15,-1l8,1" fill="none"/></g>`
    ];
    return buildings[index % buildings.length];
  }

  function makeIsland(seed, index, prefix) {
    const random = randomFor(seed, `island-${index}`);
    const coast = smoothCoast(coastline[index % coastline.length].map(([x,y]) => [x + (random()-.5)*4.1, y + (random()-.5)*3.7]));
    const highlights = [];
    const etching = [];
    for (let i = 0; i < 25; i++) {
      const x = number(random()*86-43), y = number(random()*23-5);
      const w = number(random()*3.1+1);
      etching.push(`<path d="M${x},${y}q${w},.4 ${w+1},-.7"/>`);
    }
    for (let i = -45; i < 46; i += 3) {
      const x = number(i + random()*1.2);
      highlights.push(`M${x},-16l-5,45`);
    }
    const landId = `${prefix}-land-${index}`;
    return `<g class="chart-island"><defs><clipPath id="${landId}"><path d="${coast}"/></clipPath></defs>
      <g fill="none" stroke-linejoin="round"><path d="${coast}" transform="translate(0 1.5) scale(1.29 1.48)" stroke="#91aaa0" stroke-width=".69" stroke-dasharray="20 2 7 2"/><path d="${coast}" transform="translate(0 2) scale(1.16 1.28)" fill="#c7dcd0" fill-opacity=".6" stroke="#8aa79a" stroke-width=".72"/><path d="${coast}" transform="translate(0 2) scale(1.075 1.14)" fill="#b9cfc2" stroke="#e9f0de" stroke-width="1"/></g>
      <g transform="translate(0 3.4)"><path d="${coast}" fill="#9aa68b" stroke="${ink}" stroke-width="1.0"/><path d="${highlights.join('')}" clip-path="url(#${landId})" fill="none" stroke="#557365" stroke-width=".8"/></g>
      <path class="chart-land-top" d="${coast}" fill="${shore}" stroke="#4c6b5b" stroke-width="1.05"/>
      <g clip-path="url(#${landId})"><path d="${coast}" transform="translate(0 -1) scale(.87 .78)" fill="#e5e3c7" stroke="#acb59b" stroke-width=".68"/>
        <path d="M-45,10q11,-9 20,-5t14,-1 14,-1 18,-1 25,-6M-44,14q14,-10 22,-5t16,-1 17,-2 22,-3M-32,-7q11,4 24,-4t21,-1 18,-4" stroke="#a4af92" stroke-width=".73" fill="none"/>
        <g stroke="#9ca68b" fill="none" stroke-width=".7" stroke-linecap="round">${etching.join('')}</g></g>
      ${landmark(index)}</g>`;
  }

  function mailSeal(delivered, pocket) {
    return `<g class="chart-mail" transform="${pocket ? 'translate(31 -20) scale(1.4)' : 'translate(42 -24)'}"><circle r="11" fill="${delivered ? '#557567' : red}" stroke="#f3e8cf" stroke-width="2"/>${delivered ? '<path d="m-4,0 2.6,3 5.8,-6" fill="none" stroke="#fff3d6" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>' : '<rect x="-5.4" y="-3.8" width="10.8" height="7.6" rx=".6" fill="none" stroke="#fff3d6" stroke-width="1.05"/><path d="m-5,-3.1 5,3.8 5,-3.8" stroke="#fff3d6" stroke-width="1" fill="none"/>'}</g>`;
  }

  function vessel() {
    return `<g class="chart-vessel" transform="translate(-37 19) scale(1.15)"><path d="M-17,5q6,2 12,1m2,5q6,1 12,-.4m-21,-1.5q4,1 8,.4M4,6q6,1 12,-.4" stroke="#659289" stroke-width=".95" fill="none" stroke-linecap="round"/>
      <path d="M-1.7,-20Q-4,-9 -12,-2Q-7,-3 -2,-2Z" fill="#f7e8c4" stroke="${ink}" stroke-width="1.05"/><path d="M.2,-20V-3L12,-2Q6,-8 .2,-20Z" fill="#fff3d7" stroke="${ink}" stroke-width="1.05"/><path d="M1,-15 8,-4M-3,-10l-3,5" stroke="#aeaa8a" stroke-width=".65" fill="none"/><path d="M-.6,1v-26" stroke="${ink}" stroke-width="1.15"/><path d="M-.1,-24.6 8,-23 0,-20.5Z" fill="${red}"/>
      <path d="M-15,-.2Q-2,2 15,-1.7L9.6,4.3Q1,7 -9,4.5Z" fill="${ink}" stroke="#e0e6cd" stroke-width=".8"/><path d="M-11,1.5Q0,3.6 11,.9" stroke="#eddfbb" stroke-width=".65" fill="none"/></g>`;
  }

  function compass(pocket) {
    const shortPoints = [45,135,225,315].map(a => `<g transform="rotate(${a})"><path d="M0,-17 2.5,-2 0,0Z" fill="#749083"/><path d="M0,-17 -2.5,-2 0,0Z" fill="#e5ebd8" stroke="#6b8579" stroke-width=".5"/></g>`).join('');
    const longPoints = [0,90,180,270].map(a => `<g transform="rotate(${a})"><path d="M0,-25 4,0 0,0Z" fill="${ink}"/><path d="M0,-25 -4,0 0,0Z" fill="#f1eed8" stroke="${ink}" stroke-width=".65"/></g>`).join('');
    return `<g class="chart-compass" transform="${pocket ? 'translate(39 55) scale(.86)' : 'translate(64 72)'}" aria-hidden="true"><circle r="18.5" fill="none" stroke="#739183" stroke-width=".7"/><circle r="15.5" fill="none" stroke="#809b8c" stroke-width=".55"/><path d="M-30,0h60M0,-29v58" stroke="#69877b" stroke-width=".55"/>${shortPoints}${longPoints}<circle r="2.1" fill="${ink}"/><text y="-31" text-anchor="middle" fill="${ink}" font-family="Georgia,serif" font-size="11" font-weight="bold">N</text></g>`;
  }

  function scaleBar(pocket) {
    return `<g transform="${pocket ? 'translate(25 384)' : 'translate(41 406)'}" fill="${ink}" aria-hidden="true"><path d="M0,0h49v3H0Z" fill="#e1e8d7" stroke="#526f63" stroke-width=".75"/><path d="M0,0h12.25v3H0ZM24.5,0h12.25v3H24.5Z" fill="#526f63"/><path d="M0,-2v5m24.5,-5v5M49,-2v5" fill="none" stroke="#526f63" stroke-width=".7"/><g font-family="Georgia,serif" font-size="7.4" fill="#4e7166"><text y="-4">0</text><text x="23" y="-4">2</text><text x="47" y="-4">4</text></g><text x="56" y="3.6" fill="#4e7166" font-size="8">海里</text></g>`;
  }

  function frame(width, height) {
    const ticks = [];
    for (let x = 18; x <= width-18; x += 10) {
      const length = (x-18)%50 === 0 ? 6 : 2.5;
      ticks.push(`M${x},10v${length}M${x},${height-10}v-${length}`);
    }
    for (let y = 20; y <= height-20; y += 10) {
      const length = (y-20)%50 === 0 ? 6 : 2.5;
      ticks.push(`M10,${y}h${length}M${width-10},${y}h-${length}`);
    }
    return `<g fill="none" stroke="#789285" stroke-width=".6" aria-hidden="true"><rect x="9.5" y="9.5" width="${width-19}" height="${height-19}"/><path d="${ticks.join('')}"/><path d="M9,22V9h13M${width-22},9h13v13M9,${height-22}v13h13M${width-22},${height-9}h13v-13" stroke="#4c7165" stroke-width="1.1"/></g>`;
  }

  function waves(x, y, size) {
    return `<g transform="translate(${x} ${y}) scale(${size})" fill="none" stroke="#91afa3" stroke-width=".85" stroke-linecap="round"><path d="M-12,0q3,1.9 6,0 3,1.8 6,0M4,0q3,1.8 6,0m-16,4q3,1.6 6,0 3,1.6 6,0"/></g>`;
  }

  function seaDetails(board, pocket) {
    if (pocket) return `<g class="chart-sea-details" aria-hidden="true">${[[73,139],[217,59],[379,58],[43,310],[260,273],[402,353]].map(([x,y]) => waves(x,y,.74)).join('')}</g>`;
    const spots = [[131,62,.78],[316,59,.9],[583,51,.66],[355,119,.69],[85,156,.72],[537,164,.81],[715,88,.62],[77,341,.8],[324,308,.69],[438,344,.68],[637,275,.67],[692,348,.75],[365,397,.78],[152,383,.75],[604,408,.75]];
    const soundings = [[142,139],[305,89],[399,46],[607,98],[482,213],[39,211],[145,323],[335,353],[445,393],[682,247],[625,346],[227,422],[691,407]];
    const random = randomFor(board.seed, 'soundings');
    const clear = (x,y) => board.ports.every(p => Math.abs(p.x-x)>69 || Math.abs(p.y-y)>58);
    return `<g class="chart-sea-details" aria-hidden="true">${spots.filter(([x,y]) => clear(x,y)).map(([x,y,size]) => waves(x,y,size)).join('')}
      <g fill="#67897c" font-family="Georgia,serif" font-style="italic" opacity=".75" font-size="8">${soundings.filter(([x,y]) => clear(x,y)).map(([x,y]) => `<text x="${x}" y="${y}">${Math.floor(random()*18+3)}<tspan dy="1.2" font-size="5.5">${Math.floor(random()*8)}</tspan></text>`).join('')}</g>
      <g fill="#637c6e" font-family="Georgia,serif" font-size="7" letter-spacing="1" text-anchor="middle"><text x="317" y="24">121° 20′</text><text x="589" y="24">121° 40′</text><text transform="translate(22 318) rotate(-90)">24° 10′</text></g></g>`;
  }

  function placeBuoy(a, b, mx, my, obstacles, clearance) {
    let bestPoint, bestSpace = -1;
    // Search outwards from mid-passage, keeping the pilot buoy clear of harbors and type.
    for (const t of [.5,.45,.55,.4,.6,.35,.65,.3,.7,.25,.75,.2,.8]) {
      const u = 1-t;
      const x = number(u*u*a.x + 2*u*t*mx + t*t*b.x);
      const y = number(u*u*a.y + 2*u*t*my + t*t*b.y);
      let space = Infinity;
      for (const [left,top,right,bottom] of obstacles) {
        const dx = Math.max(left-x, 0, x-right), dy = Math.max(top-y, 0, y-bottom);
        space = Math.min(space, Math.hypot(dx,dy));
      }
      if (space >= clearance) return [x,y];
      if (space > bestSpace) { bestSpace = space; bestPoint = [x,y]; }
    }
    return bestPoint;
  }

  function route(edge, ports, phase, at, reachable, pocket, live, obstacles) {
    const a = ports.get(edge.a), b = ports.get(edge.b);
    if (!a || !b) return '';
    const dx = b.x-a.x, dy = b.y-a.y, length = Math.hypot(dx,dy) || 1;
    // The same two ports always use the same fairway, whichever endpoint is listed first.
    const hash = `${[String(a.id),String(b.id)].sort().join('-')}`;
    const sign = (randomFor(hash,'arc')() >= .5 ? 1 : -1) * (String(a.id)<String(b.id) ? 1 : -1);
    const bow = Math.min(25, length*.085) * sign;
    const mx = number((a.x+b.x)/2-dy/length*bow), my = number((a.y+b.y)/2+dx/length*bow);
    const d = `M${a.x} ${a.y}Q${mx} ${my} ${b.x} ${b.y}`;
    const open = !!(edge.mask & (1 << phase));
    const destination = a.id === at ? b : b.id === at ? a : null;
    const outbound = live && open && destination && reachable.has(destination.id);
    const closedInk = pocket ? '#6a8478' : '#7e9588';
    const line = `<path class="chart-route ${open ? 'is-open' : 'is-closed'}${outbound ? ' is-reachable' : ''}" d="${d}" fill="none" stroke="${outbound ? '#1d5651' : open ? '#316d66' : closedInk}" stroke-width="${outbound ? (pocket ? 3.7 : 3.1) : open ? (destination ? 2.7 : 2) : pocket ? 2.1 : 1.8}" ${open ? '' : 'stroke-dasharray="4 6"'} stroke-linecap="round"/>`;
    if (!outbound) return line;
    // A round, directional buoy makes the immediate passage identifiable in grayscale.
    const [x,y] = placeBuoy(a,b,mx,my,obstacles,pocket ? 12.4 : 9);
    const bearing = number(Math.atan2(dy,dx)*180/Math.PI + (destination===b ? 0 : 180));
    return `<path d="${d}" fill="none" stroke="#edf0db" stroke-width="${pocket ? 6.7 : 5.6}" stroke-linecap="round"/>${line}<g class="chart-course-buoy" transform="translate(${x} ${y})"><circle r="${pocket ? 9 : 6.4}" fill="#f7f0d9" stroke="${ink}" stroke-width="1.4"/><path transform="rotate(${bearing}) scale(${pocket ? 1.22 : 1})" d="M-2.8,0H2.8M.1,-2.9 3.1,0 .1,2.9" stroke="${ink}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" fill="none"/></g>`;
  }

  function draw(container, board, state, onPort, layout) {
    const pocket = layout === 'pocket' || layout === 'compact';
    const live = container.id === 'chart';
    const width = pocket ? 460 : 760, height = pocket ? 416 : 460;
    const mapPorts = board.ports.map((p,index) => pocket && pocketPositions[index] ? { ...p, x: pocketPositions[index][0], y: pocketPositions[index][1] } : p);
    const reachable = new Set();
    if (live && state.delivered !== ((1 << board.targets.length)-1)) {
      for (const {a,b,mask} of board.edges) {
        if (!(mask & (1 << state.phase))) continue;
        if (a === state.at) reachable.add(b);
        if (b === state.at) reachable.add(a);
      }
    }
    if (!ids.has(container)) ids.set(container, `tidechart-${++nextId}`);
    const prefix = ids.get(container);
    const ports = new Map(mapPorts.map(p => [p.id,p]));
    const documentRef = container.ownerDocument;
    const focused = documentRef.activeElement;
    const focusIndex = container.contains(focused) && focused.hasAttribute('data-chart-port') ? focused.getAttribute('data-chart-port') : null;
    const obstacles = [];
    const portMarkup = mapPorts.map((p,index) => {
      const current = p.id === state.at, targetIndex = board.targets.indexOf(p.id);
      const isTarget = targetIndex >= 0, delivered = isTarget && !!(state.delivered & (1 << targetIndex));
      const name = escapeText(p.name);
      const canSail = reachable.has(p.id);
      const fontSize = layout === 'pocket' ? 21.5 : layout === 'compact' ? 18.5 : layout === 'medium' ? 20 : 17;
      const spacing = pocket ? .35 : 1.5;
      const labelY = pocket ? 45 : 49;
      const tagWidth = Array.from(String(p.name)).length * (pocket ? fontSize+spacing : 21) + (pocket ? 10 : 13);
      const {x,y} = p;
      obstacles.push([x-tagWidth/2, y+(pocket ? 20 : 26), x+tagWidth/2, y+(pocket ? 55 : 58)]);
      obstacles.push([x-(pocket ? 44 : 57), y-(pocket ? 28 : 35), x+(pocket ? 44 : 57), y+(pocket ? 21 : 27)]);
      if (isTarget) obstacles.push([x+(pocket ? 15 : 29), y-37, x+(pocket ? 48 : 55), y-(pocket ? 4 : 11)]);
      const description = [name, current ? '邮船所在港' : '', canSail ? '本潮可直达' : '', isTarget ? (delivered ? '已投递' : '待投递') : ''].filter(Boolean).join('，');
      return `<g transform="translate(${Number(p.x)} ${Number(p.y)})" class="chart-port${current ? ' is-current' : ''}${canSail ? ' is-reachable' : ''}" data-chart-port="${index}"${typeof onPort === 'function' ? ` role="button" tabindex="0" aria-label="${description}"` : ` aria-label="${description}"`}><title>${description}</title>
        <rect x="${pocket ? -49 : -61}" y="${pocket ? -37 : -40}" width="${pocket ? 98 : 122}" height="${pocket ? 91 : 95}" rx="17" fill="#ffffff" fill-opacity="0" pointer-events="all"/><ellipse class="chart-focus" cx="0" cy="0" rx="${pocket ? 45 : 59}" ry="${pocket ? 31 : 37}" fill="none" stroke="${ink}" stroke-width="1.6" stroke-dasharray="3 4" opacity="0"/>
        <g${pocket ? ' transform="scale(.76)"' : ''}>${makeIsland(board.seed,index,prefix)}${current ? vessel() : ''}</g>${isTarget ? mailSeal(delivered,pocket) : ''}
        ${current || canSail ? `<rect class="${current ? 'chart-current-tag' : 'chart-arrival-tag'}" x="${-tagWidth/2}" y="${pocket ? 24.5 : 29.5}" width="${tagWidth}" height="${pocket ? 26.5 : 25.5}" rx="2" fill="${current ? ink : '#eef1df'}" stroke="${current ? 'none' : '#629083'}" stroke-width="1.2"/>` : ''}
        <text class="chart-port-name" x="0" y="${labelY}" text-anchor="middle" fill="${current ? '#fcf3dc' : ink}" stroke="${current || canSail ? 'none' : sea}" stroke-width="5" stroke-linejoin="round" paint-order="stroke" font-size="${fontSize}" font-weight="700" letter-spacing="${spacing}">${name}</text></g>`;
    }).join('');
    container.innerHTML = `<svg class="tide-chart-svg" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}" role="group" aria-labelledby="${prefix}-title" preserveAspectRatio="xMidYMid meet" style="display:block;width:100%;height:auto;max-width:100%" font-family="'Songti SC','Noto Serif CJK SC','Source Han Serif SC','SimSun',serif"><title id="${prefix}-title">潮汐邮局航海图</title><defs>
      <pattern id="${prefix}-grid" width="54" height="47" patternUnits="userSpaceOnUse" x="0" y="2"><path d="M54,0H0V47" stroke="#8da69c" stroke-width=".65" fill="none"/><path d="M25,23.5h4m-2,-2v4" fill="none" stroke="#a5bbb0" stroke-width=".57"/></pattern>
      <pattern id="${prefix}-flecks" width="39" height="31" patternUnits="userSpaceOnUse"><path d="M2,7h.8m17,9h1m11,8h.5m-20,4h.6" stroke="#688e7e" stroke-width=".55" stroke-linecap="round"/></pattern>
      <radialGradient id="${prefix}-wash" cx="49%" cy="45%" r="73%"><stop offset="0" stop-color="#e6efe4"/><stop offset=".65" stop-color="${sea}"/><stop offset="1" stop-color="#cddfd3"/></radialGradient></defs>
      <style>.tide-chart-svg .chart-port[role=button]{cursor:pointer;outline:none}.tide-chart-svg .chart-port[role=button]:focus-visible .chart-focus{opacity:1}.tide-chart-svg .chart-port[role=button]:hover .chart-port-name{text-decoration:underline;text-underline-offset:3px}</style>
      <rect class="chart-sea" width="${width}" height="${height}" fill="url(#${prefix}-wash)"/><rect class="chart-grid" x="10" y="10" width="${width-20}" height="${height-20}" fill="url(#${prefix}-grid)" opacity=".62"/><rect width="${width}" height="${height}" fill="url(#${prefix}-flecks)" opacity=".32"/>${frame(width,height)}${seaDetails(board,pocket)}${compass(pocket)}${scaleBar(pocket)}
      <g class="chart-routes" aria-hidden="true">${board.edges.map(edge => route(edge, ports, state.phase, state.at, reachable, pocket, live, obstacles)).join('')}</g>${portMarkup}</svg>`;
    if (typeof onPort === 'function') {
      container.querySelectorAll('[data-chart-port]').forEach((group,index) => {
        group.addEventListener('click', () => onPort(board.ports[index].id));
        group.addEventListener('keydown', event => {
          if (event.key !== 'Enter' && event.key !== ' ') return;
          event.preventDefault();
          if (!event.repeat) onPort(board.ports[index].id);
        });
      });
      if (focusIndex !== null) container.querySelector(`[data-chart-port="${focusIndex}"]`)?.focus();
    }
  }

  function chartLayout(width) {
    if (width > 0 && width <= 425) return 'pocket';
    if (width > 0 && width <= 535) return 'compact';
    if (width > 0 && width <= 670) return 'medium';
    return 'wide';
  }

  function render(container, board, state, onPort) {
    if (container.id !== 'chart') {
      draw(container, board, state, onPort, 'wide');
      return;
    }
    let view = liveCharts.get(container);
    if (!view) {
      view = {};
      liveCharts.set(container, view);
      const updateWidth = () => {
        const width = container.clientWidth;
        if (!width || !view.board) return;
        const next = chartLayout(width);
        if (next === view.layout) return;
        view.layout = next;
        draw(container, view.board, view.state, view.onPort, next);
      };
      if (typeof ResizeObserver !== 'undefined') {
        view.observer = new ResizeObserver(updateWidth);
        view.observer.observe(container);
      } else {
        global.addEventListener('resize', updateWidth);
      }
    }
    Object.assign(view, {board, state, onPort, layout: chartLayout(container.clientWidth)});
    draw(container, board, state, onPort, view.layout);
  }

  global.TideChart = { render };
})(window);

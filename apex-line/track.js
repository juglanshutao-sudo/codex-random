/* Circuit survey drawing and sector selection. Distances in the SVG are metres. */
(function (root) {
  'use strict';

  const ns = 'http://www.w3.org/2000/svg';
  const orange = '#ff7136';
  const ink = '#202522';
  const mono = 'ui-monospace, SFMono-Regular, Consolas, "Liberation Mono", monospace';
  let serial = 0;

  function element(parent, tag, attrs, content) {
    const node = document.createElementNS(ns, tag);
    for (const [key, value] of Object.entries(attrs || {})) node.setAttribute(key, value);
    if (content !== undefined) node.textContent = content;
    parent.appendChild(node);
    return node;
  }

  function path(parent, d, attrs) {
    return element(parent, 'path', {d, ...attrs});
  }

  function line(parent, d, color, width, extra) {
    return path(parent, d, {fill: 'none', stroke: color, 'stroke-width': width, ...extra});
  }

  function pointList(points, close = false) {
    return points.map((p, i) => (i ? 'L' : 'M') + p.x.toFixed(2) + ',' + p.y.toFixed(2)).join(' ') + (close ? 'Z' : '');
  }

  function shifted(p, offset) {
    return {x: p.x + offset*p.nx, y: p.y + offset*p.ny};
  }

  function text(parent, x, y, value, attrs) {
    return element(parent, 'text', {x, y, 'font-family': mono, ...attrs}, value);
  }

  function patterns(defs, id) {
    const grid = element(defs, 'pattern', {id: id+'grid', width: 24, height: 24, patternUnits: 'userSpaceOnUse'});
    line(grid, 'M24 0H0V24', '#303832', 0.65);
    const major = element(defs, 'pattern', {id: id+'major', width: 96, height: 96, patternUnits: 'userSpaceOnUse'});
    line(major, 'M96 0H0V96', '#414a42', 0.75);
    line(major, 'M92 96h4v-4 M0 4V0h4', '#60675c', 1);
    const hatch = element(defs, 'pattern', {id: id+'hatch', width: 5, height: 5, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(32)'});
    line(hatch, 'M0 0V5', '#596052', 1.4);
    const pit = element(defs, 'pattern', {id: id+'bay', width: 9, height: 12, patternUnits: 'userSpaceOnUse'});
    element(pit, 'rect', {width: 9, height: 12, fill: '#3a423a'});
    line(pit, 'M1 0V12', '#586055', 0.9);
    const checks = element(defs, 'pattern', {id: id+'checks', width: 6, height: 6, patternUnits: 'userSpaceOnUse'});
    element(checks, 'rect', {width: 6, height: 6, fill: '#252b26'});
    path(checks, 'M0 0h3v3H0zM3 3h3v3H3z', {fill: '#e5e5d9'});
  }

  function sitePlan(map, id) {
    for (const fill of [ink, 'url(#'+id+'grid)', 'url(#'+id+'major)']) {
      element(map, 'rect', {width: 808, height: 400, fill});
    }
    const grounds = element(map, 'g', {'pointer-events': 'none'});
    // A service loop, garage block and pit exit share the front straight.
    line(grounds, 'M119 268l48-48q7-6 15-6h89q10 0 16 7l48 54q7 8 17 8h110q15 0 24 12l31 43', '#303831', 4);
    line(grounds, 'M177 316l51-27q8-4 18-4h78', '#303831', 3);
    path(grounds, 'M195 335l48-25q8-4 16-4h176q12 0 23 6l52 30-9 3-50-19q-8-3-17-3H252q-10 0-18 4l-32 14z', {fill:'#2d352f',stroke:'#465047','stroke-width':1.1});
    const entry = 'M154 317q40 29 67 15l20-9q8-4 17-4h176q11 0 22 5l28 13q19 9 39 7';
    line(grounds, entry, '#525a50', 5.5);
    line(grounds, entry, '#393f38', 3.5);
    element(grounds, 'rect', {x:252, y:296, width:151, height:11, fill:'url(#'+id+'bay)', stroke:'#566054','stroke-width':0.85});
    element(grounds, 'rect', {x:408, y:296, width:23, height:11, fill:'#3a423b', stroke:'#566054','stroke-width':0.85});
    line(grounds, 'M253 311H429', '#687063', 0.8, {'stroke-dasharray':'5 4'});
    text(grounds, 324, 291, 'PIT LANE', {'font-size':8.5, 'text-anchor':'middle', fill:'#859082','letter-spacing':1.7});

    // Stepped stands along the west infield, with breaks between sections.
    const stands = element(grounds, 'g', {transform:'translate(134 223) rotate(47)', fill:'#384137',stroke:'#576051','stroke-width':0.8});
    for (const [x, w] of [[0,28],[32,28],[64,20]]) {
      element(stands, 'rect',{x, y:-2,width:w,height:10});
      line(stands, 'M'+(x+2)+' 1h'+(w-4)+'m0 3h-'+(w-4), '#535d4e', 0.8);
    }
    // A compact plan orientation marker and physical scale.
    const compass = element(grounds, 'g', {transform:'translate(35 37)'});
    line(compass,'M0 11V-7', '#a0aa98',1);
    path(compass,'M0-9l-4 10 4-2 4 2z', {fill:'#a0aa98'});
    text(compass,0,-14,'N',{'font-size':9,'text-anchor':'middle',fill:'#b1b7aa'});
    const scale = element(grounds,'g',{transform:'translate(672 375)'});
    line(scale,'M0-4v4h100v-4 M50 0v-3', '#8b9485',1.15);
    text(scale,100,-7,'100 m',{'text-anchor':'end','font-size':9,fill:'#a9b0a2'});
  }

  function surface(map, model, id) {
    const center = model.center, width = model.halfWidth;
    const asphalt = pointList(center, true);
    // Offset samples put the gravel, rumble strips and road on the same alignment.
    for (const [a,b,direction,depth] of [[181,231,1,11],[250,294,1,9],[333,371,-1,9],[416,459,1,9],[517,562,1,10]]) {
      const samples = center.slice(a,b+1);
      const inner = samples.map(p => shifted(p, direction*(width+1.4)));
      const outer = samples.map((p,i) => shifted(p, direction*(width+2+depth*Math.sin(Math.PI*i/(b-a)))));
      const d = pointList(inner.concat(outer.reverse()),true);
      path(map, d, {fill:'#384034',stroke:'#4e574b','stroke-width':0.8});
      path(map, d, {fill:'url(#'+id+'hatch)'});
    }
    line(map, asphalt, '#171c18', 2*width+7, {'stroke-linejoin':'round',opacity:0.75});
    line(map, asphalt, '#68705f', 2*width+2.5, {'stroke-linejoin':'round'});
    line(map, asphalt, '#484d47', 2*width, {'stroke-linejoin':'round'});
    for (const [start,end,side] of [[100,126,-1],[132,155,1],[187,219,-1],[247,291,-1],[332,372,1],[419,451,-1],[476,501,1],[515,557,-1],[585,607,-1]]) {
      const curb = pointList(center.slice(start,end+1).map(p => shifted(p, side*(width-0.8))));
      line(map,curb,'#d6d0b9',3.6);
      line(map,curb,'#be5844',3.6,{'stroke-dasharray':'7.5 7.5'});
    }
    for (const i of [46,173,312,398,567]) {
      const p = center[i], at = shifted(p, 7);
      const angle = Math.atan2(-p.nx,p.ny)*180/Math.PI;
      path(map,'M-4.8-2.1L0 0l-4.8 2.1M0-2.1L4.8 0 0 2.1',
        {transform:'translate('+at.x+' '+at.y+') rotate('+angle+')',stroke:'#acb0a0','stroke-width':1.2,fill:'none'});
    }
    const finish = center[0], angle = Math.atan2(-finish.nx, finish.ny)*180/Math.PI;
    const gantry = element(map,'g',{transform:'translate('+finish.x+' '+finish.y+') rotate('+angle+')'});
    element(gantry,'rect',{x:-3,y:-width,width:6,height:width*2,fill:'url(#'+id+'checks)'});
    line(gantry, 'M0 16v10h8','#8d9687',0.9);
    text(gantry,11,29,'S/F',{'font-size':9.5,fill:'#c6cabb','letter-spacing':1});
  }

  const tagPositions = [
    [625,353],[667,294],[770,149],[635,29],
    [469,245],[275,36],[143,113],[38,247]
  ];

  const modes = [
    {name:'保电', color:'#69c7ac', dash:'0.1 7.5'},
    {name:'均衡', color:'#f5c568', dash:'10 7'},
    {name:'强推', color:'#ff7136', dash:'none'}
  ];

  function zoneControl(roads, labels, model, i, onSelect) {
    const zone = model.zones[i], center = model.center;
    const position = center[zone.gateIndex];
    const points = center.slice(zone.index,zone.end);
    points.push(center[zone.end%center.length]);
    const d = pointList(points), code = 'S'+String(i+1).padStart(2,'0');
    const [tx,ty] = tagPositions[i];
    const band = line(roads,d,ink,8,{'data-zone-band':i,'pointer-events':'none'});
    const strip = line(roads,d,ink,3.8,{'data-zone-line':i,'stroke-linecap':'round','pointer-events':'none'});
    if (zone.index !== 0) {
      const cut = center[zone.index];
      line(roads,pointList([shifted(cut,-10),shifted(cut,10)]),'#c5cbbd',1,{'pointer-events':'none',opacity:0.75});
    }
    const roadHit = line(roads,d,'transparent',model.halfWidth*2+2,{
      'data-zone-hit':i,'pointer-events':'stroke',cursor:'pointer'
    });
    const group = element(labels,'g',{
      class:'apex-gate','data-gate':i,tabindex:0,role:'button'
    });
    const leader = line(group,'','currentColor',1.15);
    const focus = element(group,'circle',{cx:position.x,cy:position.y,class:'apex-focus',fill:'none',stroke:'currentColor','stroke-width':1.2});
    const handle = element(group,'circle',{cx:position.x,cy:position.y,class:'apex-handle',stroke:'currentColor',fill:ink});
    const dot = element(group,'circle',{cx:position.x,cy:position.y,class:'apex-core',fill:'currentColor'});
    // Keep the anchor squarely on the road. The full road and label are selectable.
    const tag = element(group,'g',{class:'apex-tag'});
    element(tag,'rect',{x:-24,y:-16,width:48,height:32,fill:'transparent'});
    element(tag,'rect',{class:'apex-plate',x:-18,y:-9,width:36,height:18,rx:2,'stroke-width':1});
    text(tag,0,0,code,{'text-anchor':'middle','dominant-baseline':'central','font-size':11.8,'font-weight':700,'letter-spacing':0.25});
    function choose() {
      group.focus({preventScroll:true});
      onSelect(i);
    }
    roadHit.addEventListener('click',choose);
    group.addEventListener('click',choose);
    group.addEventListener('keydown',event => {
      if (event.key !== 'Enter' && event.key !== ' ') return;
      event.preventDefault();
      choose();
    });
    return function draw(level,selected,scale) {
      const mode = modes[level];
      group.setAttribute('aria-label',code+' '+zone.name+'，'+mode.name);
      group.setAttribute('aria-pressed',String(selected));
      group.setAttribute('data-selected',String(selected));
      group.style.setProperty('--zone-color',mode.color);
      strip.setAttribute('stroke',mode.color);
      strip.setAttribute('stroke-dasharray',mode.dash);
      strip.setAttribute('data-level',level);
      strip.setAttribute('stroke-width',selected ? 4.4 : 3.8);
      band.setAttribute('stroke',mode.color);
      band.setAttribute('stroke-width',selected ? 18 : 7);
      band.setAttribute('opacity',selected ? 0.32 : 0.13);
      handle.setAttribute('r',selected ? Math.max(6.2,5*scale) : Math.max(4.8,2.75*scale));
      focus.setAttribute('r',Math.max(10.4,8.15*scale));
      dot.setAttribute('r',Math.max(2.4,2*scale));
      const halfTag = 18*scale;
      const tagX = Math.max(halfTag+5,Math.min(808-halfTag-5,tx));
      tag.setAttribute('transform','translate('+tagX+' '+ty+') scale('+scale+')');
      const dx = position.x-tagX, dy = position.y-ty;
      const side = Math.abs(dx) > 2*Math.abs(dy);
      const edge = {
        x:tagX+(side ? Math.sign(dx)*halfTag : Math.max(-10*scale,Math.min(10*scale,dx))),
        y:ty+(side ? 0 : Math.sign(dy)*halfTag/2)
      };
      const bend = {x:edge.x+(side ? Math.sign(dx)*5 : 0),y:edge.y+(side ? 0 : Math.sign(dy)*5)};
      leader.setAttribute('d',pointList([position,bend,edge]));
    };
  }

  function car(layer, isGhost) {
    const group = element(layer,'g',{'data-car':isGhost ? 'baseline' : 'draft',display:'none','pointer-events':'none'});
    if (isGhost) {
      element(group,'rect',{x:-10,y:-5.2,width:20,height:10.4,rx:3.8,fill:'#232925','fill-opacity':0.66,stroke:'#f0eee2','stroke-width':1.75,'stroke-dasharray':'4 2'});
    } else {
      path(group, 'M-7.8-4.5h9.7l5.5 1.9v5.2L2 4.5h-9.8l-1-1.8v-5.4z', {fill:orange,stroke:'#202522','stroke-width':1.4});
      path(group,'M1-3.3l2.3.7v5.2l-2.3.7zM-5.6-3h1.1v6h-1.1z',{fill:'#373c34'});
    }
    return group;
  }

  function create(svg, callbacks = {}) {
    const model = root.ApexModel;
    const id = 'apex-circuit-'+(++serial)+'-';
    svg.replaceChildren();
    svg.setAttribute('viewBox','0 0 808 400');
    svg.setAttribute('role','group');
    svg.setAttribute('aria-label','能量部署赛道图，点击路段或编号选择赛段，键盘可用回车或空格选择');
    svg.style.display = 'block';
    svg.style.width = '100%';
    svg.style.background = ink;
    const defs = element(svg,'defs');
    patterns(defs,id);
    element(defs,'style',{},`
      .apex-gate {color:#a8b0a0;cursor:pointer;outline:none;user-select:none}
      .apex-gate .apex-plate {fill:#252c26;stroke:#7a8574}
      .apex-gate text {fill:#e3e7db}
      .apex-gate .apex-core,.apex-gate .apex-focus {opacity:0}
      .apex-gate[aria-pressed="true"] {color:var(--zone-color)}
      .apex-gate[aria-pressed="true"] .apex-core {opacity:1}
      .apex-gate[aria-pressed="true"] .apex-focus {opacity:.8;stroke-dasharray:2 2}
      .apex-gate[aria-pressed="true"] .apex-plate {fill:currentColor;stroke:currentColor}
      .apex-gate[aria-pressed="true"] text {fill:#191d19}
      .apex-gate:hover .apex-plate,.apex-gate:focus-visible .apex-plate {stroke:#ffffeb;stroke-width:1.8}
      .apex-gate:focus-visible .apex-focus {opacity:1;stroke:#ffffeb;stroke-dasharray:none}
      .apex-handle,.apex-focus {vector-effect:non-scaling-stroke}
      .apex-handle {stroke-width:1.6px}
      .apex-gate[aria-pressed="true"] .apex-handle {stroke-width:2px}
    `);
    const site = element(svg,'g',{'aria-hidden':'true'});
    sitePlan(site,id);
    surface(site,model,id);
    const roads = element(svg,'g',{'aria-hidden':'true'});
    const labels = element(svg,'g');
    const carLayer = element(svg,'g',{'aria-hidden':'true','pointer-events':'none'});
    const ghost = car(carLayer,true), current = car(carLayer,false);
    const controls = model.zones.map((_,i) => zoneControl(roads,labels,model,i,selected => callbacks.onSelect?.(selected)));
    // The map uses metres while a sector code needs a readable screen size.
    const tagScale = () => Math.max(1,10.8/(11.8*(svg.getScreenCTM()?.a || 1)));
    let labelScale = tagScale(), levels = null, selectedZone = -1;
    function drawControls() {
      if (levels) controls.forEach((draw,i) => draw(levels[i],selectedZone===i,labelScale));
    }
    new ResizeObserver(() => {
      labelScale = tagScale();
      drawControls();
    }).observe(svg);

    function update(run,nextLevels,selected) {
      levels = nextLevels;
      selectedZone = selected;
      drawControls();
    }

    function place(node,position) {
      if (!position) { node.setAttribute('display','none'); return; }
      const points = model.center;
      const p = points[position.index], q = points[(position.index+1)%points.length];
      const angle = Math.atan2(q.y-p.y,q.x-p.x)*180/Math.PI;
      node.removeAttribute('display');
      node.setAttribute('transform','translate('+position.x+' '+position.y+') rotate('+angle+')');
    }
    function cars(currentPosition,refPosition) {
      place(ghost,refPosition);
      place(current,currentPosition);
    }
    return {update,cars};
  }

  root.ApexTrack = {create};
})(globalThis);

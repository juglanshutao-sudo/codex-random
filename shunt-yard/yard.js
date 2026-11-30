(() => {
  'use strict';

  const NS = 'http://www.w3.org/2000/svg';
  const capacities = [5, 3, 3];
  const letters = ['A', 'B', 'C'];
  const cars = Object.freeze({
    1: { name: '棚车', color: '#AA6651', ink: '#FFF1D5' },
    2: { name: '罐车', color: '#88A49B', ink: '#192D29' },
    3: { name: '料斗车', color: '#BF9A61', ink: '#30271C' },
    4: { name: '集装箱车', color: '#687E91', ink: '#FCF0D8' },
    5: { name: '木材车', color: '#B58E63', ink: '#30271E' },
    6: { name: '冷藏车', color: '#C7BFA4', ink: '#29342D' },
    7: { name: '敞车', color: '#899773', ink: '#233023' },
    8: { name: '卷钢车', color: '#927779', ink: '#FFF1D7' }
  });
  const drawings = new WeakMap();
  let drawingId = 0;
  const round = n => Math.round(n * 100) / 100;
  const arrayOf = (n, fn) => Array.from({ length: n }, (_, i) => fn(i)).join('');
  const path = (d, fill, extra = '') => '<path d="' + d + '" fill="' + fill + '" ' + extra + '/>';
  const lines = (d, color, width = 1, extra = '') => path(d, 'none', 'stroke="' + color + '" stroke-width="' + width + '" ' + extra);
  const rect = (x, y, w, h, fill, extra = '') => '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" fill="' + fill + '" ' + extra + '/>';
  const circle = (x, y, r, fill, extra = '') => '<circle cx="' + x + '" cy="' + y + '" r="' + r + '" fill="' + fill + '" ' + extra + '/>';
  const label = (x, y, value, color, size, extra = '') => '<text x="' + x + '" y="' + y + '" fill="' + color + '" font-size="' + size + '" ' + extra + '>' + value + '</text>';
  const outline = 'stroke="#29312D" stroke-width="1.15" stroke-linejoin="round"';

  function wheels(x) {
    return '<g>' + path('M' + (x-8) + ' -2h25l-3 5h-18z', '#252C28', outline) +
      [x, x+11].map(cx => circle(cx, 3, 4.6, '#171E1B', 'stroke="#737668" stroke-width="1"') +
        circle(cx, 3, 2.2, '#545A4E') + circle(cx, 3, .8, '#9C9B86')).join('') +
      lines('M' + x + ' 2h11', '#666A5B', 1.2) + '</g>';
  }

  function chassis() {
    return lines('M0 -3h9m76 0h8', '#A49777', 2) +
      path('M1 -4v3m91-3v3', 'none', 'stroke="#A49777" stroke-width="2"') +
      wheels(18) + wheels(63) +
      path('M5 -7h82v6H7L4 -3z', '#3E4338', outline) +
      lines('M8 -6h76', '#A8A18A', 1.15) +
      arrayOf(5, i => circle(12+i*16, -3, .65, '#A7A18A'));
  }

  function boxCar(c) {
    return path('M6 -32l5 -5h70l5 6v24H6z', c, outline) +
      path('M6 -31l5 -6h70l5 6z', '#A58C76', outline) +
      arrayOf(11, i => lines('M' + (12+i*6.3) + ' -35l-2 3', '#786F5E', .85)) +
      rect(8, -29, 75, 2, '#C18569') +
      [11,18,25,65,72,79].map(x => lines('M'+x+' -27v18', '#794B3C', 2) + lines('M'+(x+1.5)+' -27v18', '#C07C60', .8)).join('') +
      rect(31,-28,28,20,'#965A46',outline) +
      lines('M30 -29h31m-31 22h31m-26-3v-15m20 0v15', '#CF8D6F', .9) +
      rect(58,-20,2,5,'#C1AD8D') + lines('M8 -9h75', '#D28A6C', .9);
  }

  function tankCar(c) {
    return path('M14 -9l4 -7h8l2 7m37 0l3 -7h9l2 7', '#4B5F54', outline) +
      path('M17 -32h57q10 0 10 10t-10 11H17q-10 0-10-11t10-10z', c, outline) +
      path('M8 -19q7 5 16 5h46q8 0 13-6-1 9-10 9H17q-7 0-9-8z', '#637F74') +
      lines('M15 -28q2-2 5-2h52', '#C3CABA', 1.8) +
      lines('M22 -32q-4 10 0 21m47-21q4 10 0 21', '#536F66', 2) +
      lines('M23 -31q-3 9 0 19m45-19q3 9 0 19', '#C0C8B5', .8) +
      rect(39,-36,12,4,'#50655B',outline) + rect(38,-37,14,2,'#A6AF98',outline) +
      lines('M33 -33v-5h24v5m-14-5v5m9-5v5', '#859689', 1) +
      lines('M74 -28v17m5-15v14m-5-12h5m-5 4h5m-5 4h5', '#D0C9AB', .9);
  }

  function hopperCar(c) {
    return path('M5 -28l6 -5h69l6 4-5 11-8 9H18l-9-10z', c, outline) +
      path('M5 -28l6 -6h68l7 5-7 2H8z', '#8D7856', outline) +
      path('M12 -31l7-3 10 1 7-3 10 1 8-3 7 3 10-1 9 4z', '#52554A') +
      lines('M16 -32l6-1 8 1m11-2 5 1m8-3 5 2m8 0h6', '#747260', .9) +
      path('M15 -12l7 7h8l5-7m20 0 6 7h8l6-8', '#867450', outline) +
      lines('M8 -27h76m-67 2 8 14m5-14 3 14m28-14-3 14m19-14-9 14', '#856B47', 2.2) +
      lines('M10 -26h72m-64 1 8 14m47-14-7 13', '#D9B97E', 1);
  }

  function containerCar(c) {
    return path('M6 -31l5-5h70l5 4v24H6z', c, outline) +
      path('M6 -31l5-5h70l5 4H6z', '#93A0A0', outline) +
      arrayOf(14, i => lines('M'+(11+i*5.15)+' -29v18', '#435A66', 1.45) +
        lines('M'+(12.5+i*5.15)+' -29v18', '#8899A3', .65)) +
      rect(30,-29,29,19,c) +
      lines('M8 -30h75m-75 20h75', '#A7AFA9', 1.3) +
      [8,80].map(x => rect(x,-30,4,3,'#AFADA0') + rect(x,-12,4,3,'#AFADA0')).join('') +
      rect(13,-15,5,2,'#E0D5AE') + rect(20,-15,3,2,'#E0D5AE');
  }

  function timberCar(c) {
    const log = (x, y, length, wood) =>
      path('M'+x+' '+(y-3.5)+'l'+length+' -2q5 1 3 5l-'+length+' 2z', wood, 'stroke="#534A38" stroke-width=".9"') +
      '<ellipse cx="'+x+'" cy="'+y+'" rx="4" ry="3.6" fill="#C8A275" stroke="#675741" stroke-width=".8"/>' +
      circle(x,y,1.6,'none','stroke="#92734F" stroke-width=".7"') +
      lines('M'+(x+10)+' '+(y-1)+'l'+Math.max(4,length-19)+' -1.2','#D0AA79',.75);
    return log(14,-17,64,'#806348') + log(18,-24,61,'#97754F') + log(24,-30,48,'#B08B5D') +
      log(14,-24,52,'#A07A52') + log(10,-17,63,'#94714D') +
      path('M7 -14h78v7H7z', '#79795C', outline) +
      [8,25,65,80].map(x => rect(x,-31,2.9,22,'#535C49',outline) + lines('M'+(x+.4)+' -30v20','#A1A485',.7)).join('') +
      path('M31 -27h27v19H31z', c, 'stroke="#665A43" stroke-width="1"') +
      lines('M32 -26h25', '#D9B185', .85);
  }

  function reeferCar(c) {
    return path('M7 -30l6-7h64l8 6v24H7z', c, outline) +
      path('M7 -30q1-4 7-7h63q5 2 8 6z','#A39E88',outline) +
      arrayOf(9,i => lines('M'+(17+i*7)+' -35l-3 3','#C6BF9F',.85)) +
      rect(10,-28,13,18,'#8F9887',outline) +
      arrayOf(5, i => lines('M12 '+(-25+i*2.7)+'h9','#526250',1)) +
      lines('M29 -29v20m32-20v20m3-20v20m16-20v20', '#928F75', 1.3) +
      rect(30,-13,4,2,'#B0915F') + rect(75,-13,4,2,'#B0915F') +
      lines('M10 -8h72', '#A39E84', 1) + lines('M71 -23h7m-7 2h5','#8F927A',.8);
  }

  function gondolaCar(c) {
    return path('M6 -26l6-7h68l6 6-3 19H8z', c, outline) +
      path('M6 -26l6-7h68l6 6-5 2H9z', '#6C775E', outline) +
      path('M13 -29l6-3 6 1 7-4 7 1 8-2 5 3 9-2 7 1 9 4z', '#454D40') +
      lines('M21 -31l5 1m8-3 4 1m10-2 4 2m12 0 5 1', '#707662', 1) +
      [12,27,62,77].map(x => lines('M'+x+' -24v14', '#59664E', 2) + lines('M'+(x+1)+' -24v14', '#B1B99B', .7)).join('') +
      lines('M14 -23l10 12m-10 0 10-12m40 0 10 12m-10 0 10-12', '#69765B', 1.3) +
      lines('M8 -25h75m-74 16h73', '#BAC0A0', 1.4);
  }

  function coilCar(c) {
    const coil = (x, y, r) =>
      path('M'+(x-3)+' '+(y-r)+'l6 -3q9-1 '+(r+6)+' 7v7l-9 5z', '#777B70', outline) +
      circle(x,y,r,'#9D9E90',outline) + circle(x,y,r-2.3,'none','stroke="#676E64" stroke-width="1"') +
      circle(x,y,r-4.3,'none','stroke="#7B8073" stroke-width=".8"') + circle(x,y,2.4,'#3C453D') +
      lines('M'+(x-1)+' '+(y-r)+'l1 4','#D1C9AF',.8);
    return coil(22,-21,9.7) + coil(44,-23,11) + coil(67,-20,9.4) +
      path('M6 -18h11l6 5h37l7-4h18v10H6z', c, outline) +
      rect(31,-25,27,17,c,'stroke="#655459" stroke-width="1"') +
      lines('M8 -9h74m-49-15h23','#B29B93',1) +
      [11,74].map(x=>lines('M'+x+' -15v5','#6A5D5B',2)).join('');
  }

  const bodyArt = [null, boxCar, tankCar, hopperCar, containerCar, timberCar, reeferCar, gondolaCar, coilCar];
  const numberBaselines = [0,-10,-13,-10,-10,-10,-10,-10,-10];

  function carArt(id, scale, scaleY) {
    const car = cars[id];
    const type = 'text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-weight="900"';
    let stencil = label(45, numberBaselines[id], id, car.ink, 21, type);
    if(scale < .69) {
      // Keep the painted ID at a readable physical size on the compressed mobile stock.
      const plateY = id===2 ? -21.7 : -19;
      stencil = '<g transform="translate(45 '+plateY+') scale('+round(scaleY/scale)+' 1)">'+
        rect(-11.7,-13,23.4,25,car.color,'rx="1" stroke="#4C4E40" stroke-width=".7"')+
        label(0,9.2,id,car.ink,27,type)+'</g>';
    }
    return chassis() + bodyArt[id](car.color) + stencil;
  }

  function locomotive() {
    return wheels(17) + wheels(35) + wheels(75) +
      path('M2 -6l8-5h83l8 5-3 5H5z', '#454B3E', outline) +
      path('M6 -5h90v5H6z', '#9A794B', outline) +
      lines('M9 -4l3 3m3-3 3 3m3-3 3 3m54-3 3 3m3-3 3 3m3-3 3 3', '#D5B273',1.8) +
      path('M9 -17l3-4h13v15H9z', '#879481', outline) +
      path('M16 -13h77v5H16z', '#C59656', outline) +
      path('M22 -35l5-5h21l6 6v23H22z', '#9EA995', outline) +
      path('M19 -36l7-6h23l7 6z', '#B7B39A', outline) +
      path('M26 -33h9v11h-9zm12 0h9v11h-9z', '#354D49', outline) +
      lines('M27 -32h6m6 0h6', '#B5C1AD',1.3) + lines('M27 -24l5-6m7 6 5-6','#627B70',.8) +
      rect(27,-18,18,5,'#5F7562') + lines('M31 -18v5m12-3h4', '#BBC1A7', .8) +
      path('M51 -24l4-5h33l6 5v16H51z', '#788D77', outline) +
      path('M51 -24l4-5h33l6 5z', '#9EAB91', outline) +
      path('M61 -29v-6h6v6z', '#585F50', outline) + rect(60,-36,8,2,'#888B75') +
      lines('M52 -12h40', '#C09961', 2) +
      arrayOf(8,i=>lines('M'+(57+i*3)+' -21v6','#4F6657',1.4)) +
      rect(85,-21,5,6,'#B1B097') + rect(91,-21,3,4,'#D9BC7D') +
      lines('M4 -7v-13h6m83 12v-13h5v15m-42-2h39', '#C0BDA1', 1.1) +
      circle(10,-17,1.5,'#E1C48B') + lines('M0 -1h4m96 0h4', '#ABA184',1.5);
  }

  function defs(id) {
    const scratch = arrayOf(48, i => {
      const x = (i * 47 + i * i * 13) % 109;
      const y = (i * 37 + i * i * 7) % 101;
      return lines('M' + x + ' ' + y + 'l' + (i%4+0.5) + ' '+ ((i%3)-1),
        i % 3 ? '#B3A88B' : '#070E0B', i%3===0 ? 1 : .65);
    });
    return '<defs><pattern id="'+id+'-grid" width="29" height="29" patternUnits="userSpaceOnUse">'+
      lines('M29 0H0v29', '#A0AB94', .6, 'opacity=".13"') +
      '</pattern><pattern id="'+id+'-grain" width="109" height="101" patternUnits="userSpaceOnUse">'+scratch+
      '</pattern></defs>';
  }

  function geometry(w) {
    const h = Math.round(Math.max(276, Math.min(316, 250 + w*.086)));
    const top = Math.round(h * .237);
    const delta = Math.round(h * .292);
    const ys = [top, top+delta, top+2*delta];
    const compact = w < 520;
    const end = w - (compact ? 13 : 25);
    const left = Math.min(w * .33, Math.max(60, (w-300) *.40 + 63));
    const pitch = Math.min(104, (end-left-10)/5);
    const stop = end-7;
    const slotStart = stop-pitch*5;
    const exit = slotStart - (compact ? 3 : 10);
    const branch = Math.max(13, exit * (compact ? .43 : .47));
    const scale = (pitch - (compact ? 1.2 : 3)) / 93;
    const scaleY = compact ? Math.max(.75, scale) : scale;
    const locoScale = Math.max(.47, Math.min(1.11, (branch - 7)/104));
    const locoScaleY = Math.max(.63, locoScale);
    return { w, h, top, ys, delta, end, pitch, compact, slotStart, stop, branch, exit, scale, scaleY, locoScale, locoScaleY };
  }

  // All three rail centerlines meet at the left-hand shunting lead.
  function centerAt(g, track, x) {
    const t = Math.max(0, Math.min(1, (x-g.branch)/(g.exit-g.branch)));
    return g.ys[1] + (g.ys[track]-g.ys[1]) * t*t*(3-2*t);
  }

  function railPath(g, track) {
    const mid = g.ys[1], y = g.ys[track];
    if (track === 1) return 'M-4 '+mid+'H'+g.end;
    const bend = (g.exit-g.branch)/3;
    return 'M'+round(g.branch)+' '+mid+'C'+round(g.branch+bend)+' '+mid+' '+
      round(g.exit-bend)+' '+y+' '+round(g.exit)+' '+y+'H'+g.end;
  }

  function railDetails(g) {
    let beds = '', sleepers = '', rails = '', buffers = '';
    const gap = g.compact ? 7.1 : 10;
    const half = g.compact ? 3 : 4;
    for (let t=0; t<3; t++) {
      const d = railPath(g,t);
      beds += lines(d,'#19211D',g.compact ? 15 : 19,'stroke-linecap="butt"');
      const start = t===1 ? 1 : g.branch+gap;
      const end = g.end-2;
      const points = [];
      // Space individual ties by distance along curves as well as horizontal track.
      let distance=gap, previous={x:start-1,y:centerAt(g,t,start-1)};
      for(let x=start; x<=end; x+=1) {
        const y=centerAt(g,t,x);
        distance+=Math.hypot(x-previous.x,y-previous.y);
        if(distance>=gap) {
          const slope=(centerAt(g,t,x+1)-centerAt(g,t,x-1))/2;
          const norm=Math.sqrt(1+slope*slope);
          const dx=-(half+3.2)*slope/norm, dy=(half+3.2)/norm;
          points.push('M'+round(x-dx)+' '+round(y-dy)+'l'+round(2*dx)+' '+round(2*dy));
          distance=0;
        }
        previous={x,y};
      }
      sleepers+=lines(points.join(' '),'#625F4F',g.compact?2.4:3.25);
      const strips = [-half,half].map(dy => {
        let points = '';
        const begin=t===1 ? -4 : g.branch;
        for(let x=begin; x<g.end; x+=2) {
          const slope=(centerAt(g,t,x+1)-centerAt(g,t,x-1))/2;
          const norm=Math.sqrt(1+slope*slope);
          points+=(points?'L':'M')+round(x-dy*slope/norm)+' '+round(centerAt(g,t,x)+dy/norm);
        }
        return points+'L'+g.end+' '+(g.ys[t]+dy);
      });
      rails+=strips.map(strip=>lines(strip,'#939587',g.compact?1.15:1.45)).join('');
      const y=g.ys[t], x=g.end;
      buffers += path('M'+(x-4)+' '+(y+5)+'l3-11h3l3 11z','#53594B',outline) +
        rect(x-2,y-10,4,14,'#A7A591', 'rx=".6"') + rect(x-2,y-10,4,3,'#C39464');
    }
    return beds+sleepers+rails+buffers;
  }

  function signal(g) {
    const x=round(Math.max(g.compact?55:0,g.branch-7)), y=round(g.ys[1]-12);
    const scale=g.compact?.72:1;
    return '<g transform="translate('+x+' '+y+') scale('+scale+')">' +
      lines('M0 -3V-20','#8A9280',1.8) + rect(-4,-3,8,2,'#818574') +
      rect(-4.5,-28,9,14,'#101B16','rx="3" stroke="#697A68" stroke-width="1"') +
      circle(0,-24,3.6,'#76C99E','opacity=".22"') + circle(0,-24,2,'#9CDBAE') +
      circle(0,-18,1.5,'#484D3B') + '</g>';
  }

  function turnoutMarks(g) {
    if(g.compact) return '';
    const x=Math.round(g.branch+(g.exit-g.branch)*.34), y=g.ys[1];
    return [0,2].map((t,i)=>{
      const cy=centerAt(g,t,x), side=i===0?-1:1;
      const ty=cy+side*13;
      return lines('M'+(x-1)+' '+(cy+side*5)+'l5 '+(side*7)+'h7','#92927B',.85) +
        circle(x+10,ty,2,'#BF9867','stroke="#5E6452" stroke-width="1"') +
        label(x+17,ty+3,'P'+(i+1),'#9A9D87',7.5,'letter-spacing=".7"');
    }).join('');
  }

  function labelY(g,t) {
    return g.ys[t] - (g.compact ? (t===1?44:32) : (t===1?58:44));
  }

  function trackLabel(g, t, length, eligible) {
    const x=g.compact?9:18;
    const y=labelY(g,t);
    const w=g.compact?18:21;
    const h=g.compact?16:18;
    return '<g transform="translate('+x+' '+y+')">'+
      rect(w+3,-h/2,26,h,'#202A26','opacity=".92" rx="2"')+
      rect(0,-h/2,w,h,eligible?'#43543E':'#303C34','rx="2" stroke="'+(eligible?'#A6BD92':'#788474')+'" stroke-width=".8"')+
      label(w/2,.7,letters[t],eligible?'#DCEACB':'#DEDCC6',g.compact?12:13,'text-anchor="middle" dominant-baseline="middle" font-weight="700"')+
      label(w+7,3.8,length+'/'+capacities[t],eligible?'#CADCB6':'#B5BDA9',g.compact?11.5:11,'letter-spacing=".6"')+
      '</g>';
  }

  function origin(g,track,index,length) {
    return {x:g.stop-(length-index)*g.pitch+g.pitch*.012, y:g.ys[track]-2};
  }
  function slot(g,t,i) {
    const x=g.stop-(capacities[t]-i)*g.pitch+g.pitch*.13, y=g.ys[t]-4;
    const sw=g.pitch*.74, sh=Math.min(27,g.pitch*.32), k=Math.min(5,sw*.13);
    const d='M'+round(x+k)+' '+round(y-sh)+'h-'+round(k)+'v'+round(k)+'m0 '+round(sh-2*k)+'v'+round(k)+'h'+round(k)+
      'M'+round(x+sw-k)+' '+round(y-sh)+'h'+round(k)+'v'+round(k)+'m0 '+round(sh-2*k)+'v'+round(k)+'h-'+round(k);
    return lines(d,'#67715F',.9,'opacity=".73"') +
      circle(round(x+sw/2),round(y-sh*.5),1.1,'#67715F','opacity=".65"');
  }

  function scene(record) {
    const {container,state,id}=record;
    const width=Math.max(285, Math.min(1000, Math.round(container.getBoundingClientRect().width || 780)));
    const g=geometry(width);
    const previous=record.geometry;
    const svg=document.createElementNS(NS,'svg');
    svg.setAttribute('viewBox','0 0 '+g.w+' '+g.h);
    svg.setAttribute('aria-label','调车场轨道图');
    svg.setAttribute('role','group');
    svg.setAttribute('class','yard-drawing');
    svg.setAttribute('style','display:block;width:100%;height:auto;overflow:hidden;background:#202a26;user-select:none;-webkit-user-select:none;touch-action:manipulation');
    const selected=state.selected, possible=state.possible || [];
    const styling='<style>.yard-drawing{font-family:ui-monospace,"SFMono-Regular",Consolas,"Liberation Mono",monospace}.yard-drawing .yard-control{outline:none;cursor:pointer;-webkit-tap-highlight-color:transparent}.yard-drawing .yard-focus{opacity:0;pointer-events:none}.yard-drawing .yard-control:focus-visible .yard-focus{opacity:1}.yard-drawing [aria-disabled="true"]{cursor:default}@media(hover:hover){.yard-drawing .yard-control:not([aria-disabled="true"]):hover .yard-hover{opacity:.52}}@media(prefers-reduced-motion:reduce){.yard-drawing *{animation:none!important;transition:none!important}}</style>';
    let base=defs(id)+styling+rect(0,0,g.w,g.h,'#202A26')+rect(0,0,g.w,g.h,'url(#'+id+'-grid)')+
      rect(0,0,g.w,g.h,'url(#'+id+'-grain)','opacity=".22"');
    base+=railDetails(g)+turnoutMarks(g)+signal(g);
    let trackUI='', stock='';
    const positions=new Map();
    state.tracks.forEach((track,t)=>{
      const available=possible.includes(t), from=selected && selected.from===t;
      const y=g.ys[t], x=g.stop-capacities[t]*g.pitch;
      const routeDescription='轨道 '+letters[t]+'，已停 '+track.length+' 辆，容量 '+capacities[t]+(available?'，可移入':'');
      const routeKey='track-'+t;
      trackUI+='<g class="yard-control" data-key="'+routeKey+'" data-track="'+t+'" role="button" tabindex="'+(state.locked?-1:0)+'" aria-label="'+routeDescription+'" aria-disabled="'+!!state.locked+'">'+
        path(railPath(g,t),'none','stroke="transparent" stroke-width="44"')+
        rect(g.compact?4:11,labelY(g,t)-22,g.compact?56:65,44,'transparent')+
        trackLabel(g,t,track.length,available)+
        arrayOf(capacities[t]-track.length,i=>slot(g,t,i));
      if(available){
        const yy=y+13;
        trackUI+=lines('M'+round(x+3)+' '+yy+'H'+(g.end-2),'#AAC294',1.25,'stroke-dasharray="3 4"')+
          path('M'+round(g.end-8)+' '+(yy+3)+'l4-3-4-3z','#A7BD91');
      }
      trackUI+=rect(g.compact?5:13,labelY(g,t)-13,g.compact?56:64,26,'none','class="yard-focus" rx="3" stroke="#F0B779" stroke-width="1.7"')+'</g>';
      track.forEach((id,index)=>{
        const p=origin(g,t,index,track.length), inGroup=from && index<selected.count;
        positions.set(id,{...p,track:t,index});
        const wagonLabel=id+' 号'+cars[id].name;
        let arialabel;
        if (selected && !from) {
          arialabel = available ? '将车组移至 '+letters[t]+' 道' : letters[t]+' 道余位不足，无法调入所选车组';
        } else if (from && selected.count === index+1) {
          arialabel = '取消选中 '+letters[t]+' 道前 '+selected.count+' 辆';
        } else {
          arialabel = index<3 ? '选择 '+letters[t]+' 道前 '+(index+1)+' 辆，至 '+wagonLabel :
            letters[t]+' 道 '+wagonLabel+'，已超出三辆连挂范围';
        }
        const art='<g transform="translate('+round(p.x)+' '+round(p.y)+')" data-wagon-id="'+id+'">'+
          '<g class="yard-car-motion"><g transform="scale('+round(g.scale)+' '+round(g.scaleY)+')">'+carArt(id,g.scale,g.scaleY)+'</g></g></g>';
        const hw=g.pitch-2, hh=Math.max(43,49*g.scale);
        stock+=art+'<g class="yard-control" data-key="car-'+id+'" data-track="'+t+'" data-index="'+index+'" role="button" tabindex="'+(state.locked?-1:0)+'" aria-label="'+arialabel+'" aria-disabled="'+!!state.locked+'" aria-pressed="'+!!inGroup+'">'+
          rect(round(p.x),round(p.y-hh+8),round(hw),round(hh+5),'transparent')+
          rect(round(p.x+1),round(p.y-hh+8),round(hw-2),round(hh+3),'none','class="yard-focus" rx="3" stroke="#F5BB7A" stroke-width="1.8"');
        const yMark=round(p.y+12);
        if(inGroup) stock+=lines('M'+round(p.x+3)+' '+(yMark-3)+'v3h'+round(hw-6)+'v-3','#E5A769',2.1);
        else stock+=lines('M'+round(p.x+4)+' '+yMark+'h'+round(hw-8),available?'#B7CAA2':'#CBAC80',1.6,'class="yard-hover" opacity="0"');
        stock+='</g>';
      });
    });
    const cx=g.compact?2:8, cy=g.ys[1]-2;
    const engine='<g transform="translate('+cx+' '+cy+')"><g class="yard-loco-motion" pointer-events="none"><g transform="scale('+round(g.locoScale)+' '+round(g.locoScaleY)+')">'+locomotive()+'</g></g></g>';
    svg.innerHTML=base+trackUI+stock+engine;
    const before=document.activeElement;
    const focusKey=before && container.contains(before) ? before.getAttribute('data-key') : '';
    container.replaceChildren(svg);
    if(focusKey) {
      const focus=svg.querySelector('[data-key="'+focusKey+'"]');
      if(focus) focus.focus({preventScroll:true});
    }
    const act=control=>{
      if(state.locked || !control) return;
      const t=Number(control.dataset.track);
      if(control.hasAttribute('data-index')) state.onCar?.(t,Number(control.dataset.index));
      else state.onTrack?.(t);
    };
    svg.addEventListener('click',event=>act(event.target.closest('.yard-control')));
    svg.addEventListener('keydown',event=>{
      if(event.key==='Enter' || event.key===' '){
        const control=event.target.closest('.yard-control');
        if(!control) return;
        event.preventDefault();
        act(control);
      }
    });
    record.width=width;
    record.geometry=g;
    const move=state.lastMove;
    if(previous && move && Array.isArray(move.ids) && record.positions &&
      svg.animate && !window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) {
      const ids=move.ids.filter(id=>record.positions.get(id)?.track===move.from && positions.get(id)?.track===move.to);
      if(ids.length) animateMove(svg,g,ids,record.positions,positions,cx);
    }
    record.positions=positions;
  }

  function animateMove(svg,g,ids,oldSpots,newSpots,locoX) {
    const ordered=[...ids].sort((a,b)=>oldSpots.get(a).x-oldSpots.get(b).x);
    const last=ordered.length-1;
    const duration=1000;
    const timing={duration,easing:'linear',fill:'none'};
    // Pull the entire cut clear of the points, then reverse into the receiving siding.
    ordered.forEach((id,i)=>{
      const old=oldSpots.get(id), dest=newSpots.get(id);
      const holdX=g.branch-g.pitch*(last-i+1);
      const frames=[];
      for(let j=0;j<=40;j++){
        const time=j/40, returning=time>.5, q=returning?(time-.5)*2:time*2;
        const smooth=q*q*(3-2*q);
        const x=returning?holdX+(dest.x-holdX)*smooth:old.x+(holdX-old.x)*smooth;
        const track=returning?dest.track:old.track;
        const y=centerAt(g,track,x+g.pitch*.4)-2;
        frames.push({offset:time,transform:'translate('+round(x-dest.x)+'px,'+round(y-dest.y)+'px)'});
      }
      svg.querySelector('[data-wagon-id="'+id+'"] .yard-car-motion')?.animate(frames,timing);
    });
    const shove=Math.max(24, g.locoScale*104+g.pitch*last+locoX);
    svg.querySelector('.yard-loco-motion')?.animate([
      {transform:'translateX(0)',offset:0},
      {transform:'translateX(0)',offset:.1},
      {transform:'translateX(-'+round(shove)+'px)',offset:.48},
      {transform:'translateX(-'+round(shove)+'px)',offset:.52},
      {transform:'translateX(0)',offset:.9},
      {transform:'translateX(0)',offset:1}
    ],{duration,easing:'ease-in-out'});
  }

  function render(container,state) {
    if(!container) return;
    let record=drawings.get(container);
    if(!record){
      record={container,state,id:'yard-'+(++drawingId),width:0};
      drawings.set(container,record);
      if(window.ResizeObserver){
        record.observer=new ResizeObserver(()=>{
          const width=Math.max(285,Math.min(1000,Math.round(container.getBoundingClientRect().width || 780)));
          if(record.width!==width) scene(record);
        });
        record.observer.observe(container);
      }
    }
    record.state=state;
    scene(record);
  }

  window.YardDrawing=Object.freeze({render,cars});
})();

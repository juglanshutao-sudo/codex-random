const OddArt = (() => {
  let instance = 0;
  const names = ['松枝', '新月', '双峰', '银杏', '北斗', '水纹', '麦穗', '日轮', '云卷', '梅花', '飞燕', '方胜'];
  const round = n => Math.round(n * 100) / 100;
  const url = (prefix, key) => 'url(#' + prefix + '-' + key + ')';
  const path = (d, fill, extra = '') => '<path d="' + d + '" fill="' + fill + '" ' + extra + '/>';
  const circle = (x, y, r, fill, extra = '') => '<circle cx="' + x + '" cy="' + y + '" r="' + r + '" fill="' + fill + '" ' + extra + '/>';
  const ellipse = (x, y, rx, ry, fill, extra = '') => '<ellipse cx="' + x + '" cy="' + y + '" rx="' + rx + '" ry="' + ry + '" fill="' + fill + '" ' + extra + '/>';
  const stroke = (d, ink, width, extra = '') => path(d, 'none', 'stroke="' + ink + '" stroke-width="' + width + '" stroke-linecap="round" stroke-linejoin="round" ' + extra);
  const group = (transform, content) => '<g transform="' + transform + '">' + content + '</g>';
  const translate = (x, y) => 'translate(' + round(x) + ' ' + round(y) + ')';
  const pad = value => String(value).padStart(2, '0');

  function polar(radius, degrees) {
    const a = degrees * Math.PI / 180;
    return [round(radius * Math.sin(a)), round(-radius * Math.cos(a))];
  }

  function gradient(tag, id, attrs, colors) {
    return '<' + tag + ' id="' + id + '" ' + attrs + '>' + colors.map(([offset, color]) => '<stop offset="' + offset + '" stop-color="' + color + '"/>').join('') + '</' + tag + '>';
  }

  function surface(seed, count) {
    const paths = [[], []];
    const random = () => {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      return seed / 4294967296;
    };
    for (let i = 0; i < count; i++) {
      paths[i % 2].push('M' + round(random() * 40) + ' ' + round(random() * 40) + 'l' + round(.15 + random() * 1.15) + ' ' + round((random() - .5) * .55));
    }
    return stroke(paths[0].join(''), '#4a381e', .43, 'opacity=".5"') + stroke(paths[1].join(''), '#fff2c7', .44, 'opacity=".7"');
  }
  const specks = surface(40237, 175);
  function material(prefix) {
    const linear = (key, coords, stops) => gradient('linearGradient', prefix + '-' + key, coords, stops);
    const horizontal = 'x1="0" y1="0" x2="1" y2="0"';
    const vertical = 'x1="0" y1="0" x2="0" y2="1"';
    return linear('turned', horizontal, [[0,'#594931'],[.1,'#9f8050'],[.25,'#e5cea0'],[.4,'#c8a56b'],[.64,'#aa8750'],[.83,'#846538'],[1,'#524732']]) +
      linear('satin', 'x1=".12" y1="0" x2=".79" y2="1"', [[0,'#e6d0a0'],[.29,'#c6a26a'],[.66,'#a6834f'],[1,'#776240']]) +
      linear('edge', vertical, [[0,'#f2dfad'],[.16,'#dec28c'],[.39,'#a38652'],[.72,'#866d42'],[1,'#554a34']]) +
      linear('iron', vertical, [[0,'#6b6b5e'],[.26,'#494b41'],[.61,'#363a33'],[1,'#242922']]) +
      linear('black', horizontal, [[0,'#292d28'],[.23,'#67685c'],[.42,'#44483e'],[.8,'#30342c'],[1,'#262a24']]) +
      gradient('radialGradient', prefix + '-face', 'cx=".3" cy=".2" r=".9"', [[0,'#efdcaa'],[.37,'#dfc48d'],[.73,'#c3a06a'],[1,'#a78754']]) +
      '<pattern id="' + prefix + '-grain" patternUnits="userSpaceOnUse" width="40" height="40">' + specks + '</pattern>';
  }

  const engrave = (d, width = 1.9) => stroke(d, 'currentColor', width);
  const solid = d => path(d, 'currentColor');
  const point = (x, y, r) => circle(x, y, r, 'currentColor');

  function motif(id) {
    switch (id) {
      case 1:
        return engrave('M-11 17Q-4 7 2 1t10-17M-4 6q-10 0-15-3M1 1q6 1 14-4M5-6q-7-3-12-11',2.5) +
          engrave('M-12 6l-6 6m5-6-8 2m11-3-8-4m8 4-4-9m8 9-3-10M5 0l12 2m-9-3 10-2m-10 1 7-8m-4 6 2-8M4-6l-10-3m8 1-10-8m9 6-3-10M8-10l-1-9m3 7 5-8m-6 9 9-4',1.35);
      case 2:
        return solid('M7-17C-2-15-9-7-8 2c1 10 9 16 19 15C5 22-6 19-12 13c-8-8-8-19 0-26 5-5 12-6 19-4Z') + solid('M10-12l1.8 5.3L17-5l-5.2 1.6L10 2 8.3-3.4 3-5l5.3-1.7Z') + point(16,6,1.1);
      case 3:
        return engrave('M-20 12l12-23L2 5l6-18 13 25M-16 12l8-14 5 8M-10-7l2 4 2-2M4-1l4-6 4 7M-17 15q10-3 18-2t16 0',2.05) + point(-15,-12,2.45);
      case 4:
        return solid('M-1 9C-8 8-16 5-20-1q2-8 8-13 3-3 7-3l3 5 2-6c8-2 16 4 20 14-4 5-12 10-19 13 0 4 1 7 4 11l-2 1Q-1 16-1 9Z') +
          '<g fill="none" stroke="#d7b679" opacity=".91" stroke-width="1.05" stroke-linecap="round"><path d="M0 8Q-7 0-14-6M0 7Q-5-2-9-11M0 7q-2-11-3-18M0 7q4-11 8-17M0 7q7-7 13-11"/></g>';
      case 5: {
        const stars = [[-17,9],[-9,4],[-4,-5],[4,-4],[8,4],[17,1],[14,-8]];
        return engrave('M-17 9l8-5 5-9 8 1 4 8 9-3-3-9-10 4',1.3) + stars.map(([x,y],i) => i === 0 || i === 5 ? group(translate(x,y), solid('M0-3.9l1.2 2.6L4 0 1.2 1.1 0 4l-1.2-2.9L-4 0l2.8-1.3Z')) : point(x,y,2)).join('');
      }
      case 6:
        return engrave('M-19 0Q-12-1-7-9q4-6 10-5 2 1 2 3-6-2-8 4-1 4 3 6 5 3 9-2 3-4 7-4M-19 7q7 0 12-4 5-4 10 0t11 0l5-3M-17 13q5 1 10-2t10 0q5 3 12-1',2.15);
      case 7: {
        const grain = solid('M0 0Q-8 0-10-8q8-1 10 8Z');
        let ears = '';
        for (let i=0;i<4;i++) {
          ears += group(translate(-1+i,10-i*5), grain) + group(translate(-1+i,7-i*5)+' scale(-1 1)', grain);
        }
        return engrave('M-4 19Q0 5 4-12M4-12l3-7',1.7) + ears + solid('M3-9q-3-6 0-12 4 6 0 12Z');
      }
      case 8: {
        let rays = '';
        for (let i=0;i<12;i++) rays += group('rotate('+i*30+')', i%2 ? engrave('M0-12.5v-4',1.7) : solid('M-1.25-12.3 0-20l1.25 7.7Z'));
        return rays + circle(0,0,9,'none','stroke="currentColor" stroke-width="2.1"') + circle(0,0,5.8,'none','stroke="currentColor" stroke-width=".85"') + point(0,0,1.45);
      }
      case 9:
        return engrave('M-19 8q9 3 17 1l13-3q5-2 7-7 1-4-3-6-4-2-7 1Q8-16 0-16q-7 0-9 7-6-2-9 2t0 8q3 3 7 1 4-2 3-5-1-3-4-2M-2-9q0-3 3-3 4 0 4 4M-9 14q5 2 11 0t11-2',2.1);
      case 10: {
        const petal = solid('M0-2.1q-7-3.3-6.6-9.1.2-7.7 5.3-7.1l1.5 1.8 1.8-1.7q5.3-.5 4.9 6.9Q6.4-5.7 0-2.1Z');
        return [0,72,144,216,288].map(a=>group('rotate('+a+')',petal)).join('') + point(0,0,2.25);
      }
      case 11:
        return solid('M-20-11C-10-10-2-7 4-1q4-3 7-2l3-4 1 4 5 1-5 2q-4 7-11 8-2 5-2 12l-4-9-9 7 5-10C-11 2-16-3-20-11Z') +
          solid('M-2-1Q-6-10-3-20 3-13 7-5L4 1Z');
      default:
        return engrave('M-20 0l12-12L4 0-8 12Zm16 0L8-12 20 0 8 12Z',2.4) +
          engrave('M-14 0l6-6 6 6-6 6Zm16 0 6-6 6 6-6 6Z',.95) + point(0,16,1.4) + point(0,-16,1.4);
    }
  }

  function seal(id) {
    id = Math.trunc(Number(id));
    if (id < 1 || id > 12 || !Number.isFinite(id)) return '';
    const p = 'om-seal-' + ++instance;
    const face = url(p,'face');
    let knurl = '';
    for (let i=-85; i<=85; i+=5) {
      const x = round(40 + Math.sin(i*Math.PI/180)*31.6);
      const y = round(37 + Math.cos(i*Math.PI/180)*31.6);
      knurl += 'M'+x+' '+y+'l-.4 2.2';
    }
    const ring = (r,color,width,extra='') => circle(40,37,r,'none','stroke="'+color+'" stroke-width="'+width+'" '+extra);
    const drawing = ellipse(41,71,26,3.4,'#776648','opacity=".17"') +
      circle(40,39.7,32.3,url(p,'turned'),'stroke="#7d6848" stroke-width=".78"') +
      stroke(knurl,'#5b4a33',.65,'opacity=".78"') +
      circle(40,37,31.9,face,'stroke="#957a4b" stroke-width=".8"') +
      circle(40,37,31.4,url(p,'grain'),'opacity=".77"') +
      ring(30.4,'#f3dfad',.84) + ring(29.25,'#977c4f',.95) + ring(27.7,'#cfaf78',.75) +
      ring(26.8,'#786745',.9,'stroke-dasharray=".6 2.05" stroke-linecap="round"') +
      ring(25.25,'#edcd92',.66) + ring(24.6,'#aa8a58',.63) +
      '<use href="#'+p+'-emblem" transform="translate(40.1 37.9)" color="#f0d59c"/><use href="#'+p+'-emblem" transform="translate(40 37)" color="#3b3b31"/>';
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 80 80" role="img" aria-label="'+pad(id)+' '+names[id-1]+'印面"><defs>'+material(p)+'<g id="'+p+'-emblem">'+motif(id)+'</g></defs>'+drawing+'</svg>';
  }

  function dial(p) {
    const ivory = gradient('linearGradient',p+'-ivory','x2=".5" y2="1"',[[0,'#f2eadd'],[.55,'#ded8bd'],[1,'#baa881']]);
    const trim = url(p,'edge');
    let ticks = '';
    for (let a=-24;a<=24;a+=3) {
      const outer = polar(66,a);
      const inner = polar(a%12===0 ? 57 : 61.5,a);
      ticks += stroke('M'+outer+'L'+inner,a===0?'#964534':'#565449',a%12===0?1.25:.75);
    }
    return '<defs>'+ivory+'</defs>' +
      path('M-5 7L-10-43-3-50h6l7 7L5 7Z',url(p,'turned'),'stroke="#7b6847" stroke-width=".9"') +
      path('M-34-59Q0-78 34-59L27-45Q0-59-27-45Z',trim,'stroke="#816a48" stroke-width="1"') +
      path('M-31.4-58.9Q0-75.5 31.4-58.9l-5.5 11.2Q0-61-25.8-47.7Z',url(p,'ivory')) +
      stroke('M-29-58.6Q0-73.9 29-58.6','#79725d',.7) + ticks;
  }

  function stand(p) {
    const brass = url(p,'turned'), metal = url(p,'black');
    const rim = (d, fill) => path(d,fill,'stroke="#575241" stroke-width=".85" stroke-linejoin="round"');
    const foot = group('translate(0 0)',
      ellipse(0,274.1,15.4,3.4,'#373a32') +
      rim('M-10 256h20l1.8 13.5q-1 3.3-11.8 3.5t-11.8-3.5Z',brass) +
      path('M-10.8 267.4q11.1 2.9 21.7 0v2.2q-10.8 3.8-21.7 0Z','#796944') +
      stroke('M-10.6 265.6q10.6 2.7 21.2 0','#e3c58b',.9));
    let flutes='';
    for (const x of [-7.1,-3.2,.8,5.3,8]) flutes += stroke('M'+x+' 157l'+round(x*.21)+' 49','#6b624b',.72,'opacity=".62"')+stroke('M'+round(x+1)+' 157l'+round(x*.2)+' 48','#e6c98e',.55,'opacity=".68"');
    return group('translate(360 0)',
      group('translate(-111 0)',foot)+group('translate(111 0)',foot) +
      rim('M-132 244.5q5-8 15-9h234q10 1 15 9l-5 10q-129 6-254 0Z',url(p,'iron')) +
      rim('M-131 246.1q131 5.3 262 0l-1.6 9q-1 3.7-7.5 4.5-121 5.1-246 0-5.7-.5-6.1-4.4Z',url(p,'black')) +
      stroke('M-126 251q125 5 252 0','#8f8d77',.88) +
      stroke('M-123 259q126 4.3 246 0','#756848',1.36) +
      path('M-116 237q116 3 232 0l7 4q-120 5-247 0Z','#55594a') +
      ellipse(0,239.1,54.5,6.3,'#292d27','opacity=".76"') +
      rim('M-46 230q0-3 5-4h82q7 0 7 4v6q-1 5-48 5t-46-5Z',brass) +
      ellipse(1,229.2,45.6,5.4,'#cab383','stroke="#85734f" stroke-width=".8"') +
      rim('M-36 224q14-3 18-9l3-6h30l3 6q3 5 18 9l2.3 3.2q-37 8.3-76.5 0Z',brass) +
      rim('M-15 213.3l3.9-9.8L-8.7 148H8.7l2.9 55.5 4.1 9.8q-16.1 4.2-30.7 0Z',brass) + flutes +
      rim('M-15.5 146q.1-2 4-3.4c-1.5-7.7-13.7-10.1-13.7-18 0-6.8 10.1-11.5 11-18.6h28.4c.8 7.5 10.5 11.4 10.5 18.6 0 7.6-12.3 10.3-13.6 18.1q4.7 1 4 3.3v3q-16.2 4.6-30.6 0Z',brass) +
      rim('M-14 105.8l4.6-12V80l-6.2-13.2 5.3-2.8L0 80l10.2-15.8 5.4 3L9.4 80v13.7l4.7 12.1q-14.7 4-28.1 0Z',metal) +
      stroke('M-22 123q8.5 4.5 18.5 4.6','#efd79d',.9) +
      stroke('M-13 143.3q12.8 3.2 26.1-.1M-15 210q14.7 3.5 29.4 0M-35.8 225.2q26.5 5.5 62.7 1.2','#f2d497',.9) +
      path('M-20 248.4q20-1.7 40 0v7.1q-20 1.9-40 0Z','#a28c62','stroke="#292e27" stroke-width=".6"') +
      path('M-12.4 250.2q10.8-1 24.8 0v3.4q-11.7 1.1-24.8 0Z','#acb194','stroke="#716e56" stroke-width=".45"')+
      ellipse(0,251.9,2.9,1.45,'#e6dfb3','stroke="#7c8067" stroke-width=".5"') + stroke('M-4.9 250v3.6m9.8-3.6v3.6','#707660',.68) +
      circle(-16.4,252,1,'#575443')+circle(16.4,252,1,'#575443'));
  }

  function arm(p,angle) {
    const open = 'M-219-2q.3-3 6.7-4.3l46.7-.6C-116.3-7.4-67.1-18.5-22.8-21q4.4-5.3 12.7-5.8h20q8.2.5 13.3 5.8C72-18.4 117-7.1 166-6.9l46.7.6q6.1 1 6.6 4.3l-2.1 5.2-51.8 1.5C113 5 58 9.5 20 14q-7.8 4.8-20 4.8T-20 14C-57.6 9.5-113 5-165.4 4.7l-51.6-1.5Z' +
      'M-157-1.8Q-91-4.9-35.5-15q5.7-.7 4.6 3.5l-3.6 9.3q-1.2 3.1-5.4 3.4-53.4-3.1-117.1-3Z' +
      'M157-1.8Q91-4.9 35.5-15q-5.7-.7-4.6 3.5l3.6 9.3q1.2 3.1 5.4 3.4 53.4-3.1 117.1-3Z';
    const finial = group('translate(0 0)',path('M-6.5-4.1h13v8.2h-13Z',url(p,'edge')) + ellipse(-6.3,0,2.1,4.5,'#8f764e') + ellipse(6.3,0,1.8,4.3,'#b49a6a') + stroke('M-4-3v6m2-6v6m2-6v6m2-6v6m2-6v6','#675b41',.65));
    return group('translate(360 80) rotate('+angle+')',
      path('M-3.2 0Q-1.2-32-.8-63L0-68l1 5q-.1 31 2.3 63Z','#42463b','stroke="#5b5541" stroke-width=".65"') +
      path(open,url(p,'satin'),'fill-rule="evenodd" stroke="#736342" stroke-width="1.15" stroke-linejoin="round"') +
      path(open,url(p,'grain'),'fill-rule="evenodd" opacity=".48"') +
      stroke('M-201-4.5Q-99-4.7-24-19.4M24-19.4Q101-4.7 202-4.5','#ecdaac',1.08) +
      stroke('M-179 2q66-.8 132 4M179 2Q113 1.4 47 6','#8b7855',1) +
      group('translate(-219 0)',finial) + group('translate(219 0)',finial) +
      circle(-24,-4,2.1,'#705e40','stroke="#d6b882" stroke-width=".72"')+circle(24,-4,2.1,'#705e40','stroke="#d6b882" stroke-width=".72"') +
      path('M-18 2q18 12 36 0l-3 10q-15 8-30 0Z',url(p,'iron'),'stroke="#6e644b" stroke-width=".72"') +
      circle(0,0,12.3,url(p,'edge'),'stroke="#6e634a" stroke-width="1.2"')+
      circle(0,0,8.6,url(p,'iron'),'stroke="#dec494" stroke-width=".72"')+
      circle(0,0,4.8,url(p,'face'),'stroke="#786848" stroke-width=".72"')+
      stroke('M-2.1 1.1L2.1-1.1','#746344',.85));
  }

  function die(p,id,x,y) {
    return group(translate(x,y),
      path('M-11-12.8q.7-3 11-3.3t11 3.3v10.7Q10.5.7 0 1.1t-11-3.2Z',url(p,'turned'),'stroke="#65553c" stroke-width=".65"') +
      ellipse(0,-13.1,10.9,3.2,url(p,'face'),'stroke="#a1895e" stroke-width=".64"') +
      ellipse(0,-13.1,8.1,1.8,'none','stroke="#a58c60" stroke-width=".5"')+
      stroke('M-9.6-2.3q9.2 2.5 19.2 0','#e2c694',.6) +
      '<text x="0" y="-3.7" text-anchor="middle" font-family="Arial, sans-serif" font-size="8.2" font-weight="700" fill="#39392b">'+pad(id)+'</text>');
  }

  function tray(p,x,top,items) {
    const bottom = 120;
    const g = [];
    g.push(ellipse(0,7,3.7,7.4,'none','stroke="#665f4a" stroke-width="2.1"'),
      stroke('M-.7 1q-2.7 2.4-2.7 5.9','#e6c998',.74),
      stroke('M0 14l3 99','#888472',1.05),stroke('M.8 14l3.1 98','#d1c19b',.72),
      path('M-86 120c18.5 0 36.6-6.4 84.5-7 49-.5 70.8 5.3 87.5 7q-7.1 14.8-29.1 20.5-55.8 13.9-112.6.8-21.6-6.7-30.3-21.3Z',url(p,'edge'),'stroke="#776447" stroke-width=".9"'),
      ellipse(0,bottom,85.8,8.2,url(p,'satin'),'stroke="#8b7856" stroke-width=".85"'),
      ellipse(0,119.3,78,5.7,'none','stroke="#d9be85" stroke-width=".72"'),
      stroke('M-64.6 120.5q52.1-7 119.8-2.5','#ad9462',.55));
    const rows = Math.ceil(items.length/4);
    const columns = rows ? Math.ceil(items.length/rows) : 0;
    let placed = 0;
    for (let row=0;row<rows;row++) {
      const count = Math.min(columns,items.length-placed);
      for (let i=0;i<count;i++) {
        g.push(die(p,items[placed++],(i-(count-1)/2)*27 + ((rows>1 && row%2===0)?-3:0), 122 - (rows-1-row)*11.5));
      }
    }
    // The forward lip hides the bottom edge of the front row of metal dies.
    g.push(path('M-85 120.6q86 16.3 169.8-.2-9.8 12.7-28 17.5-56 14.5-113.3 1.5-20.5-5.9-28.5-18.8Z',url(p,'satin'),'stroke="#85704b" stroke-width=".68"'),
      stroke('M-83.1 121q83.2 15.1 166.1-.2','#e8d39e',1.12),
      stroke('M-62.3 137.2q54.4 14.3 112.5 3','#92794e',.75));
    for (const side of [-1,1]) {
      const ex = side*84;
      const wire = 'M'+side*1.4+' 13.7L'+ex+' 118.8';
      g.push(stroke(wire,'#514f41',1.85),stroke('M'+side*1.1+' 14.1L'+(ex+.46)+' 118.8','#c4b18a',.69),
        ellipse(ex,119.7,2.1,2.8,'none','stroke="#776648" stroke-width="1.05"'));
    }
    return group(translate(x,top),g.join(''));
  }

  function scale(layout,outcome) {
    const p = 'om-scale-' + ++instance;
    const left = [], right = [];
    for (let i=0;i<12;i++) {
      if (layout[i] === -1) left.push(i+1);
      if (layout[i] === 1) right.push(i+1);
    }
    const tilt = outcome === -1 ? -6.7 : outcome === 1 ? 6.7 : 0;
    const angle = tilt * Math.PI / 180;
    const reach = 213;
    const dx = Math.cos(angle)*reach, dy = Math.sin(angle)*reach;
    const ground = gradient('radialGradient',p+'-ground','cx=".36" cy=".13" r=".95"',[[0,'#f5f1e7'],[.57,'#ede8dc'],[1,'#e5dece']]);
    const shadow = '<filter id="'+p+'-soft" x="-.4" y="-1" width="1.8" height="3"><feGaussianBlur stdDeviation="3.4"/></filter>';
    const label = outcome === -1 ? '左盘较重' : outcome === 1 ? '右盘较重' : outcome === 0 ? '两盘相平' : '等待称量';
    // The workstation supplies a continuous paper wall across its heading,
    // artwork and pan counts. An independently embedded SVG carries its own.
    const paper = '<style>#scale-stage .oddmark-ground{display:none}</style><g class="oddmark-ground"><rect width="720" height="300" fill="'+url(p,'ground')+'"/><rect width="720" height="300" fill="'+url(p,'grain')+'" opacity=".15"/></g>';
    const body = paper +
      ellipse(366,278,151,5.2,'#625843','opacity=".19" filter="'+url(p,'soft')+'"') +
      ellipse(364,277,120,2.2,'#70644e','opacity=".19" filter="'+url(p,'soft')+'"') +
      stand(p) + group('translate(360 80)',dial(p)) +
      tray(p,360-dx,80-dy,left) + tray(p,360+dx,80+dy,right) + arm(p,tilt);
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 300" role="img" aria-label="等臂天平，'+label+'"><defs>'+material(p)+ground+shadow+'</defs>'+body+'</svg>';
  }

  return {seal, scale};
})();

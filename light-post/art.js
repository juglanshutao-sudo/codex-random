/* Two-ink illustrations for the destination stamps. */
(() => {
  'use strict';

  const issues = [
    ['Coastal lighthouse', '#eac16c', '#20313c', '08'],
    ['Station clock', '#d6a38c', '#483632', '12'],
    ['Glasshouse', '#b7c69f', '#29483b', '16'],
    ['River bridge', '#c0cbd1', '#324454', '20'],
    ['Twin chimneys', '#dea380', '#4b3736', '24'],
    ['Observatory', '#b4bad1', '#34394f', '32'],
    ['Offshore islands', '#abc8ba', '#284747', '40'],
    ['Central post office', '#d0b28f', '#493b39', '50']
  ];
  let serial = 0;
  const repeat = (n, make) => Array.from({ length: n }, (_, i) => make(i)).join('');
  const path = (d, fill = 'none', stroke = 'none', width = 1, more = '') =>
    '<path d="' + d + '" fill="' + fill + '" stroke="' + stroke + '" stroke-width="' + width + '" ' + more + '/>';
  const rect = (x, y, w, h, fill, more = '') =>
    '<rect x="' + x + '" y="' + y + '" width="' + w + '" height="' + h + '" fill="' + fill + '" ' + more + '/>';
  const circle = (x, y, r, fill) => '<circle cx="' + x + '" cy="' + y + '" r="' + r + '" fill="' + fill + '"/>';
  const stroke = (d, color, weight = 1) => path(d, 'none', color, weight, 'stroke-linecap="round" stroke-linejoin="round"');
  const rule = (x, y, x2, y2, color, weight) => stroke('M' + x + ' ' + y + 'L' + x2 + ' ' + y2, color, weight);
  function perforations() {
    let d = 'M5 3H9';
    for (let x = 9; x < 237; x += 12) d += 'h2a4 4 0 0 0 8 0h2';
    d += 'H247V7';
    for (let y = 7; y < 175; y += 12) d += 'v2a4 4 0 0 0 0 8v2';
    d += 'V187H243';
    for (let x = 243; x > 15; x -= 12) d += 'h-2a4 4 0 0 0-8 0h-2';
    d += 'H5V183';
    for (let y = 183; y > 15; y -= 12) d += 'v-2a4 4 0 0 0 0-8v-2';
    return d + 'Z';
  }
  function rng(seed) {
    return () => {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      return seed / 4294967296;
    };
  }
  function stars(p, seed) {
    const rand = rng(seed);
    return repeat(76, () => {
      const x = 15 + rand() * 222, y = 16 + rand() * 77;
      return circle(x.toFixed(1), y.toFixed(1), (0.3 + rand() * .55).toFixed(2), p);
    });
  }
  function clouds(p, i, x, y, scale = 1) {
    const curves = [
      'M0 13h12c1-3 6-5 12-4 4-5 12-7 18-4 4-7 15-8 23-1l10 2h8',
      'M3 16h22c5-4 13-5 20-2 6-5 14-5 22-2l15 1h11',
      'M15 20h23c6-3 13-3 21-1h29', 'M47 23h23m4 0h6'
    ];
    return '<g transform="translate(' + x + ' ' + y + ') scale(' + scale + ')">' +
      curves.map((d,k) => stroke(d, k === 3 ? i : p, .9)).join('') + '</g>';
  }
  function waves(p, i, start, seed) {
    const rand = rng(seed);
    return rect(12, start, 230, 153 - start, p) +
      repeat(Math.ceil((150 - start) / 3.2), row => {
        let x = 8 - rand() * 8;
        const y = (start + 1.1 + row * 3.2).toFixed(1);
        let lines = '';
        while (x < 240) {
          const len = 6 + rand() * (30 + row * .62);
          const bend = (rand() * 1.4 + .5).toFixed(1);
          lines += stroke('M' + x.toFixed(1) + ' ' + y + 'q' + (len * .29).toFixed(1) + ' -' + bend + ' ' +
            (len * .52).toFixed(1) + ' -.3t' + (len * .48).toFixed(1) + ' .2', i, row < 2 ? .62 : 1.03);
          x += len + 2 + rand() * 9;
        }
        return lines;
      });
  }
  function lighthouse(p, i) {
    return rect(12, 12, 229, 142, i) + stars(p, 82) +
      circle(112, 34, 10.4, p) + circle(116, 30, 9.4, i) +
      clouds(p, p, 63, 61, .72) + clouds(p, p, 175, 24, .74) +
      path('M168 52L12 72V103Z', p) +
      rule(13, 77, 164, 52, i, .65) + rule(13, 93, 161, 54, i, .7) +
      path('M169 52l73-15v11Z', p) + rule(177, 51.5, 240, 43, i, .6) +
      repeat(5, k => stroke('M14 ' + (96 + k * 2.8) + 'q26-2 52 0t44 0m3 0h18', p, .65)) +
      waves(p, i, 111, 606) +
      path('M10 149c12-1 22-3 31-7l16-1 17-7 15-2 10-8 11-1 10-11 11-5 10-10 13-3 8-5 14-1 17-6 17 1 13-3 22 1v77H10Z', i) +
      stroke('M60 141l15-3 14-4 13-8 12-2 15-13 14-8 11-7 17-2 13-4 12 1 14-5 24 2', p, 1.4) +
      stroke('M84 148l12-9 20-4 13-13 12-4 9-12 14-7 16 0m5-3 12-2 13 0 16-5', p, 1) +
      stroke('M111 151l13-6 8-9 12-2 12-12 14-8 6-6 16-6 15-2 8-5', p, .8) +
      stroke('M142 149l9-11 14-5 10-10 11-4 13-11 16-4m-37 42 10-8 16-3 12-10 12-6', p, .9) +
      repeat(24, k => {
        const x = 91 + k * 6.4, y = Math.max(99, 148 - k * 3);
        return rule(x, y + (k % 4) * 1.7, x + 4, y - 3 + (k % 4) * 1.7, p, .62);
      }) +
      /* The keeper's cottage sits just below the tower. */
      path('M177 83l9-9 17 1 9 8-3 1v8l-32 5Z', p, i, 1.6) +
      path('M178 83l8-9 17 1 9 8-20-1-6-5-6 7Z', i) +
      rect(183, 86, 3, 5, i) + rect(196, 85, 3, 4, i) + rect(202, 85, 3, 4, i) +
      path('M159 64h17l5 30-28 5Z', p, i, 1.8) +
      path('M170 65h6l5 29-10 2 1-6-1-9Z', i) +
      path('M156.7 76.5l20.5-3 .9 6-22.4 3.7Z', i) +
      stroke('M154 98l25-5m-23.6 1.5 17-3m-16.6.4 10.8-2.1', i, .78) +
      rect(163, 67, 2.8, 4.8, i) + rect(162, 84, 2.7, 4.1, i) +
      path('M159 64l-2-3h21l-2 3Z', p, i, 1) +
      rect(156, 60, 23, 2, p) + rule(155.5, 56.2, 179.5, 56.2, p, 1.1) +
      repeat(7, k => rule(156 + k * 3.8, 56, 156 + k * 3.8, 60.2, p, .72)) +
      path('M161 56V47h12v9Z', p, i, 1) + rect(162.3, 47.8, 1.1, 7, i) + rect(170.6, 47.8, 1.1, 7, i) +
      circle(166.9, 51.6, 2.4, '#fff1bb') +
      path('M157.8 46.7l2.5-1.8 6.5-5.3 7 5.5 2.5 1.6Z', p) +
      rule(167, 40.5, 167, 36, p, 1.1) + circle(167, 35.8, 1.2, p);
  }
  function station(p, i) {
    const clock = circle(150, 74, 39, i) + circle(150, 74, 35.8, p) +
      circle(150, 74, 33.9, i) + circle(150, 74, 32.6, p) +
      repeat(60, k => {
        const a = k * Math.PI / 30, inner = k % 5 ? 29.3 : 25.9;
        return rule(150 + inner * Math.sin(a), 74 - inner * Math.cos(a),
          150 + 31 * Math.sin(a), 74 - 31 * Math.cos(a), i, k % 5 ? .64 : 1.7);
      }) + stroke('M150 74l-13-11m13 11 15-18', i, 3.5) + circle(150, 74, 3.3, i);
    return rect(10, 12, 234, 145, p) +
      repeat(19,k => rule(9, 21 + k * 7.25, 244, 19 + k * 7.25, i, .56)) +
      path('M11 75L118 33l126 5v-26H11Z', i) +
      stroke('M10 65l104-39 128 3m-200 28L32 23m21 28 20-25 14 13m15-5 14-13 23 13 20-13 17 12 20-12 22 13', p, 1.2) +
      path('M13 113L75 80l44-20 118 14v47H13Z', i) +
      repeat(13,k => path('M' + (14 + k * 17.5) + ' 103l14-6v18h-14Z', p)) +
      path('M13 148l95-23 129-4v5l-128 2-47 24Z', i) +
      rule(79,151,191,127,i,1.8) + rule(122,151,220,129,i,1.8) +
      path('M186 39v111h10V39l13 4V19l-14-3-11 3-1 20Z', i) +
      stroke('M189 42v106m5-120h9v11m-12 18q-11-16-27-19l-2-7q22 0 29 11', p, 1.3) +
      path('M143 38v-7q0-9 9-9t8 8h-4q0-5-4-5t-4 6v7Z', i) + clock;
  }
  function greenhouse(p, i) {
    const panes = repeat(9, k => rule(69 + k * 13.6, 82, 69 + k * 13.6, 122, i, 1.4)) +
      repeat(9,k => stroke('M' + (69 + k*13.6) + ' 83Q' + (74+k*12.8) + ' 58 ' + (94+k*8.4) + ' 51', i, 1.16));
    const plants = repeat(21, k => {
      const x = 70 + k * 6.1, y = 127 - (k % 3) * 2, h = 13 + 11 * Math.sin(k * 2.7);
      return stroke('M'+x+' '+y+'q-4 -16 2 -'+(h+8), i, 1.3) +
        path('M'+x+' '+(y-5)+'q-10-1-10-13 8 3 10 13m0-8q8-3 10-14-9 3-10 14Z', i);
    });
    return rect(12, 13, 228, 144, p) +
      repeat(13,k=>rule(12,23+k*7,241,23+k*7,i,.52)) +
      path('M11 111q6-26 16-22 4-17 14-16 8 0 13 11 9-5 13 7 7-5 13 7 10-17 25-12 13-5 22 9 14-15 23-7 13-12 30 0 13-21 22-17 10-6 18 11 8-11 20-9v56H11Z',i) +
      path('M52 131V83q7-28 40-39l6-5h63l9 7q28 8 38 36v49Z',p,i,2) +
      path('M51 83q9-28 41-39l6-5h62l10 7q-6-2-11-2h-55q-30 6-42 39Z',i) +
      panes + stroke('M52 83h155m-149 14h146m-149 25h149m-67-75h24q21 17 27 37m-82-35h-8q-23 14-29 34',i,1.7) +
      plants + path('M115 128V91q9-14 19 0v37Zm3-3h13V93q-6-9-13 0Z',i,'none',0,'fill-rule="evenodd"') +
      rule(125,89,125,127,i,1) + path('M41 131h176v5H41Z',i) +
      repeat(6,k=>stroke('M14 '+(139+k*2.4)+'h71m5 0h31m8 0h67m8 0h32',i,.7)) +
      repeat(7,k=>path('M'+(12+k*6)+' 152q-2-13-9-23 11 6 12 16-1-20 7-28-4 18-4 26 6-9 13-11-5 9-11 20Z',i));
  }
  function bridge(p, i) {
    const truss = repeat(8,k=>stroke('M'+(17+k*27.5)+' 83l13.75 12 13.75-12',i,2.2));
    return rect(11, 13, 231, 142, p) +
      repeat(10,k=>rule(12,22+k*6.1,240,22+k*6.1,i,.45)) +
      clouds(i,i,65,35,.72) + clouds(i,i,165,22,.85) +
      path('M12 94l22-8 17 2 14-8 20-1 15-9 21 5 19-9 16 7 15-3 15 5 15-12 16 6 26-8v46H12Z',i) +
      waves(p,i,105,318) +
      path('M9 80h234v19H9Z',p,i,2) + truss +
      path('M67 115V55h9v60Zm89-6V39h10v71Z',i) +
      stroke('M68 55v-5h8v5m79-15v-7h12v7M11 81q30-1 59-32 43 63 90-16 36 58 82 46',i,2.8) +
      stroke('M12 84q31-1 58-32 43 64 90-16 36 58 82 46',p,.72) +
      repeat(6,k => rule(18+k*8.5,80-(k*k*.62),18+k*8.5,81,i,1)) +
      repeat(13,k => {const t=(k+1)/14; return rule(71+t*89,49*(1-t)*(1-t)+2*111*(1-t)*t+33*t*t,71+t*89,81,i,.85);}) +
      repeat(9,k => {const t=(k+1)/10; return rule(161+t*80,34*(1-t)*(1-t)+2*87*(1-t)*t+81*t*t,161+t*80,81,i,.87);}) +
      path('M64 115h16l3 5H61Zm88-4h17l3 5h-23Z',i) +
      path('M8 141l21-8 21-4 18-7 9-1-9 7-23 10-9 12h-27Zm200 8 9-10 22-9 5 23Z',i) +
      path('M103 121h28l-6 5h-17Zm13-1v-17l-10 16h9Zm2 0v-13l9 13Z',i);
  }
  function chimneys(p,i) {
    const stack = (x,y,h,w) => {
      const base=y+h;
      return path('M'+x+' '+y+'h'+w+'l4 '+h+'h-'+(w+8)+'Z',p,i,2) +
        path('M'+(x+w*.55)+' '+y+'h'+(w*.45)+'l4 '+h+'h-'+(w*.63+3)+'Z',i) +
        repeat(Math.floor(h/5),k=>rule(x-k*.15,y+2+k*5,x+w+k*.18,y+2+k*5,i,.7)) +
        rect(x-1.8,y-2,w+3.6,3.3,i) + rule(x-3,base,x+w+4,base,i,1.4);
    };
    return rect(12,13,229,142,p) + repeat(18,k=>rule(12,21+k*5.3,240,21+k*5.3,i,.55)) +
      path('M79 48q-6-9-18-9 7-5-6-9 9-2 19 3 9-1 13 7 5 0 6 7Zm75-22q-3-7-16-9l27-5 23 2q-13 6-19 13Z',i) +
      clouds(i,i,17,75,1.2) + clouds(i,i,171,47,.83) + stack(84,48,67,10) + stack(155,29,88,12) +
      path('M11 137v-30l24-16v11l24-15v13l26-15v12l22-14v45l39-22v-9l23-12v13l23-15v18l20-14v11l31-14v74H11Z',i) +
      repeat(19,k=>rect(17+k*11.7,114+(k%3),6.1,8,p)) +
      repeat(21,k=>{const x=9+k*11;return stroke('M'+x+' 134l8-3m-6 9 12-5m-7 11 11-5',p,.7);}) +
      stroke('M12 108l23-14v12l24-15v13l25-14v12l19-13m45 15 20-13v12l24-14v16l20-13v10l27-13',p,.98);
  }
  function observatory(p,i) {
    const dome = path('M70 94a65 65 0 0 1 130 0Z',p,i,2) +
      repeat(7,k=>stroke('M135 29Q'+(72+k*18)+' 44 '+(70+k*21.65)+' 93',i,1.25)) +
      stroke('M78 67q55-18 114 0m-117 9q59-13 122 0m-126 8q65-8 128 0',i,.8) +
      path('M130 29q-15 16-20 62h12q5-39 14-62Z',i) +
      path('M66 92h137v7H66Z',p,i,2) + path('M74 99h122v31H74Z',p,i,2) +
      repeat(11,k=>rect(78+k*10.6,104,5.3,15,i)) +
      stroke('M73 123h125m-125 4h125',i,1.1);
    return rect(12,13,229,142,i) + stars(p,2014) +
      stroke('M33 72l13-10 13 3 12-12m109-13 10-9 13 6 10-11',p,.36) +
      circle(46,62,1.7,p) + circle(59,65,1,p) + circle(71,53,1.5,p) +
      path('M10 119l34-26 13 8 20-18 34 25 19-8 23 4 23-12 8 1 20-16 39 28 4 37H10Z',p) +
      stroke('M13 122l31-25 12 8 6-2m139-5 4-15 15 15 15 8',i,.9) + dome +
      path('M11 142q28-10 48-9l29-7 61 4 45-4 48 9v18H11Z',i) +
      repeat(7,k=>stroke('M'+(14+k*4)+' '+(143+k*2)+'q20-5 40-6m9-1q26-5 52-3m8 1 33-2m9 0 38 1',p,.66));
  }
  function islands(p,i) {
    return rect(12,13,229,142,p) +
      repeat(14,k=>rule(12,18+k*5.5,240,18+k*5.5,i,.5)) +
      circle(167,44,14,p) + circle(167,44,11.5,i) +
      clouds(i,i,67,39,.8) + clouds(i,i,164,58,.75) +
      waves(p,i,91,17) +
      path('M11 100l16-7 14-2 14-10 10-1 17-17 10 9 16 5 7 6 19 3 12 6 13 2 10 8H11Z',i) +
      stroke('M38 94l20-10 11-1 14-17-9 19-12 3m10 0 11-9 7 1m-2-6 10 7 11 2 6 5 17 2',p,.9) +
      path('M138 114l11-3 9-8 17-5 13-15 9-5 13 10 13 3 15 7 10 4v16Z',i) +
      stroke('M153 110l19-8 16-12 9-10-5 12-9 8m11-6 5-6 13 8 12 2',p,.96) +
      path('M12 151l5-8 15-5 10-6 12 2 15-5 11 3 7 6 17 4 9 5 20 5Zm163 4 11-7 12-4 9-9 18-1 9-7 8 1v29Z',i) +
      path('M48 131v-20h2v20Zm-6-13 7-10 7 10-6-1 8 10-9-4-9 4 8-11Zm14 14v-14h2v15Zm-3-8 4-9 5 9-4-1 6 8-7-3-6 2 6-7Z',i) +
      stroke('M113 61q3 0 5 4 2-4 6-4m5 8q2 0 4 3 1-2 4-3',i,1.2);
  }
  function postOffice(p,i) {
    const window = (x,y) => path('M'+x+' '+(y+11)+'v-7a4 4 0 0 1 8 0v7Z',i) +
      rule(x+4,y+.4,x+4,y+11,p,.68) + rule(x+.5,y+5.3,x+7.5,y+5.3,p,.62);
    return rect(12,13,229,143,p) +
      repeat(19,k=>rule(13,21+k*5.5,240,21+k*5.5,i,.45)) + clouds(i,i,69,26,.78) + clouds(i,i,176,29,.7) +
      path('M15 127V84l32-9 10 3V69l32-8 36 5 19-6 32 8 19-9 27 10v63Z',i) +
      path('M39 130V86h59V71h58v14h57v45Z',p,i,2) +
      path('M37 86l12-12h45l7-8h52l6 8h46l10 13h-57l-31-10-29 10Z',i) +
      path('M93 86l36-24 36 24v4H93Z',p,i,2) +
      path('M102 84l27-18 26 18Z',i) + circle(129,78,3.8,p) +
      repeat(3,k=>window(49+k*16,94)) + repeat(3,k=>window(166+k*15,94)) +
      repeat(3,k=>window(49+k*16,113)) + repeat(3,k=>window(166+k*15,113)) +
      repeat(4,k=>{const x=99+k*17;return rect(x,92,5,34,i)+rect(x-1.6,91,8,2,i)+rect(x-1.6,125,8,2.5,i);}) +
      path('M117 130v-20a10 10 0 0 1 20 0v20Z',i) + rule(127,102,127,128,p,.95) +
      rule(119,111,135,111,p,.85) + rect(34,130,184,3.6,i) + rect(88,135,82,2,i) +
      repeat(5,k=>stroke('M13 '+(138+k*3)+'h61m6 0h26m8 0h48m8 0h65',i,.55)) +
      stroke('M129 63V42',i,1.3) + path('M130 43q7 3 15-1l-1 10q-7 3-14 0Z',i);
  }
  const scenes = [lighthouse, station, greenhouse, bridge, chimneys, observatory, islands, postOffice];
  function stamp(index) {
    const n = Number.isInteger(index) && index >= 0 && index < issues.length ? index : 0;
    const [title, paper, ink, value] = issues[n], id = 'post-stamp-' + (++serial);
    const random = rng(1729 + n);
    const specks = repeat(265, () => {
      const x=14+random()*224, y=14+random()*162;
      return rect(x.toFixed(2), y.toFixed(2), (.35+random()*.85).toFixed(2), (.3+random()*.48).toFixed(2), random()>.58?ink:paper);
    });
    const darkSky = n === 0 || n === 5;
    const label = darkSky ? paper : ink, background = darkSky ? ink : paper;
    return '<svg xmlns="http://www.w3.org/2000/svg" width="252" height="190" viewBox="0 0 252 190" role="img" aria-label="' +
      title + ' postage stamp" style="display:block;width:100%;height:auto"><defs><clipPath id="' + id + '"><rect x="16" y="16" width="220" height="134"/></clipPath></defs>' +
      path(perforations(), paper) + rect(12.4,12.4,227.2,165.2,ink) + rect(14.2,14.2,223.6,161.6,paper) +
      '<g clip-path="url(#'+id+')">' + scenes[n](paper,ink) + '</g>' +
      path('M16 16h44v24l-6 5H16Z',background) +
      '<text x="23" y="39" fill="'+label+'" font-family="Georgia,Times New Roman,serif" font-size="26" font-weight="bold">'+value+'</text>' +
      rule(21,42.2,52,42.2,label,.65) +
      rect(16,152,220,22,ink) + rule(21,154.4,231,154.4,paper,.55) + rule(21,171.9,231,171.9,paper,.55) +
      '<text x="126" y="169.4" text-anchor="middle" font-family="Noto Serif CJK SC,Source Han Serif SC,Songti SC,SimSun,serif" font-weight="bold" font-size="16.5" fill="'+paper+'">光邮</text>' +
      rule(25,163.3,96,163.3,paper,.65) + rule(156,163.3,227,163.3,paper,.65) +
      path('M99 163.3l2.6-1.9 2.6 1.9-2.6 1.9Zm48 0 2.6-1.9 2.6 1.9-2.6 1.9Z',paper) +
      '<g opacity=".38">'+specks+'</g></svg>';
  }
  window.PostArt = { stamp };
})();

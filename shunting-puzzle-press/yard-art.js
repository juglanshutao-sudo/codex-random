/* Pixel artwork for Night Shift Yard. All scene coordinates use an 800 × 400 grid. */
(() => {
  'use strict';

  const W = 800;
  const H = 400;
  const rails = [218, 284, 350];
  const backCarX = [673, 615, 645];
  const engineX = 34;
  const headCarX = 121;
  const spacing = 58;
  const palette = [
    {body: '#ad5747', dark: '#673b39', light: '#e49570'},
    {body: '#789b89', dark: '#3b645f', light: '#b2c0a2'},
    {body: '#c39957', dark: '#785e3c', light: '#e8c688'},
    {body: '#6888a3', dark: '#40546c', light: '#a2b7c4'},
    {body: '#b88a62', dark: '#675043', light: '#e3ba81'},
    {body: '#9b849e', dark: '#5d526d', light: '#cbb5c4'}
  ];
  const ink = '#1d3139';
  const cream = '#fff0c5';
  let background;
  let rollingStock;
  const labelHits=new WeakMap();
  let lastLabels=[];

  function rng(seed) {
    return () => {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      return seed / 4294967296;
    };
  }

  function rect(g, x, y, w, h, color) {
    g.fillStyle = color;
    g.fillRect(Math.round(x), Math.round(y), w, h);
  }

  // Rasterize diagonals on the same grid as the scenery and sprite details.
  function line(g, x0, y0, x1, y1, color, width = 1) {
    x0 = Math.round(x0); y0 = Math.round(y0);
    x1 = Math.round(x1); y1 = Math.round(y1);
    const dx = Math.abs(x1 - x0), sx = x0 < x1 ? 1 : -1;
    const dy = -Math.abs(y1 - y0), sy = y0 < y1 ? 1 : -1;
    let err = dx + dy;
    g.fillStyle = color;
    while (true) {
      g.fillRect(x0, y0, width, width);
      if (x0 === x1 && y0 === y1) return;
      const e2 = 2 * err;
      if (e2 >= dy) { err += dy; x0 += sx; }
      if (e2 <= dx) { err += dx; y0 += sy; }
    }
  }

  function poly(g, points, color) {
    // Scanline fill avoids blurry antialiasing, including on roofs and hopper sides.
    const ys = points.map(p => p[1]);
    g.fillStyle = color;
    for (let y = Math.ceil(Math.min(...ys)); y <= Math.max(...ys); y++) {
      const cuts = [];
      for (let i = 0, j = points.length - 1; i < points.length; j = i++) {
        const [x0, y0] = points[j], [x1, y1] = points[i];
        if ((y0 <= y && y < y1) || (y1 <= y && y < y0)) {
          cuts.push(x0 + (y - y0) * (x1 - x0) / (y1 - y0));
        }
      }
      cuts.sort((a, b) => a - b);
      for (let i = 0; i + 1 < cuts.length; i += 2) {
        const start = Math.round(cuts[i]), end = Math.round(cuts[i + 1]);
        g.fillRect(start, y, end - start, 1);
      }
    }
  }

  const digits = [
    ['111','101','101','101','111'], ['010','110','010','010','111'],
    ['111','001','111','100','111'], ['111','001','111','001','111'],
    ['101','101','111','001','001'], ['111','100','111','001','111'],
    ['111','100','111','101','111']
  ];

  function number(g, n, x, y, scale, color) {
    const text = String(n).padStart(2, '0');
    for (const digit of text) {
      digits[+digit].forEach((row, j) => {
        for (let i = 0; i < 3; i++) {
          if (row[i] === '1') rect(g, x + i * scale, y + j * scale, scale, scale, color);
        }
      });
      x += 4 * scale;
    }
  }

  function mix(a, b, p) {
    const value = [0, 2, 4].map(i => {
      const av = parseInt(a.slice(i, i + 2), 16), bv = parseInt(b.slice(i, i + 2), 16);
      return Math.round(av + (bv - av) * p);
    });
    return 'rgb(' + value.join(',') + ')';
  }

  function sky(g, rand) {
    // Layered ink bands and horizontal stipple give the sky a printed grain.
    const stops = [[0,'384d60'],[43,'596274'],[79,'937c86'],
      [112,'c6988f'],[143,'e9b58f'],[177,'e2b594']];
    for (let i = 1; i < stops.length; i++) {
      const [top, a] = stops[i - 1], [bottom, b] = stops[i];
      for (let y = top; y < bottom; y += 3) {
        rect(g, 0, y, W, 3, mix(a, b, (y - top) / (bottom - top)));
      }
    }
    for (let i = 0; i < 3500; i++) {
      const x = rand() * W, y = rand() * 167;
      rect(g, x, y, rand() > .96 ? 5 : 1, 1, rand() > .49 ? '#f4ccbb18' : '#344c6019');
    }
    const stars = [[22,16],[66,33],[190,17],[222,28],[292,12],[349,33],[420,17],[481,9],[631,24],[704,11],[755,31]];
    stars.forEach(([x,y],i) => {
      rect(g,x,y,i % 3 ? 1 : 2,1,'#d6c6af');
      if (i === 4) rect(g,x,y - 1,1,3,'#b8b5aa');
    });
    // Low sun. Irregular cloud edges cross its disc farther down.
    for (let y = -22; y <= 22; y++) {
      const r = Math.floor(Math.sqrt(22 * 22 - y * y));
      rect(g, 480 - r, 86 + y, 2 * r + 1, 1, y < -4 ? '#f9c99d' : '#ffd2a1');
    }
    function cloud(x, y, width, height, color) {
      for (let k = 0; k < height; k += 2) {
        const edge = Math.sin(Math.PI * (k + 1) / (height + 2));
        const len = width * (.52 + .48 * edge) + rand() * 8;
        const left = x + (width - len) * .5 + rand() * 10;
        rect(g, left, y + k, Math.floor(len), 2, color);
        if (k > height * .45) rect(g, left - 9 - rand() * 15, y + k + 1, 13, 1, color);
      }
    }
    cloud(-33,35,174,6,'#68707d');
    cloud(68,40,149,5,'#707581');
    cloud(209,47,110,4,'#767785');
    cloud(390,33,98,5,'#6b7482');
    cloud(578,41,225,8,'#737785');
    cloud(516,53,108,5,'#89808a');
    cloud(232,80,126,5,'#ad9091');
    cloud(325,84,98,3,'#b89793');
    cloud(451,91,89,3,'#c49992');
    cloud(455,98,139,4,'#d0a095');
    cloud(704,80,107,6,'#a28a90');
    cloud(-48,95,168,4,'#b69a97');
    for (let i = 0; i < 37; i++) {
      const y = 85 + rand() * 44;
      rect(g, rand() * 807 - 12, y, Math.floor(9 + rand() * 50), 1, '#e7ae982e');
    }
  }

  function bridgeCrane(g, x, y, size, color) {
    rect(g, x, y, size, 3, color);
    rect(g, x + 5, y - 8, size - 10, 2, color);
    for (let k = 5; k < size - 8; k += 13) {
      line(g, x + k, y - 6, x + k + 7, y, color);
      line(g, x + k + 7, y, x + k + 13, y - 6, color);
    }
    [10, size - 15].forEach(k => {
      line(g, x + k, y + 2, x + k - 6, 160, color, 2);
      line(g, x + k + 3, y + 3, x + k + 11, 160, color, 2);
    });
    rect(g, x + size * .42, y + 2, 8, 5, color);
    line(g,x + size * .42 + 3,y + 7,x + size * .42 + 3,y + 23,color);
  }

  function skyline(g, rand) {
    const far = '#87838a';
    // Distant sawtooth roofs, chimneys and port cranes.
    let x = -5;
    while (x < W) {
      const w = 6 + Math.floor(rand() * 24), high = 8 + Math.floor(rand() * 19);
      rect(g,x,150 - high,w,23 + high,far);
      if (rand() < .34) rect(g,x + w / 2,138 - high,2,15,far);
      x += w + 2;
    }
    bridgeCrane(g, 182, 115, 75, far);
    bridgeCrane(g, 330, 105, 122, '#85828a');
    rect(g,276,120,5,25,far);
    rect(g,283,108,3,31,far);
    rect(g,289,114,4,28,far);
    poly(g,[[0,153],[20,133],[34,133],[49,143],[87,126],[103,130],[128,146],
      [154,139],[190,153],[190,160],[0,160]],'#747f84');
    // The buildings form a second, lower-contrast plane behind the shunting lead.
    const wall = '#60747a', shade = '#536b73', roof = '#506873';
    rect(g, 0, 140, 80, 25, wall);
    poly(g,[[0,138],[36,127],[77,133],[77,141],[0,141]],roof);
    rect(g, 139, 141, 111, 23, wall);
    for (let k = 0; k < 4; k++) {
      poly(g,[[139 + 26*k,143],[163 + 26*k,132],[164 + 26*k,143]],shade);
      rect(g,159 + 26*k,135,3,6,'#8c9290');
    }
    for (let k = 0; k < 9; k++) {
      rect(g,147 + 11*k,148,5,7,'#455e69');
      if (k % 3 === 0) rect(g,147 + 11*k,148,4,4,'#d5a97d');
    }
    rect(g,261,146,28,16,shade);
    poly(g,[[254,146],[269,136],[282,136],[294,146]],roof);
    rect(g,329,146,57,16,shade);
    [396,412,428].forEach((sx,i) => {
      rect(g,sx,135,15,28,shade);
      rect(g,sx + 1,133,13,2,'#78868a');
      poly(g,[[sx - 1,135],[sx + 7,127 + i % 2],[sx + 16,135]],'#6d8084');
      rect(g,sx + 2,137,2,23,'#75868a');
    });
    rect(g,448,145,48,18,wall);
    poly(g,[[445,144],[461,137],[492,137],[502,145]],roof);
    // A riveted municipal water tank and the narrow ladder below its catwalk.
    const tower = '#405864', steel = '#526974', edge = '#a09b92';
    [[95,112,85,163],[119,112,126,163],[103,113,102,160],[115,113,117,160]].forEach(p => line(g,...p,tower,3));
    line(g,95,119,123,153,tower,2);
    line(g,118,120,90,153,tower,2);
    line(g,92,138,122,138,tower,2);
    poly(g,[[84,84],[87,81],[128,81],[132,85],[131,106],[125,111],[117,116],[98,116],[87,109],[84,105]],tower);
    rect(g,87,85,41,19,steel);
    rect(g,89,86,4,17,'#667982'); rect(g,95,84,3,19,'#5d727a');
    rect(g,123,84,5,22,'#465f6a');
    rect(g,84,89,48,2,tower); rect(g,84,101,48,2,tower);
    poly(g,[[80,83],[83,80],[104,70],[110,69],[134,81],[135,84]],tower);
    line(g,83,81,106,70,edge);
    rect(g,106,66,2,5,steel); rect(g,103,66,7,1,'#7c8587');
    rect(g,81,106,53,3,tower); rect(g,81,105,53,1,'#9a9790');
    line(g,128,93,128,144,'#a39e8c');
    line(g,132,93,132,146,'#758389');
    for (let y = 95; y <= 145; y += 4) rect(g,129,y,3,1,tower);
    // Powerhouse exhaust drifts sideways in broken, pale-edged pixel clusters.
    function smoke(sx, sy, length) {
      for (let k = length; k >= 0; k--) {
        const drift = sx + 2.6*k, up = sy - Math.min(16,k*.59) + Math.sin(k*.23)*2;
        const size = 3 + Math.floor(k*.21);
        rect(g,drift,up - 1,size + 4,3,'#a59a9c55');
        if (k < length*.71) rect(g,drift + 1,up + 2,size + 1,3,'#88858c80');
      }
    }
    smoke(611,72,28); smoke(648,51,37);
    function stack(sx, top, w) {
      poly(g,[[sx + 2,top],[sx + w - 2,top],[sx + w + 1,142],[sx - 2,142]],'#566873');
      rect(g,sx + 3,top + 2,2,137-top,'#8b8989');
      for (let y = top + 9; y < 118; y += 18) {
        rect(g,sx + 1,y,w - 1,4,'#9c8780');
        rect(g,sx + w - 4,y,3,4,'#7e7577');
      }
      rect(g,sx,top,w,3,'#425966');
      rect(g,sx + 1,top,w - 2,1,'#929094');
    }
    stack(605,75,10); stack(642,55,12);
    const pw = '#4c6570', pwDark = '#3e5663';
    rect(g,509,134,38,29,pw);
    poly(g,[[505,134],[513,128],[544,128],[553,135]],pwDark);
    rect(g,549,117,122,45,pw);
    poly(g,[[542,117],[553,112],[600,112],[606,103],[647,103],[657,109],[674,112],[676,118]],pwDark);
    rect(g,550,119,119,2,'#88908d');
    rect(g,553,126,111,2,'#3d5664');
    rect(g,556,129,4,27,'#60747a');
    for (let k = 0; k < 9; k++) {
      const wx = 563 + k * 11;
      rect(g,wx,132,7,12,pwDark);
      rect(g,wx + 1,133,5,8,k % 3 ? '#a88c76' : '#e5b480');
      rect(g,wx + 3,132,1,10,pwDark); rect(g,wx,137,7,1,pwDark);
      rect(g,wx,148,5,5,k % 4 ? pwDark : '#b2977f');
    }
    rect(g,675,133,75,30,pw);
    for (let k = 0; k < 3; k++) {
      poly(g,[[671 + k*25,134],[693 + k*25,123],[695 + k*25,134]],pwDark);
      rect(g,689 + k*25,128,3,5,'#8d9290');
    }
    // Shrubs break up the horizon and hide the building foundations.
    for (let k = 0; k < 250; k++) {
      const tx = Math.floor(rand()*W), th = 2 + Math.floor(rand()*7);
      rect(g,tx,162 - th,5 + Math.floor(rand()*7),th,'#4a636b');
      rect(g,tx + 1,159 - th,3,3,'#596d71');
    }
    rect(g,0,160,W,7,'#435c65');
  }

  function sag(g, x0, y0, x1, y1, depth, color) {
    let lastX = x0, lastY = y0;
    for (let k = 1; k <= 36; k++) {
      const t = k / 36, x = x0 + (x1 - x0)*t, y = (1-t)*y0 + t*y1 + 4*t*(1-t)*depth;
      line(g,lastX,lastY,x,y,color);
      lastX=x; lastY=y;
    }
  }

  function telegraph(g) {
    const wood = '#3d545e', sunlit = '#7e7d78';
    const poles = [[-80,57],[39,76],[306,109],[513,123],[768,76],[865,68]];
    for (let i = 1; i < poles.length; i++) {
      const [x0,y0] = poles[i-1], [x1,y1] = poles[i];
      sag(g,x0 - 7,y0,x1 - 7,y1, i === 3 ? 9 : 15,'#52616c');
      sag(g,x0 + 7,y0+2,x1 + 7,y1+2, i === 3 ? 12 : 19,'#5e6971');
    }
    poles.slice(1,-1).forEach(([x,y],i) => {
      const w = i === 0 || i === 3 ? 4 : 3;
      rect(g,x,y-4,w,167-y+4,wood);
      rect(g,x,y+8,1,161-y,sunlit);
      rect(g,x-11,y+2,24,3,wood); rect(g,x-10,y+2,23,1,'#8e8981');
      [-8,7].forEach(d=>{rect(g,x+d,y-2,3,4,'#536b72');rect(g,x+d,y-3,3,1,'#bcc0b3');});
      line(g,x-7,y+5,x+1,y+12,wood);
      line(g,x+10,y+4,x+2,y+11,wood);
      if (i===0 || i===3) {
        rect(g,x+5,y+11,4,10,'#485e67');rect(g,x+5,y+11,3,2,'#96958a');
      }
    });
  }

  function lamp(g, x, y, right) {
    const d = right ? 1 : -1;
    rect(g,x,y+6,2,170-y,'#415a63');
    line(g,x,y+8,x + 6*d,y+2,'#546b72',2);
    line(g,x + 5*d,y+2,x + 15*d,y+2,'#566c73',2);
    rect(g,x+15*d-4,y+4,9,2,'#3a525c');
    rect(g,x+15*d-3,y+6,7,2,'#f6c58f');
    rect(g,x+15*d-2,y+8,5,2,'#e9b47b55');
  }

  const yardColor = '#344e57';
  function ground(g, rand) {
    rect(g,0,165,W,H-165,yardColor);
    rect(g,0,166,W,18,'#69797a');
    rect(g,0,178,W,15,'#576c70');
    rect(g,0,193,W,35,'#4e656a');
    rect(g,0,228,W,40,'#496168');
    rect(g,0,268,W,37,'#435d65');
    rect(g,0,305,W,50,'#405a62');
    rect(g,0,355,W,45,'#3b555d');
    for (let i = 0; i < 370; i++) {
      const x = Math.floor(rand()*810)-10, y = Math.floor(174+rand()*226);
      rect(g,x,y,Math.floor(3+rand()*23),rand()>.85?2:1,rand()>.45 ? '#8d93802e' : '#243f492a');
    }
    for (let i = 0; i < 7100; i++) {
      const x = rand()*W, y=166 + rand()*234, depth=(y-166)/234;
      const width = rand() > .66 ? 1+Math.floor(rand()*(2+depth*2)) : 1;
      const bright = rand();
      rect(g,x,y,width,1,bright > .62 ? '#a4a18b47' : bright > .36 ? '#ababa226' : '#18343c45');
      if (depth>.4 && width>2) rect(g,x+1,y+1,width-1,1,'#293f453b');
    }
    // A boundary fence and maintenance way run along the back of the yard.
    for (let x = 0; x < W; x += 7) {
      line(g,x,164,x+8,172,'#88928a');
      line(g,x,173,x+8,165,'#52686a');
    }
    rect(g,0,163,W,1,'#b2a99a'); rect(g,0,172,W,1,'#637673');
    for (let x=-6; x<W; x+=37) {
      rect(g,x,161,2,15,'#435b60');rect(g,x,161,1,12,'#9b9d8e');
    }
    rect(g,0,176,W,2,'#425d62');
    for (let x = 4; x < W; x+=12) {
      rect(g,x,182,6,2,'#667778'); rect(g,x,183,6,1,'#4b6368');
    }
    rect(g,0,181,W,1,'#a1a194');
    // Grass grows in discontinuous patches between the leads.
    const patches=[[4,242],[174,240],[222,325],[16,335],[394,251],[638,252],
      [742,257],[473,313],[701,307],[56,375],[316,374],[748,380],[783,198]];
    patches.forEach(([x,y]) => {
      for (let i=0; i<30; i++) {
        const xx=x+rand()*28, yy=y+rand()*5, high=2+rand()*5;
        line(g,xx,yy,xx-2+rand()*4,yy-high,rand()>.47?'#838571':'#526c66');
      }
    });
  }

  function routeY(x,row) {
    const t = Math.max(0, Math.min(1, (x-295)/145));
    return rails[1] + (rails[row]-rails[1])*t*t*(3-2*t);
  }

  function trackBed(g, row, start, end) {
    for (let x=start; x<=end; x++) {
      const y = Math.round(routeY(x,row));
      rect(g,x,y-4,1,14,'#364f55');
      rect(g,x,y+9,1,3,'#3c555b');
    }
  }

  function sleepers(g, row, start, end) {
    for (let x=start; x<=end; x+=10) {
      const y=Math.round(routeY(x,row)), tilt=routeY(x+3,row)-routeY(x-3,row);
      line(g,x+tilt,y-4,x-tilt-3,y+9,'#293e43',3);
      line(g,x+tilt,y-3,x-tilt-3,y+8,'#726e60',2);
      rect(g,x-tilt-3,y+8,3,1,'#343e3d');
    }
  }

  function rail(g,row,start,end,offset) {
    for (let x=start; x<=end; x++) {
      const y = Math.round(routeY(x,row)) + offset;
      rect(g,x,y,1,1,'#a4ada2');
      rect(g,x,y+1,1,2,'#51696b');
      rect(g,x,y+3,1,1,'#293e45');
    }
  }

  function tracks(g) {
    trackBed(g,1,0,749);
    for (const row of [0,2]) trackBed(g,row,295,749);
    sleepers(g,1,0,749);
    for (const row of [0,2]) sleepers(g,row,305,749);
    for (const row of [0,1,2]) {
      const start=row===1?0:295;
      rail(g,row,start,747,-2); rail(g,row,start,747,5);
    }
  }

  function buffer(g, row, selected, scale) {
    const y=rails[row], active=row===selected;
    rect(g,738,y+7,21,2,'#2c4249');
    line(g,738,y+5,748,y-9,'#37474b',3);
    line(g,754,y+5,748,y-9,'#37474b',3);
    line(g,739,y+3,747,y-8,'#978c78',2);
    rect(g,740,y-10,15,5,'#334c53');rect(g,740,y-10,15,2,'#c6a078');
    const boardW=7*scale+10, boardH=5*scale+8;
    const bx=767-Math.floor(boardW/2), by=y-12-boardH;
    rect(g,765,y-16,3,20,'#2d444a');
    rect(g,765,y-13,1,16,'#9c9681');
    rect(g,bx,by,boardW,boardH,'#253e45');
    rect(g,bx+1,by+1,boardW-2,boardH-2,active?'#ecc694':'#9ca99b');
    rect(g,bx+3,by+3,boardW-6,boardH-6,active?'#684c39':'#30464d');
    number(g,row+1,bx+5,by+4,scale,active?cream:'#f2edce');
  }

  function foreground(g) {
    // Spare sleepers, stacked in two directions, and a cable reel.
    function timber(x,y,w) {
      poly(g,[[x,y],[x+5,y-3],[x+w,y-3],[x+w-5,y]],'#90836b');
      rect(g,x,y,w-5,3,'#796e5c');rect(g,x,y+3,w-5,2,'#3d4744');
      rect(g,x,y,3,4,'#b19a77');
      for(let xx=x+12;xx<x+w-13;xx+=16) rect(g,xx,y+1,7,1,'#5c5b50');
    }
    for(let k=0;k<3;k++) timber(14+k*3,366-k*4,57);
    timber(19,353,56);timber(29,350,48);
    rect(g,86,366,19,2,'#354c50');
    for(const x of [87,96]) {
      poly(g,[[x+3,354],[x+8,354],[x+11,358],[x+11,363],[x+8,367],[x+3,367],[x,363],[x,358]],'#9c8a6d');
      rect(g,x+2,358,7,5,'#81765f');rect(g,x+4,359,3,3,'#405357');
    }
    // A hand-throw mechanism beside the points.
    rect(g,278,305,20,3,'#2a4249');
    rect(g,282,300,12,5,'#44595a');
    rect(g,282,299,12,2,'#959784');
    line(g,286,300,278,292,'#394e54',2);
    rect(g,275,289,6,4,'#d1936a');
    line(g,293,302,309,288,'#607373');
  }

  function makeSurface(w,h) {
    const canvas = typeof OffscreenCanvas !== 'undefined'
      ? new OffscreenCanvas(w,h) : document.createElement('canvas');
    canvas.width=w; canvas.height=h;
    return canvas;
  }

  function makeBackground() {
    const bg=makeSurface(W,H), g=bg.getContext('2d'), rand=rng(27831);
    sky(g,rand);
    skyline(g,rand);
    telegraph(g);
    lamp(g,186,116,true); lamp(g,465,126,false); lamp(g,716,115,false);
    ground(g,rand);
    tracks(g);
    foreground(g);
    return bg;
  }

  // Each 58 × 40 sprite has its front wheels on scanline 37.
  function runningGear(g, axles) {
    rect(g,0,31,58,2,'#293a3f');
    rect(g,1,30,4,2,'#968d78'); rect(g,54,30,3,2,'#968d78');
    rect(g,4,28,49,5,ink);
    rect(g,4,28,49,1,'#a19b83');
    axles.forEach(x=>{
      rect(g,x-3,32,7,4,'#192d35');
      rect(g,x-2,36,5,2,'#1c2f35');
      rect(g,x-2,33,5,3,'#637375');
      rect(g,x-1,34,2,1,'#b5b4a0');
    });
    rect(g,9,31,9,2,'#435255'); rect(g,39,31,9,2,'#435255');
  }

  function ladder(g,x,y,height) {
    rect(g,x,y,1,height,'#273d44'); rect(g,x+4,y,1,height,'#273d44');
    for(let i=1;i<height;i+=4) rect(g,x,i+y,5,1,'#c0b8a1');
  }

  function placard(g,id,scale) {
    const w=7*scale+4, h=5*scale+4;
    const x=Math.floor((58-w)/2), y=Math.max(3,Math.round(19-h/2));
    rect(g,x,y,w,h,'#22383e');
    rect(g,x,y,w,1,'#909486');
    number(g,id+1,x+2,y+2,scale,cream);
  }

  function boxcar(g,p,steel) {
    const y=steel?3:5;
    poly(g,[[3,y+4],[7,y],[49,y],[54,y+3],[54,29],[3,29]],ink);
    rect(g,5,y+3,47,23-(y-3),p.body);
    poly(g,[[3,y+4],[8,y],[49,y],[54,y+3],[51,y+4],[6,y+4]],p.dark);
    rect(g,7,y+1,42,2,p.light);
    rect(g,6,y+5,44,1,p.light);
    for(let x=7;x<=49;x+=steel?4:7) {
      rect(g,x,y+6,1,20-(y-3),p.dark);
      rect(g,x+1,y+6,1,20-(y-3),p.light);
    }
    if (!steel) {
      rect(g,20,y+6,17,18,p.dark);rect(g,21,y+7,15,16,p.body);
      rect(g,19,y+5,20,2,p.dark);rect(g,21,y+7,2,15,p.light);
      for(let yy=y+8; yy<y+21; yy+=3) rect(g,23,yy,12,1,p.dark);
    } else {
      rect(g,5,y+6,45,1,p.light);rect(g,5,24,46,2,p.dark);
      rect(g,20,8,17,18,p.dark);
      for(let x=22;x<36;x+=3) rect(g,x,9,1,15,p.body);
    }
    rect(g,4,27,50,2,p.dark);
    rect(g,5,26,12,1,p.light);
    ladder(g,46,steel?9:11,16);
  }

  function tankCar(g,p) {
    rect(g,10,26,7,4,p.dark); rect(g,41,26,7,4,p.dark);
    poly(g,[[3,13],[5,10],[9,7],[47,7],[52,10],[55,14],[55,21],[52,25],
      [47,27],[10,27],[5,24],[3,21]],ink);
    poly(g,[[5,14],[7,11],[11,9],[47,9],[51,11],[53,15],[53,21],[49,24],
      [46,25],[11,25],[7,22],[5,20]],p.body);
    rect(g,9,10,39,2,p.light);rect(g,6,13,45,2,'#9eaf96');
    rect(g,9,22,41,2,p.dark);rect(g,12,24,34,2,p.dark);
    [12,43].forEach(x=>{rect(g,x,9,2,16,p.dark);rect(g,x+2,10,1,13,p.light);});
    rect(g,24,5,10,4,p.dark);rect(g,25,4,9,2,p.light);
    rect(g,21,2,17,1,ink);rect(g,22,3,1,4,ink);rect(g,36,3,1,4,ink);
    ladder(g,47,9,18);
  }

  function openHopper(g,p) {
    poly(g,[[4,9],[53,9],[52,18],[45,28],[12,28],[5,18]],ink);
    poly(g,[[6,11],[51,11],[50,18],[44,26],[13,26],[7,18]],p.body);
    poly(g,[[8,17],[17,17],[19,25],[14,25]],p.dark);
    poly(g,[[24,16],[32,16],[32,25],[27,25]],p.dark);
    poly(g,[[41,17],[49,17],[44,24],[39,26]],p.dark);
    rect(g,4,9,50,3,p.light);rect(g,6,12,46,2,p.dark);
    // Heaped aggregate rises above the low lip.
    poly(g,[[7,9],[12,7],[15,7],[21,4],[27,6],[31,5],[37,7],[42,6],[50,9]],'#465453');
    [[16,7],[20,6],[25,7],[34,7],[41,8]].forEach(([x,y])=>rect(g,x,y,3,1,'#809084'));
    ladder(g,46,13,12);
  }

  function timberCar(g,p) {
    rect(g,3,24,51,4,'#6f8581'); rect(g,4,25,50,1,'#abc1aa');
    [[5,17,48],[6,12,46],[11,7,37]].forEach(([x,y,w],i)=>{
      rect(g,x,y+1,w,6,p.dark); rect(g,x+1,y,w-2,6,p.body);
      rect(g,x+4,y+1,w-6,1,p.light);
      rect(g,x+6,y+4,w-10,1,'#886849');
      rect(g,x+1,y+1,3,4,'#dcb480');
      rect(g,x+2,y+2,1,2,p.dark);
      rect(g,x+w-3,y+3,2,2,'#8c6d50');
      rect(g,x+12+i*3,y+3,5,1,'#b38b62');
    });
    [10,24,43].forEach(x=>{
      rect(g,x,8,3,18,'#485b59');rect(g,x,8,1,16,'#bda88a');
    });
  }

  function coveredHopper(g,p) {
    poly(g,[[4,10],[9,5],[47,5],[53,10],[52,19],[45,28],[13,28],[5,19]],ink);
    poly(g,[[6,11],[10,7],[47,7],[51,11],[50,19],[44,26],[14,26],[7,18]],p.body);
    poly(g,[[5,10],[10,5],[46,5],[53,10]],p.light);
    rect(g,9,4,39,2,p.dark);rect(g,12,3,9,1,p.light);rect(g,32,3,10,1,p.light);
    rect(g,6,11,45,2,p.dark);
    [10,19,36,44].forEach(x=>{
      line(g,x,13,x+(x<20?3:-2),24,p.dark,2);
      line(g,x,13,x+(x<20?3:-2),22,p.light);
    });
    rect(g,14,25,6,3,p.dark);rect(g,37,25,6,3,p.dark);
    ladder(g,46,12,14);
  }

  function makeCar(id,scale) {
    const sprite=makeSurface(58,40), g=sprite.getContext('2d'), p=palette[id];
    runningGear(g,[10,16,40,46]);
    switch (id) {
      case 0: boxcar(g,p,false);break;
      case 1: tankCar(g,p);break;
      case 2: openHopper(g,p);break;
      case 3: boxcar(g,p,true);break;
      case 4: timberCar(g,p);break;
      case 5: coveredHopper(g,p);break;
    }
    placard(g,id,scale);
    return sprite;
  }

  function makeEngine() {
    const sprite=makeSurface(89,58), g=sprite.getContext('2d');
    const paint='#c76c50', shadow='#894b40', lit='#efa57a', creamPaint='#e9cda3';
    // Exposed bogies, a low running board, steps and a coupler at each end.
    rect(g,0,48,87,3,ink);rect(g,1,47,86,2,'#8d8976');
    for(const x of [12,21,60,69]) {
      rect(g,x-4,47,9,7,ink);rect(g,x-2,54,5,2,ink);
      rect(g,x-2,50,5,4,'#697677');rect(g,x-1,50,3,2,'#a4a697');
    }
    rect(g,12,48,10,3,'#586465');rect(g,60,48,10,3,'#586465');
    rect(g,29,48,22,6,'#283e45');rect(g,32,49,17,1,'#65716c');
    rect(g,6,41,75,7,'#253b42');rect(g,5,41,77,2,creamPaint);
    rect(g,7,44,71,2,shadow);rect(g,2,45,5,2,'#d7a67f');
    rect(g,78,45,5,2,'#d7a67f');
    // Rear platform, cab with separate sash windows, and the long louvered hood.
    rect(g,9,27,17,14,shadow);rect(g,9,26,17,3,lit);rect(g,10,30,14,9,paint);
    rect(g,22,10,24,31,shadow);rect(g,24,12,21,28,paint);
    poly(g,[[19,11],[20,8],[41,7],[47,10],[47,12],[19,12]],ink);
    rect(g,21,8,22,2,lit);
    rect(g,24,14,19,12,'#344b53');
    rect(g,25,15,7,8,'#a6b7ae');rect(g,35,15,6,8,'#c8b69a');
    rect(g,26,16,5,4,'#6e969b');rect(g,36,16,4,3,'#e4c899');
    rect(g,24,24,19,2,creamPaint);
    rect(g,26,29,13,8,shadow);rect(g,27,30,11,1,lit);rect(g,37,31,1,4,creamPaint);
    poly(g,[[44,23],[47,20],[69,20],[74,22],[77,25],[77,39],[74,41],[44,41]],shadow);
    rect(g,46,23,27,14,paint);rect(g,47,21,22,2,lit);
    rect(g,46,34,28,3,creamPaint);rect(g,12,34,11,3,creamPaint);
    rect(g,47,27,18,5,shadow);
    for(let x=48;x<65;x+=3) rect(g,x,27,1,5,'#d48b69');
    rect(g,72,24,4,13,lit);rect(g,73,29,3,7,paint);
    rect(g,50,15,4,7,ink);rect(g,49,15,6,2,'#56656a');
    rect(g,58,18,6,3,'#4a5b5d');
    // Handrails follow the two open platforms.
    [[4,33,4,42],[4,32,13,32],[12,32,12,42],
      [75,32,82,32],[81,33,81,42]].forEach(p=>line(g,...p,'#e2ceab'));
    rect(g,72,23,6,5,'#594a43');rect(g,73,24,5,3,'#ffc690');rect(g,75,24,3,2,'#ffe4b1');
    rect(g,8,29,3,3,'#f2b491');
    rect(g,5,39,7,2,'#405151');rect(g,78,40,6,1,'#70817b');
    return sprite;
  }

  function stockAt(scale) {
    if (!rollingStock) rollingStock={byScale:new Map(),engine:makeEngine()};
    if (!rollingStock.byScale.has(scale)) {
      rollingStock.byScale.set(scale,palette.map((_,id)=>makeCar(id,scale)));
    }
    return rollingStock.byScale.get(scale);
  }

  function selectedRail(g, row) {
    if (row<0 || row>2) return;
    for (let x=298;x<739;x++) {
      const y=Math.round(routeY(x,row));
      rect(g,x,y-3,1,12,'#ab734125');
      rect(g,x,y+5,1,2,'#eab27a');
      rect(g,x,y-2,1,1,'#e7be92');
    }
    rect(g,296,294,8,7,'#3c4d4b');rect(g,297,295,6,3,'#e8a76b');
    rect(g,298,295,4,2,'#ffe5ab');
  }

  function positions(state) {
    const cars=[];
    (state.sidings || []).forEach((siding,row)=>{
      siding.forEach((id,i)=>{
        cars.push({ id, x:backCarX[row]-(siding.length-1-i)*spacing, row });
      });
    });
    (state.head || []).forEach((id,i)=>{
      cars.push({ id, x:headCarX+(state.head.length-1-i)*spacing, row:-1 });
    });
    return cars;
  }

  function smooth(t) { return t*t*(3-2*t); }

  function movingStock(state) {
    const current=positions(state), prev=state.previous, progress=state.progress;
    const still={cars:current,engineOffset:0,active:1};
    if (!prev || !Number.isFinite(progress) || progress>=1 || !prev.head || !state.head) return still;
    const before=positions(prev), pulling=state.head.length>prev.head.length;
    const across=before.map(car=>[car,current.find(c=>c.id===car.id)]).find(([a,b])=>
      b && (a.row<0)!==(b.row<0));
    if (!across) return still;
    const [from,to]=across, row=pulling?from.row:to.row;
    const travel=Math.abs(to.x-from.x), p=Math.max(0,progress);
    // Run the engine up to the coupling, then draw back with its new consist.
    // The right-anchored siding positions keep all uncoupled wagons stationary.
    const outward=p<.5, offset=travel*smooth(outward?2*p:2*(1-p));
    const consist=outward?before:current;
    return {
      cars:consist.map(c=>c.row<0?{...c,x:c.x+offset,route:row}:c),
      engineOffset:offset, active:row
    };
  }

  function drawOnRails(g,sprite,x,row,baseline,angleWidth) {
    const cx=x+sprite.width/2, half=angleWidth/2;
    const sy=routeY(cx,row);
    const slope=(routeY(cx+half,row)-routeY(cx-half,row))/angleWidth;
    if (Math.abs(slope)<.005) {
      g.drawImage(sprite,Math.round(x),Math.round(sy-baseline));
      return;
    }
    g.save();
    g.translate(Math.round(cx),Math.round(sy));
    g.rotate(Math.atan(slope));
    g.drawImage(sprite,-Math.round(sprite.width/2),-baseline);
    g.restore();
  }

  function shadowUnder(g,x,row,width) {
    const mid=routeY(x+width/2,row);
    rect(g,x+2,mid+3,width-4,3,'#20363d50');
    rect(g,x+8,mid+6,width-10,1,'#263e4340');
  }

  function headlight(g,x,row) {
    const y=routeY(x+44,row), slope=(routeY(x+72,row)-routeY(x+17,row))/55;
    g.save();
    g.translate(Math.round(x+44), Math.round(y));g.rotate(Math.atan(slope));
    poly(g,[[32,-32],[103,-37],[103,-22],[32,-29]],'#f4bc7e13');
    poly(g,[[32,-32],[83,-34],[83,-25],[32,-29]],'#ffc38b19');
    poly(g,[[32,-32],[58,-33],[58,-27],[32,-29]],'#ffbd843c');
    g.restore();
  }

  function markedCars(state) {
    const ids=new Set(), row=state.selected, amount=state.quantity || 1;
    const siding=state.sidings[row], head=state.head;
    if (!siding || !head) return ids;
    if (siding.length>=amount && head.length+amount<=3) {
      siding.slice(0,amount).forEach(id=>ids.add(id));
    }
    if (head.length>=amount && siding.length+amount<=(row===0?5:3)) {
      head.slice(0,amount).forEach(id=>ids.add(id));
    }
    return ids;
  }

  function couplingMarks(g,car,scale) {
    const x=car.x+3, railY=routeY(x+26,car.row), roof=[5,2,4,3,7,3][car.id];
    const y=railY-37+roof-6, h=scale>=4?6:4, w=scale>=4?11:8;
    const light=car.onHead?'#c5ece5':'#ffd196';
    for (const dx of [0,51-w]) {
      const leg=dx===0?x:x+49;
      rect(g,x+dx-1,y-1,w+2,4,'#334d50');
      rect(g,leg-1,y-1,4,h+3,'#334d50');
      rect(g,x+dx,y,w,2,light);rect(g,leg,y,2,h+1,light);
    }
  }

  function overheadNumber(g,car,scale) {
    const center=car.x+29, half=car.angleWidth/2;
    const angle=Math.atan((routeY(center+half,car.row)-routeY(center-half,car.row))/car.angleWidth);
    const roofHeight=37-[5,2,4,3,7,3][car.id];
    const cx=Math.round(center+Math.sin(angle)*roofHeight);
    const railY=Math.round(routeY(center,car.row));
    const roofY=railY-Math.round(Math.cos(angle)*roofHeight);
    const bottom=railY-36, width=7*scale+5, height=5*scale+3;
    const x=cx-Math.floor(width/2), y=bottom-height;
    // Keep the tag level as the wagon rotates on the fan of points.
    rect(g,cx-1,bottom,3,Math.max(1,roofY-bottom),'#29424a');
    rect(g,cx,bottom,1,Math.max(1,roofY-bottom),'#c4bda0');
    rect(g,x,y,width,height,'#21383f');
    rect(g,x+1,y,width-2,1,'#a5a58e');
    number(g,car.id+1,x+3,y+2,scale,cream);
    return {x,y,width,height,row:car.onHead?-1:car.row};
  }

  function draw(canvas, state) {
    if (!canvas || !state) return;
    if (canvas.width!==W) canvas.width=W;
    if (canvas.height!==H) canvas.height=H;
    if (!background) background=makeBackground();
    const displayed=canvas.clientWidth || W;
    const scale=Math.min(5,Math.max(2,Math.ceil(9*W/(5*displayed))));
    const overhead=scale>=4;
    const sprites=stockAt(overhead?2:scale);
    const g=canvas.getContext('2d');
    g.imageSmoothingEnabled=false;
    g.drawImage(background,0,0);
    const inMotion=state.previous && Number.isFinite(state.progress) && state.progress<1;
    const selected=state.done || inMotion || !Number.isInteger(state.selected)?-1:state.selected;
    selectedRail(g,selected);
    for(let row=0;row<3;row++) buffer(g,row,selected,scale);
    const marked=selected>=0?markedCars(state):new Set();
    const items=movingStock(state), ex=engineX+items.engineOffset;
    const cars=items.cars.map(c=>{
      const row=c.row<0?(c.route??1):c.row;
      return {id:c.id,sprite:sprites[c.id],x:c.x,row,onHead:c.row<0,baseline:37,angleWidth:38};
    });
    cars.push({sprite:rollingStock.engine,x:ex,row:items.active,baseline:55,angleWidth:65,engine:true});
    cars.forEach(c=>shadowUnder(g,c.x,c.row,c.sprite.width));
    cars.sort((a,b)=>routeY(a.x+a.sprite.width/2,a.row)-routeY(b.x+b.sprite.width/2,b.row));
    const labels=[];
    for (const c of cars) {
      if (c.engine) headlight(g,c.x,c.row);
      drawOnRails(g,c.sprite,c.x,c.row,c.baseline,c.angleWidth);
      if (marked.has(c.id)) couplingMarks(g,c,scale);
      if (overhead && !c.engine) labels.push(overheadNumber(g,c,scale));
    }
    labelHits.set(canvas,labels);
    lastLabels=labels;
  }

  // Input is normalized to the canvas content box. Accept wagons, rails and
  // numbered buffer boards; scenery and the common headshunt return -1.
  // Pass canvas when more than one yard is displayed. Otherwise the last scene
  // supplies its label rectangles; ticket icons never change these hit targets.
  function hitTrack(x,y,canvas) {
    if (!Number.isFinite(x) || !Number.isFinite(y) || x<0 || x>1 || y<0 || y>1) return -1;
    const labels=canvas?(labelHits.get(canvas)||[]):lastLabels, px=x*W, py=y*H;
    for (let i=labels.length-1;i>=0;i--) {
      const label=labels[i];
      if (px>=label.x && px<label.x+label.width && py>=label.y && py<label.y+label.height) {
        return label.row;
      }
    }
    if (x<.41) return -1;
    let hit=-1, closest=Infinity;
    for(let row=0;row<3;row++) {
      const railY=routeY(px,row);
      if (py<railY-47 || py>railY+15) continue;
      const distance=Math.abs(py-railY+13);
      if(distance<closest) { closest=distance;hit=row; }
    }
    return hit;
  }

  function drawCarIcon(canvas,id) {
    if (!canvas || !Number.isInteger(id) || !palette[id]) return;
    const sprites=stockAt(2);
    canvas.width=58;canvas.height=40;
    const g=canvas.getContext('2d');
    g.imageSmoothingEnabled=false;
    g.drawImage(sprites[id],0,0);
  }

  window.YardArt={draw,drawCarIcon,hitTrack,palette};
})();

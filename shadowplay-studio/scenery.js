/* Self-contained, scalable scenery for the three acts. */
(() => {
  "use strict";

  const palettes = {
    borrow: {
      middle: "#ffeac0", honey: "#f3cd8e", edge: "#d59c60",
      bottom: "#e0b17b", distant: "#a77b53", rock: "#986641",
      ink: "#674a34", pine: "#604934", air: "#fff0ce"
    },
    gale: {
      middle: "#ffe7af", honey: "#edc180", edge: "#c68a52",
      bottom: "#cba16e", distant: "#947455", rock: "#896443",
      ink: "#614832", pine: "#554933", air: "#fff0cd"
    },
    farewell: {
      middle: "#ffedc2", honey: "#f5c68c", edge: "#cd8c67",
      bottom: "#d6a279", distant: "#b07e68", rock: "#9d6d54",
      ink: "#75513e", pine: "#655039", air: "#fff2d5"
    }
  };

  const token = "__scenery__";
  const ref = name => 'url(#' + token + name + ')';
  const id = name => token + name;
  const path = (d, attributes = "") => '<path d="' + d + '" ' + attributes + '/>';
  const fmt = number => Number(number.toFixed(2));
  const point = (x, y) => fmt(x) + " " + fmt(y);
  const cache = new Map();
  let sequence = 0;

  function seeded(seed) {
    let state = seed >>> 0;
    return () => {
      state = (Math.imul(1664525, state) + 1013904223) >>> 0;
      return state / 4294967296;
    };
  }

  // A short dash and occasional warmer fiber give the screen a rough paper surface.
  function paper() {
    const random = seeded(73845);
    const dark = [], light = [];
    for (let i = 0; i < 165; i++) {
      const x = random() * 90, y = random() * 73;
      const run = .4 + random() * 2.2, slope = random() * 1.2 - .6;
      (i % 3 ? dark : light).push("M" + point(x, y) + "l" + point(run, slope));
    }
    return '<pattern id="' + id("paper") + '" width="90" height="73" patternUnits="userSpaceOnUse">' +
      path(dark.join(""), 'stroke="#814d2a" stroke-opacity=".085" stroke-width=".66" stroke-linecap="round"') +
      path(light.join(""), 'stroke="#fff8df" stroke-opacity=".26" stroke-width=".65" stroke-linecap="round"') + '</pattern>';
  }

  function definitions(p) {
    return '<defs>' +
      '<radialGradient id="' + id("glow") + '" cx=".53" cy=".46" r=".76" gradientTransform="translate(0 .045) scale(1 .92)">' +
      '<stop stop-color="' + p.middle + '"/><stop offset=".47" stop-color="' + p.honey + '"/><stop offset="1" stop-color="' + p.edge + '"/></radialGradient>' +
      '<linearGradient id="' + id("veil") + '" x2="0" y2="1"><stop stop-color="#fff3ce" stop-opacity=".02"/><stop offset=".58" stop-color="#fff0ca" stop-opacity=".12"/><stop offset="1" stop-color="' + p.bottom + '" stop-opacity=".5"/></linearGradient>' +
      '<linearGradient id="' + id("stone") + '" x1="0" y1="0" x2=".32" y2="1"><stop stop-color="' + p.rock + '" stop-opacity=".43"/><stop offset=".72" stop-color="' + p.rock + '" stop-opacity=".24"/><stop offset="1" stop-color="' + p.rock + '" stop-opacity=".09"/></linearGradient>' +
      '<linearGradient id="' + id("ground") + '" x2="0" y2="1"><stop stop-color="#95663f" stop-opacity=".05"/><stop offset="1" stop-color="#765037" stop-opacity=".32"/></linearGradient>' +
      '<linearGradient id="' + id("carving") + '" x2=".5" y2="1"><stop stop-color="#4a251f"/><stop offset=".4" stop-color="#683129"/><stop offset="1" stop-color="#85442e"/></linearGradient>' +
      '<radialGradient id="' + id("haze") + '"><stop stop-color="' + p.air + '" stop-opacity=".68"/><stop offset=".56" stop-color="' + p.air + '" stop-opacity=".46"/><stop offset="1" stop-color="' + p.air + '" stop-opacity="0"/></radialGradient>' +
      '<clipPath id="' + id("screen") + '"><rect width="1000" height="490"/></clipPath>' + paper() + '</defs>';
  }

  // Interrupt long slopes with fine ledges. The outline and its wash share the same edge.
  function ridge(points, seed, rough) {
    const random = seeded(seed);
    let d = "M" + point(...points[0]);
    for (let i = 1; i < points.length; i++) {
      const [x0, y0] = points[i - 1], [x, y] = points[i];
      const distance = Math.hypot(x - x0, y - y0);
      const steps = Math.max(1, Math.floor(distance / 6));
      for (let j = 1; j <= steps; j++) {
        const t = j / steps;
        const off = j === steps ? 0 : (random() - .5) * rough;
        d += "L" + point(x0 + (x - x0) * t - (y - y0) / distance * off, y0 + (y - y0) * t + (x - x0) / distance * off);
      }
    }
    return d;
  }

  function distanceLayer(points, p, seed, opacity) {
    const d = ridge(points, seed, 3.2);
    return path(d + 'V492H-8Z', 'fill="' + p.distant + '" fill-opacity="' + opacity + '"') +
      path(d, 'fill="none" stroke="' + p.distant + '" stroke-opacity="' + (opacity + .085) + '" stroke-width="1.1"');
  }

  // Hand-placed rock faces follow the mountain shape. Their broken strokes show the grain.
  function rocks(coords, faces, name, p, width, seed) {
    const silhouette = ridge(coords, seed, 4.1);
    const closed = silhouette + "q27 5 52 21t71 44q44 25 84 40H-50Z";
    let marks = "";
    faces.forEach((face, idx) => {
      const center = ridge(face, seed + idx, 2.6);
      marks += path(center, 'stroke-width="1.35" opacity=".56"');
      const random = seeded(seed + idx * 298);
      const fibers = [];
      for (let i = 0; i < face.length - 1; i++) {
        const [x0, y0] = face[i], [x1, y1] = face[i + 1];
        const dx = x1 - x0, dy = y1 - y0;
        const n = Math.max(3, Math.round(Math.hypot(dx, dy) / 3.5));
        for (let j = 0; j < n; j++) {
          const t = (j + .15 + random() * .7) / n;
          const x = x0 + dx * t + random() * 2, y = y0 + dy * t;
          const h = (4 + random() * 20) * width;
          const bend = (1 + random() * 5) * width;
          fibers.push('M' + point(x, y) + 'q' + point(-bend, h * .52) + ' ' + point(-bend * 1.8, h));
        }
      }
      marks += path(fibers.join(''), 'stroke-width=".77" opacity=".54"');
    });
    return '<defs><clipPath id="' + id(name) + '">' + path(closed) + '</clipPath></defs>' +
      path(closed, 'fill="' + ref("stone") + '"') +
      path(silhouette, 'stroke="' + p.ink + '" fill="none" stroke-width="1.7" opacity=".64" stroke-linejoin="round"') +
      '<g clip-path="' + ref(name) + '" fill="none" stroke="' + p.ink + '" stroke-linecap="round" stroke-linejoin="round">' + marks + '</g>';
  }

  const cliff = [[-36,225],[-10,217],[5,198],[12,202],[22,185],[28,176],[34,177],[38,185],[48,178],[55,181],[62,211],[72,223],[77,218],[89,242],[95,247],[103,235],[110,239],[118,268],[127,278],[134,292],[144,292],[155,310],[158,326],[170,330],[180,351],[183,343],[194,349],[205,365],[219,373],[233,388],[248,393],[265,406],[286,409],[305,418],[323,420]];
  const cliffFaces = [
    [[35,177],[36,195],[30,205],[27,219],[21,228]],
    [[52,182],[48,194],[47,204],[39,215],[40,224],[32,239]],
    [[55,190],[59,215],[57,224],[64,231],[58,246],[61,256],[54,274]],
    [[76,220],[73,241],[78,254],[72,266],[70,278],[60,293]],
    [[91,245],[85,256],[87,267],[79,289],[79,305]],
    [[104,236],[103,258],[96,271],[98,283],[93,294],[88,304]],
    [[113,254],[116,275],[110,285],[111,297],[102,314],[97,322]],
    [[135,294],[130,300],[129,310],[118,324],[119,333],[112,339]],
    [[145,296],[148,318],[146,332],[137,347]],
    [[160,326],[157,338],[158,345],[149,360]],
    [[184,346],[183,356],[175,366],[173,374]],
    [[200,361],[201,368],[197,381],[191,390]],
    [[217,373],[211,383],[212,389],[204,399]],
    [[243,392],[242,400],[230,408]]
  ];

  const shoulder = [[-28,275],[5,260],[17,264],[23,254],[28,255],[35,242],[45,239],[52,244],[61,242],[65,255],[80,266],[85,281],[95,284],[103,300],[115,306],[121,318],[131,317],[142,328],[146,344],[155,346],[166,359],[178,359],[193,374],[211,382],[231,400],[243,400],[260,411],[286,420]];
  const shoulderFaces = [
    [[46,240],[47,252],[40,264],[39,278],[30,294]],
    [[60,244],[60,259],[56,269],[58,276],[46,294]],
    [[81,267],[78,278],[78,288],[65,307],[60,320]],
    [[94,284],[94,298],[83,314],[82,324],[74,338]],
    [[116,309],[115,321],[109,327],[101,341]],
    [[133,320],[131,333],[135,340],[127,350],[121,360]],
    [[145,346],[144,356],[135,368]],
    [[164,357],[161,367],[151,379]],
    [[193,375],[188,386],[179,395]],
    [[226,396],[219,405],[213,410]]
  ];

  function pineNeedles(x, y, width, seed) {
    // The clusters form the flat, lifted fans of a windswept Chinese pine.
    const rand = seeded(seed);
    let lines = '', twigs = '';
    for (let i = 0; i < 8; i++) {
      const t = i / 7, spread = (t - .5) * width;
      const rootX = x + spread * .9, rootY = y - 4 * Math.sin(Math.PI * t) + rand() * 2;
      const startX = x + spread * .55;
      twigs += 'M' + point(x, y + width * .11) + 'Q' + point(startX, rootY + 4.5) + ' ' + point(rootX, rootY);
      twigs += 'M' + point(rootX-2.2,rootY+.1) + 'q1-2.1 2.4-2q1.2-1.9 2.5-.5q2.1-.4 2.1 2q-2 1.3-7 .5Z';
      const n = 12;
      for (let j = 0; j < n; j++) {
        const a = (-168 + j * 151 / (n - 1) + rand() * 8) * Math.PI / 180;
        const r = width * (.09 + rand() * .12) * (.68 + .32 * Math.sin(t * Math.PI));
        const tipX = rootX + Math.cos(a) * r, tipY = rootY + Math.sin(a) * r;
        lines += 'M' + point(rootX, rootY) + 'Q' + point((rootX + tipX) / 2 - .4, (rootY + tipY) / 2 - 1.4) + ' ' + point(tipX, tipY);
      }
    }
    return path(twigs, 'stroke-width="1.06"') + path(lines, 'stroke-width=".8"');
  }

  function pine(p, seed) {
    const boughs = [
      [-1,207,65],[22,201,47],[45,211,44],[72,192,37],[84,187,38],
      [59,172,37],[75,167,34],[112,152,42],[130,147,42],
      [150,155,38],[175,142,41],[191,138,29],[104,181,36],[127,177,41],
      [193,157,34],[221,155,31],[16,154,40],[36,149,33]
    ];
    const branches =
      'M-5 311C15 304 38 289 46 270C50 258 46 246 51 236C59 223 75 221 85 211C99 196 108 187 129 182C142 178 156 179 169 169C150 177 145 174 129 177C106 180 91 191 80 203C66 215 49 215 43 228C36 243 41 258 32 269C24 280 13 285-5 290Z ' +
      'M70 221C75 209 78 196 77 188C75 177 70 172 62 167C72 169 79 175 81 185L82 197C88 183 102 175 110 164C117 154 121 151 126 147C120 154 121 160 115 167C108 179 94 186 88 201L83 213Z ' +
      'M103 183Q122 164 149 163Q162 163 170 153Q179 145 191 140Q175 149 174 155Q164 166 149 167Q123 168 113 182Z ' +
      'M155 163Q162 150 159 146Q165 151 162 159Q168 160 175 153Q181 151 190 152Q180 155 173 159L164 165Z ' +
      'M166 169Q181 157 193 159Q206 161 221 154Q211 163 197 163Q184 161 172 170Z ' +
      'M-9 226Q7 214 22 215Q38 218 57 209Q43 222 25 222Q11 220-6 234Z ' +
      'M12 218Q26 205 21 193Q30 202 24 214Q35 214 44 207Q40 217 27 219Z ' +
      'M48 235Q56 217 65 204Q71 195 72 189Q74 200 68 211L58 230Z ' +
      'M-3 173Q11 167 15 159Q22 151 37 150Q23 156 19 162Q11 175-3 177Z';
    return '<g fill="' + p.pine + '" opacity=".92">' + path(branches) +
      '<g fill="none" stroke="' + p.pine + '" stroke-linecap="round">' +
      boughs.map(([x,y,w],i) => pineNeedles(x,y,w,seed + i)).join('') + '</g>' +
      path('M-3 303Q28 290 39 269Q44 259 44 248M48 235Q53 225 64 221M88 202Q98 186 111 184', 'fill="none" stroke="' + p.honey + '" opacity=".68" stroke-width="1.3"') + '</g>';
  }

  const farBorrow = [[-8,327],[48,285],[73,292],[109,251],[124,246],[139,225],[154,228],[163,239],[178,235],[201,262],[220,268],[237,259],[260,276],[270,274],[297,298],[318,304],[338,329],[364,334],[404,348],[444,345],[466,332],[481,336],[499,319],[518,323],[543,306],[556,309],[581,284],[593,287],[613,268],[625,269],[641,253],[652,257],[665,246],[681,252],[695,273],[709,267],[732,291],[751,302],[777,295],[799,304],[835,285],[849,286],[867,259],[879,260],[897,246],[916,250],[938,270],[962,260],[988,274],[1010,266]];
  const nearBorrow = [[-8,361],[32,338],[69,343],[112,328],[154,340],[185,324],[206,319],[223,308],[240,312],[264,328],[289,337],[305,335],[330,349],[361,357],[389,348],[404,350],[426,336],[441,335],[459,320],[471,324],[502,354],[518,353],[555,367],[577,357],[596,359],[618,339],[632,341],[646,322],[662,325],[685,343],[717,352],[740,342],[750,345],[767,331],[779,332],[793,310],[810,312],[823,294],[841,299],[860,282],[872,266],[884,269],[901,252],[917,264],[926,261],[945,281],[969,286],[992,272],[1010,278]];
  const lowerRight = [[-35,348],[-6,320],[15,309],[37,273],[49,273],[62,259],[71,261],[81,249],[87,256],[91,272],[105,276],[115,294],[128,297],[139,310],[145,309],[166,334],[182,344],[198,348],[216,367],[231,371],[254,386],[271,389],[291,404],[311,410],[333,416]];
  const rightFaces = [
    [[80,251],[78,265],[70,275],[69,283],[56,301]],
    [[86,257],[86,278],[82,286],[76,301],[68,312]],
    [[104,277],[101,287],[102,294],[90,311],[84,326]],
    [[127,297],[121,305],[122,317],[112,329],[108,341]],
    [[145,311],[144,325],[134,339],[133,350]],
    [[164,333],[161,346],[149,364]],
    [[193,349],[188,360],[190,365],[180,377]],
    [[225,370],[223,380],[215,389]],[[251,386],[246,398]]
  ];

  function haze(y, width, height, x) {
    return '<ellipse cx="' + (x + width / 2) + '" cy="' + y + '" rx="' + width / 2 + '" ry="' + height + '" fill="' + ref("haze") + '"/>';
  }

  // Outlined cloud scrolls from traditional painted theatre scenery.
  function cloud(x,y,scale,ink,opacity,mirror = false) {
    const outer = 'M0 13C14 12 26 14 40 10C30 12 25 11 20 8C14 3 24-2 35 0C33-7 45-11 53-6C54-17 70-17 75-7C85-10 95-6 95 0C107-1 116 4 112 8C110 13 101 12 91 11C111 18 126 12 142 13';
    const inner = 'M20 8Q26 3 38 5C39-5 48-6 55-1C57-9 66-11 71-5C73-1 69 2 65 2C67 5 73 5 78 1C86-3 93 0 92 4C100 2 110 5 105 7M39 11Q58 6 69 8Q80 10 88 7';
    return '<g transform="translate(' + point(x,y) + ') scale(' + (mirror ? -scale : scale) + ' ' + scale + ')" fill="none" stroke="' + ink + '" opacity="' + opacity + '" stroke-linecap="round" stroke-linejoin="round">' +
      path(outer, 'stroke-width="1.25"') + path(inner, 'stroke-width=".92"') + '</g>';
  }

  function foothills(p) {
    const lines = [
      'M-6 404Q50 376 99 393T211 411Q246 409 277 418T351 424',
      'M-8 413Q44 390 91 397Q119 401 139 408M171 412Q214 422 249 417',
      'M662 419Q743 416 796 393T903 371Q952 372 1005 357',
      'M765 408Q820 390 858 389T943 376M947 370Q978 369 1005 361',
      'M823 401Q859 390 913 387Q957 383 987 371'
    ];
    const silhouette = 'M-8 405Q63 377 119 399T241 415Q298 422 340 424Q447 429 548 426Q636 427 702 417Q757 416 798 397Q859 368 904 371Q953 373 1008 354V490H-8Z';
    let striae = '';
    const random = seeded(142);
    for (let i=0; i<83; i++) {
      const x = 724 + random()*280, y=416-(x-724)*.17 + random()*5;
      const length = 1.5+random()*7;
      striae += 'M'+point(x,y)+'l'+point(length,-length*(.25+random()*.3));
    }
    return path(silhouette,'fill="' + p.rock + '" opacity=".14"') +
      '<g fill="none" stroke="' + p.ink + '" stroke-width="1.05" opacity=".42">' + lines.map(d => path(d)).join('') + path(striae,'stroke-width=".84"')+'</g>';
  }

  function shore(p) {
    const low = 'M-3 439C60 433 104 435 151 440S236 451 296 449C249 455 211 455 199 458C222 459 251 462 263 464C211 464 160 456 123 454C79 451 45 451-4 457Z';
    return '<g fill="none" stroke="' + p.ink + '" stroke-width="1.02" opacity=".37" stroke-linecap="round">' +
      path('M-5 427Q50 423 85 426T159 433Q214 435 225 440Q205 440 183 439M-4 432Q49 427 77 429M106 431l25 3M147 436l17 1M226 450Q258 454 289 450M253 459q30 3 57 1M741 445q27-3 53-3M760 447q19-1 30-1M866 433q45-4 77-4M928 424q37-1 66-8M347 468q22 2 48 0M415 455l21-1') + '</g>' +
      path(low, 'fill="' + p.ink + '" opacity=".12"') +
      path('M0 451Q87 439 168 453Q221 465 259 466Q195 467 147 461Q97 457 67 462Q29 468 0 466Z', 'fill="' + p.ink + '" opacity=".17"');
  }

  function ferry(p) {
    return '<g transform="translate(174 419)" fill="' + p.ink + '" opacity=".77">' +
      path('M-4 13Q9 20 32 18Q55 18 70 11C66 17 55 21 44 23H17Q3 21-4 13Z') +
      path('M17 16Q21 1 31 1Q40 1 45 15L42 16Q38 3 31 3Q23 4 20 16Z') +
      path('M22 16Q25 5 30 4Q36 3 42 15Q32 15 22 16Z','opacity=".57"') +
      path('M52 7q-3-2-2-4q1-2 3-1q2 2 0 4l5 4l3 1l-1 2l-5-2l-1 5h-4l2-8Z') +
      path('M58 9l14 18M-5 26q21 3 34 1M36 26l19-1','fill="none" stroke="' + p.ink + '" stroke-width="1.15" stroke-linecap="round"')+'</g>';
  }

  function reeds(p) {
    const random = seeded(74018);
    let stems = '', leaves = '', tassels = '';
    for (let i=0; i<34; i++) {
      const root = 978 + (random()-.5)*94;
      const bottom = 469 + (random()-.5)*8;
      const h = 10 + random()*43;
      const lean = -4 - random()*18;
      const topX = root + lean, topY = bottom-h;
      stems += 'M'+point(root,bottom)+'Q'+point(root+lean*.17,bottom-h*.58)+' '+point(topX,topY);
      const direction = i%3 ? -1 : 1, length = 4+random()*10;
      const x = root+lean*.3, y = bottom-h*.42;
      leaves += 'M'+point(x,y)+'q'+point(direction*length*.3,-length*.96)+' '+point(direction*length,-length*1.2)+'q'+point(-direction*length*.3,length*.94)+' '+point(-direction*length,length*1.2)+'Z';
      if(i%5===0) {
        tassels += 'M'+point(topX,topY)+'q-4-4.2-7.5-4.3q1.4 4.3 7.5 4.3Z';
      }
    }
    return '<g opacity=".69" fill="'+p.pine+'">' +
      path(stems,'fill="none" stroke="'+p.pine+'" stroke-width=".93" stroke-linecap="round"') +
      path(leaves+tassels) +
      path('M923 468q20-3 37-1q19-4 40-3v4q-28 5-58 2Z', 'opacity=".56"')+'</g>';
  }

  function breeze(p) {
    const gusts = [
      'M17 109C100 125 167 103 195 78C216 60 241 59 235 71C232 78 219 80 218 74C216 66 236 57 254 60',
      'M63 119C148 121 180 103 210 87C229 77 244 79 263 74',
      'M649 116C730 149 785 143 830 123C864 107 892 104 903 112C912 121 891 131 887 122C885 118 891 114 898 115',
      'M737 151C796 162 843 142 875 134C909 126 927 132 941 144',
      'M844 197C881 202 916 207 945 193S983 174 1003 180'
    ];
    return '<g fill="none" stroke="' + p.ink + '" opacity=".38" stroke-width="1.15" stroke-linecap="round">' +
      gusts.map(d=>path(d)).join('') + '</g>' +
      '<g fill="' + p.ink + '" opacity=".6">' + path('M189 119q12-8 18-6q-5 5-18 6M225 104q8-8 13-8q-1 5-13 8M786 171q12-1 17 4q-10 1-17-4M815 164q8 1 12 5q-9 0-12-5M901 162q11-5 15-3q-6 5-15 3') + '</g>';
  }

  function birds(p) {
    return '<g fill="' + p.ink + '" opacity=".67">' +
      path('M586 141q8-4 17 1q6-10 18-10q-11 3-17 13q-10-5-18-4M626 124q8-2 12 2q5-6 12-5q-8 2-11 8q-6-4-13-5M555 145q5-1 11 1q4-6 10-5q-6 2-9 8q-6-3-12-4') + '</g>';
  }

  function landscape(scene,p) {
    const gale = scene === 'gale', farewell = scene === 'farewell';
    const far = farBorrow.map(([x,y])=>[x,y + (gale ? 12*Math.sin(x*.012)-9 : farewell ? 13*Math.sin(x*.015)+14 : 0)]);
    const near = nearBorrow.map(([x,y])=>[x,y + (gale ? -11*Math.cos(x*.012)+5 : farewell ? 10*Math.cos(x*.014)+7 : 0)]);
    const leftTransform = gale ? 'translate(-28 21) scale(1.08 .95)' : farewell ? 'translate(-20 51) scale(.96 .89)' : 'translate(-5 16) scale(.95 .98)';
    const pineTransform = gale ? 'translate(-34 5) skewX(-4) scale(1.14 1.02)' : farewell ? 'translate(1019 59) scale(-.86 .88)' : 'translate(-10 1)';
    const sky = farewell ? '<circle cx="790" cy="142" r="35" fill="#d97d49" opacity=".37"/>' + birds(p) : '';
    const clouds = cloud(750,88,1.03,p.ink,.36) + cloud(913,170,.62,p.ink,.3) + cloud(151,92,.56,p.ink,.25) + (!gale ? cloud(493,165,.57,p.ink,.20,true) : '');
    return sky + clouds + (gale ? breeze(p) : '') +
      distanceLayer(far,p,313, .10) + haze(318,950,38,20) + distanceLayer(near,p,114, .12) +
      haze(348,945,23,12) +
      '<g transform="translate(1014 68) scale(-.85 .83)" opacity=".65">' + rocks(lowerRight,rightFaces,"rightcliff",p,.85,73) + '</g>' +
      '<g transform="' + leftTransform + '">' + rocks(cliff,cliffFaces,"cliff",p,1.28,325) +
        '<g transform="translate(-7 23)">' + rocks(shoulder,shoulderFaces,"shoulder",p,1.3,445) + '</g></g>' +
      haze(400,820,20,171) + foothills(p) + '<g transform="' + pineTransform + '">' + pine(p,122) + '</g>' +
      '<rect y="424" width="1000" height="68" fill="' + ref("ground") + '"/>' + shore(p) + reeds(p) + (farewell ? ferry(p) : '');
  }

  function corner() {
    const silhouette = 'M0 0H177V5H160L155 13H145L143 20Q139 29 127 29H120Q121 36 113 41Q107 45 99 42L91 49Q92 58 83 62Q77 65 73 63L62 74Q65 83 58 90Q52 94 45 93L34 104Q37 112 29 119Q23 124 15 122L13 137H6L5 151H0Z';
    const line = 'M4 138V116H16Q28 119 30 108Q29 103 25 102M34 98l10-11q10 4 15-5q2-6-3-9M64 66l9-9q9 6 15-2q3-6-1-10M96 40l4-4q11 4 16-4q2-5-2-8M122 24q14 4 18-8l1-3h9l3-7h19';
    const flourishes = [
      'M12 97V79Q12 67 22 65Q31 63 33 70Q34 76 29 77Q24 78 24 74Q24 70 28 71',
      'M17 96Q20 87 26 84Q40 80 38 69Q36 61 30 59Q23 57 19 60Q15 62 15 67',
      'M36 55Q37 45 47 43Q57 42 59 48Q61 54 56 58Q49 62 45 57Q42 53 47 50Q52 48 52 52Q52 55 49 55',
      'M37 64Q44 65 50 65Q60 63 65 53Q68 48 66 43',
      'M61 37Q62 29 72 27Q81 26 84 33Q86 39 80 42Q73 45 70 40Q69 36 73 34Q77 33 78 36',
      'M85 34Q96 32 99 24Q97 18 90 20Q86 21 87 25Q88 28 92 27',
      'M103 23Q113 22 113 16Q112 11 107 12Q102 14 106 18',
      'M6 107Q11 100 16 101Q22 101 22 107Q20 112 16 111Q13 110 14 107'
    ];
    return path(silhouette, 'fill="' + ref("carving") + '"') +
      '<g fill="none" stroke="#d6965d" stroke-linecap="round" stroke-linejoin="round">' +
      path(line, 'stroke-width="1.1" opacity=".9"') + flourishes.map(d=>path(d,'stroke-width="2.6"')).join('') +
      path('M8 50V9H65M15 45V16H46M20 40V21H36M23 34V25H30', 'stroke-width="1.25" opacity=".72"') +
      '</g><g fill="#eba969">' + path('M17 53q2-9 8-12q-1 7-8 12M28 45q3-11 11-14q-4 9-11 14M48 32q5-10 14-11q-4 7-14 11M68 21q7-6 16-5q-7 5-16 5') + '</g>';
  }

  function proscenium() {
    const c = corner();
    const frets = Array.from({length:32}, (_,i)=>'M' + (i*32) + ' 6h24v8H' + (i*32+9) + 'V9h11v2h-7m11-5h8').join('');
    let beads = '';
    for (let x=8; x<1000; x+=16) beads += '<circle cx="' + x + '" cy="20.6" r=".85"/>';
    return '<g>' + '<g transform="translate(0 11)">' + c + '</g><g transform="translate(1000 11) scale(-1 1)">' + c + '</g>' +
      '<rect width="1000" height="18" fill="#592c24"/><rect width="1000" height="2.5" fill="#41241f"/>' +
      path(frets, 'fill="none" stroke="#cc8954" stroke-width="1.3" stroke-linejoin="round"') +
      path('M0 3.9H1000M0 16.2H1000', 'stroke="#c8864f" stroke-width=".9"') +
      '<rect y="18" width="1000" height="4" fill="#783c2b"/><g fill="#e2a666">' + beads + '</g>' +
      path('M0 22.8H1000', 'stroke="#925637" stroke-width="1.4"') +
      '<rect y="481" width="1000" height="9" fill="#734530"/><rect y="484" width="1000" height="2.5" fill="#ad7749"/>' +
      path('M0 481h1000', 'stroke="#986240" stroke-width="1.1"') + '</g>';
  }

  function backdrop(sceneId = "borrow") {
    const scene = Object.hasOwn(palettes, sceneId) ? sceneId : "borrow";
    if (!cache.has(scene)) {
      const p = palettes[scene];
      const art = definitions(p) + '<g clip-path="' + ref("screen") + '"><rect width="1000" height="490" fill="' + ref("glow") + '"/>' +
        '<rect width="1000" height="490" fill="' + ref("veil") + '"/>' + landscape(scene,p) +
        '<rect width="1000" height="490" fill="' + ref("paper") + '"/>' + proscenium() + '</g>';
      cache.set(scene, art);
    }
    return cache.get(scene).replaceAll(token, "shadow-scenery-" + scene + "-" + (++sequence) + "-");
  }
  window.ShadowScenery = Object.freeze({backdrop});
})();

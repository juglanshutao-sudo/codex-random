(() => {
  'use strict';

  const ink = '#23343c';
  const paper = '#f5e9ce';
  const vermilion = '#b44f35';

  function path(d,fill,stroke='none',width=1) {
    return `<path d="${d}" fill="${fill}" stroke="${stroke}" stroke-width="${width}" stroke-linejoin="round" stroke-linecap="round"/>`;
  }
  function ellipse(x,y,rx,ry,fill) {
    return `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="${fill}"/>`;
  }
  function group(transform,content) {
    return `<g transform="${transform}">${content}</g>`;
  }

  // Tip, outer margin, and trailing edge are separately drawn for each form.
  const outlines = [
    'M4 -7 C25 -24 63 -39 91 -45 C111 -49 122 -43 124 -29 C129 -7 115 13 94 20 C71 28 43 22 8 10Z',
    'M4 -7 C27 -24 65 -42 95 -49 Q121 -54 139 -67 Q130 -37 122 -17 Q111 7 94 16 Q72 25 46 22 Q25 17 8 10Z',
    'M4 -7 C27 -26 63 -40 91 -47 Q118 -53 130 -49 Q125 -42 119 -36 Q124 -31 130 -31 Q124 -21 115 -19 Q120 -12 125 -12 Q119 -1 107 0 Q110 7 114 9 Q106 17 95 13 Q95 20 98 23 Q86 28 78 21 Q74 26 67 25 Q39 22 8 10Z'
  ];
  const edgeCuts = [
    'M13 -9 Q57 -36 94 -41 Q117 -45 119 -29 M119 -18 Q117 0 103 10 M100 12 Q83 22 63 19',
    'M13 -9 Q56 -36 94 -45 Q116 -50 132 -59 M129 -52 Q119 -20 108 -5 M102 3 Q87 15 67 17',
    'M13 -9 Q59 -38 94 -43 Q115 -48 124 -47 M119 -40 Q112 -35 116 -32 M118 -25 Q107 -19 112 -16 M114 -8 Q102 -1 105 3 M99 8 Q90 10 92 15 M81 18 Q74 22 67 20'
  ];
  const apicalCuts = [
    'M103 -38 Q118 -39 118 -26 Q112 -32 103 -34Z',
    'M105 -45 Q120 -49 130 -55 L123 -43 Q117 -45 105 -42Z',
    'M102 -40 Q113 -44 119 -43 L113 -36 Q109 -40 102 -37Z'
  ];

  function hindwing(longTail) {
    let art='';
    if (longTail) {
      art += path('M28 44 Q32 63 53 77 Q60 82 57 87 Q71 84 68 76 Q66 70 57 65 Q49 59 48 43Z',ink);
      art += path('M37 50 Q40 64 55 73 Q62 77 63 80 Q63 74 57 70 Q46 62 45 50Z',vermilion);
    } else {
      art += path('M27 44 Q29 55 42 62 Q47 65 48 69 Q52 62 48 56 L47 44Z',ink);
    }
    art += path('M4 6 Q35 3 65 15 Q89 24 93 38 Q91 48 81 48 Q77 56 67 54 Q60 62 52 58 Q46 64 37 60 Q24 62 17 48 Q9 33 4 6Z',ink);
    art += path('M12 18 Q46 18 80 35 Q84 37 86 39 Q66 41 52 51 Q38 59 29 54 Q21 45 19 35 Q27 45 34 47 Q40 49 48 44 Q63 35 72 34 Q42 24 12 18Z',vermilion);
    art += path('M16 21 Q32 29 40 44 M21 24 Q46 31 55 39 M25 25 Q54 28 68 35 M17 25 Q23 39 27 46','none',paper,.85);
    art += path('M27 52 Q37 58 46 55 M53 53 Q62 47 70 45 M75 43 Q82 40 87 40','none',paper,1);
    for(const [x,y,angle] of [[35,57,-4],[47,55,-22],[60,50,-30],[71,46,-24],[81,43,-15]]) {
      art+=group(`translate(${x} ${y}) rotate(${angle})`,ellipse(0,0,2.8,.85,paper));
    }
    return art;
  }

  function bands(number) {
    if (number===0) return '';
    const patterns = number===1 ? [
      'M35 -24 Q39 -9 59 21 Q52 21 47 19 Q30 -3 25 -20Z'
    ] : [
      'M27 -20 Q31 -5 48 18 L40 17 Q24 -4 20 -16Z',
      'M45 -29 Q50 -9 69 21 L61 21 Q44 -1 37 -25Z'
    ];
    return patterns.map(d => path(d,paper,ink,.7)).join('');
  }

  // The ring and its dark pupil both remain discernible at specimen-card size.
  function eyespot(x,y,r) {
    return group(`translate(${x} ${y}) rotate(-17)`,
      ellipse(0,0,r,r*.91,paper)+ellipse(0,0,r*.8,r*.72,vermilion)+
      ellipse(.2,.3,r*.42,r*.37,ink)+ellipse(-r*.12,-r*.16,r*.13,r*.10,paper));
  }

  const spotPositions = [
    [[83,-14,12]],
    [[73,-9,10.2],[95,-25,10.2]],
    [[71,-16,9.3],[93,-27,9.3],[93,-3,9.3]]
  ];

  function wing(specimen) {
    const form=specimen.lobes;
    let art=hindwing(specimen.tail===1)+path(outlines[form],ink);
    art+=path(edgeCuts[form],'none',paper,1.0)+path(apicalCuts[form],vermilion);
    art+=path('M9 -5 Q31 -13 61 -29 M12 0 Q41 -6 63 -17 M13 6 Q39 7 61 3 M18 10 Q47 17 72 16','none',paper,.87);
    // Small engraving cuts follow the direction of scales inside the wing.
    for(const [x,y,tilt,n] of [[13,-5,-18,8],[47,-19,-23,8],[55,-24,-20,7],[24,5,4,9],[72,10,-7,11],[97,-34,-19,7]]) {
      let marks='';
      for(let i=0;i<n;i++) marks+=`M${(i*1.45).toFixed(2)} ${(.38*Math.sin(i)).toFixed(2)} q1.6 -.2 3.2 -1.4 `;
      art+=group(`translate(${x} ${y}) rotate(${tilt})`,path(marks,'none',paper,.55));
    }
    art+=bands(specimen.band);
    for(const [x,y,r] of spotPositions[specimen.spots]) art+=eyespot(x,y,r);
    return art;
  }

  function body() {
    let art=path('M-7 -1 Q-13 4 -22 5 M7 -1 Q14 3 21 7 M-7 6 Q-15 16 -17 26 M7 6 Q15 16 18 26 M-4 14 Q-11 25 -10 35 M4 14 Q11 24 11 35','none',ink,1.5);
    art+=path('M-6 5 Q-9 22 -6 38 Q-4 48 0 53 Q5 48 7 35 Q9 21 6 5Z',ink,paper,.9);
    for(let i=0;i<6;i++) {
      const y=15+i*5, width=5.4-i*.62;
      art+=path(`M${-width} ${y} Q0 ${y+2.7} ${width} ${y-.4}`,'none',paper,1.1);
    }
    let antenna=path('M3 -14 Q14 -39 39 -61','none',ink,1.5);
    let barbs='';
    for(let i=1;i<22;i++) {
      const t=i/22, x=3+22*t+14*t*t, y=-14-50*t+3*t*t;
      const span=.9+6.8*Math.pow(Math.sin(Math.PI*t),.7);
      const f=n=>n.toFixed(2);
      barbs+=`M${f(x)} ${f(y)} q${f(-span*.70)} ${f(-span*.42)} ${f(-span*.96)} ${f(-span*1.25)} M${f(x)} ${f(y)} q${f(span*.83)} ${f(span*.1)} ${f(span*1.32)} ${f(-span*.56)} `;
    }
    antenna+=path(barbs,'none',ink,.86);
    art+=antenna+group('scale(-1 1)',antenna);
    art+=path('M-6 -14 L-9 -10 L-8 -8 L-11 -6 L-9 -4 L-10 -1 L-8 1 L-9 4 L-6 6 L-6 9 L-3 9 L0 12 L3 9 L6 9 L6 6 L9 4 L8 1 L10 -1 L9 -4 L11 -6 L8 -8 L9 -10 L6 -14Z',ink,paper,1);
    art+=ellipse(0,-14,6,5.5,ink)+ellipse(-4.6,-15,1,1,paper)+ellipse(4.6,-15,1,1,paper);
    return art+path('M-4 -8 l1.2 4 M-1 -9 l.6 6 M2 -9 l-.4 5 M5 -8 l-1 4 M-3 -1 l1 5 M1 0 l-.4 5 M4 -1 l-1.1 5','none',paper,.8);
  }

  const torso=body();
  function render(specimen,observation={}) {
    const angle=Number.isFinite(observation.angle) ? Math.max(-12,Math.min(12,observation.angle)) : 0;
    const half=wing(specimen);
    const insect=group('scale(-1 1)',half)+half+torso;
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 190" aria-hidden="true" focusable="false">${group(`translate(150 94) scale(.92) rotate(${angle})`,insect)}</svg>`;
  }
  globalThis.MothPlate={render};
})();

/* Original study plates. The same vector source feeds the thumbnails and the solver. */
(() => {
  'use strict';

  const white = '#fcfcfc';
  const plate = drawing => `<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256"><rect width="256" height="256" fill="${white}"/>${drawing}</svg>`;
  const round = x => Number(x.toFixed(2));
  const xy = p => p.map(round).join(' ');
  const gray = level => `rgb(${level},${level},${level})`;
  const line = (d, color, width, extra = '') => `<path d="${d}" fill="none" stroke="${color}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round" ${extra}/>`;
  const ink = (d, color) => `<path d="${d}" fill="${color}"/>`;

  function luna() {
    const hind = 'M126 109 C117 108 75 110 47 119 C42 137 49 154 60 162 C68 170 80 175 82 186 C84 195 76 205 75 215 C74 223 78 229 84 232 C79 219 91 210 99 199 C107 189 106 176 113 169 C122 160 129 146 128 131 Z';
    const fore = 'M125 100 C108 90 71 74 40 68 C31 66 26 65 17 58 C19 73 19 86 24 101 C28 116 38 126 50 129 C67 137 78 132 95 135 C110 138 118 133 125 124 Z';
    const eye = (x, y, s, tilt) => `<g transform="translate(${x} ${y}) rotate(${tilt}) scale(${s})"><path d="M-15 4 Q-13 -8 -2 -10 Q9 -13 14 -4 Q19 6 8 13 Q-4 20 -15 4Z" fill="#323232"/><ellipse cx="1" cy="2" rx="8.4" ry="8" fill="#fcfcfc"/><path d="M-7 0 Q-2 -8 9 -4 Q10 -1 9 2 Q2 -2 -7 5Z" fill="#ececec"/></g>`;
    const hindRibs = [
      'M121 117 Q86 123 52 143', 'M119 121 Q84 133 57 153',
      'M119 124 Q94 138 70 161', 'M119 125 Q102 146 84 178',
      'M120 127 Q106 157 99 177', 'M119 126 Q113 148 110 161',
    ];
    const foreRibs = [
      'M120 103 Q81 84 26 72', 'M120 105 Q93 93 57 91 Q42 89 23 78',
      'M110 105 Q88 99 66 102 Q47 106 26 93',
      'M123 111 Q98 107 66 108 Q47 110 30 109',
      'M120 114 Q95 109 61 118 Q48 124 42 124',
      'M117 116 Q89 117 66 129', 'M117 117 Q98 121 80 133',
      'M120 118 Q110 126 103 134',
    ];
    let half = ink(hind, '#323232');
    half += ink('M124 113 Q85 108 50 122 Q47 139 58 151 Q78 165 87 178 Q91 185 87 197 Q99 189 102 174 Q105 164 115 157 Q124 145 124 113Z', '#c2c2c2');
    half += ink('M54 146 Q63 153 79 157 Q93 162 99 158 Q91 166 88 174 Q76 161 66 158 Q58 154 54 146Z', '#f3f3f3');
    half += hindRibs.map(d => line(d, '#656565', 1.1)).join('');
    half += eye(89, 146, 0.88, -22);
    half += line('M83 222 Q83 214 95 201 Q103 192 104 184', '#a7a7a7', 1.5);
    half += ink(fore, '#343434');
    half += ink('M121 100 Q79 76 39 71 Q28 68 20 63 Q25 90 31 103 Q41 119 51 121 Q68 128 78 125 Q94 124 107 130 Q117 126 122 118Z', '#bbbbbb');
    half += ink('M21 67 Q59 78 86 91 Q100 97 116 102 Q89 89 62 78 Q37 71 21 64Z', '#e8e8e8');
    half += ink('M23 87 Q28 104 39 115 Q66 132 84 122 Q102 117 111 126 Q99 122 88 128 Q61 137 41 122 Q28 111 23 87Z', '#ededed');
    half += ink('M30 83 Q53 91 64 96 Q78 100 88 96 Q83 103 63 104 Q50 98 30 83Z', '#d9d9d9');
    half += foreRibs.map(d => line(d, '#595959', 0.9)).join('');
    half += line('M21 64 Q48 74 75 83 T117 103', '#212121', 2);
    // A broad root stripe keeps the thorax distinct in the low-resolution winding.
    half += ink('M117 100 Q113 108 107 118 Q104 126 111 130 Q114 117 122 109Z', '#f4f4f4');
    half += eye(72, 103, 1.13, 12);
    // Short barbs give the bipectinate antenna its feather edge.
    let antenna = ink('M125 94 Q112 79 102 72 Q93 64 92 55 Q111 59 120 77Z', '#505050');
    antenna += line('M124 92 Q117 75 95 58', '#292929', 2);
    for (let i = 0; i < 12; i++) {
      const t = i / 12;
      const x = 122 - 27 * t;
      const y = 87 - 28 * t;
      const len = 1.6 + 5 * Math.sin(t * Math.PI);
      antenna += line(`M${xy([x, y])} q${xy([-len * 0.8, 0])} ${xy([-len, -len * 0.32])} M${xy([x, y])} q${xy([0, -len])} ${xy([-len * 0.3, -len * 1.35])}`, '#424242', 1.1);
    }
    half += antenna;
    let body = ink('M124 108 Q116 119 120 142 Q122 163 128 173 Q136 156 136 136 Q138 117 132 108Z', '#363636');
    for (let i = 0; i < 7; i++) {
      const y = 132 + 4.6 * i, w = 6.2 - i * 0.68;
      body += line(`M${xy([128 - w, y])} q${xy([w, 3.7])} ${xy([2 * w, 0])}`, '#b4b4b4', 1.3);
    }
    body += ink('M120 103 Q117 97 122 92 Q128 86 134 92 Q140 98 136 104 L139 108 L136 109 L137 118 L134 116 L133 124 L130 121 L127 126 L124 119 L120 123 L121 115 L117 116 L119 110 L116 109Z', '#202020');
    body += ink('M124 98 Q128 92 132 98 L132 109 L129 116 L128 110 L126 115 L124 108 L123 112Z', '#a6a6a6');
    body += '<ellipse cx="122" cy="96" rx="2.2" ry="3" fill="#171717"/><ellipse cx="134" cy="96" rx="2.2" ry="3" fill="#171717"/>';
    const insect = half + `<g transform="translate(256 0) scale(-1 1)">${half}</g>` + body;
    return plate(`<g transform="translate(7.68 7.68) scale(0.94)">${insect}</g>`);
  }

  function nautilus() {
    // A logarithmic spiral forms both walls of every successive chamber.
    const tau = 2 * Math.PI, end = -0.56, start = end - 2.9 * tau, c = [117, 147];
    const radii = a => 128 * Math.exp((a - end) * 0.162);
    function point(a, fraction = 1, drift = 0) {
      const r = radii(a) * fraction;
      return [c[0] + Math.cos(a + drift) * r, c[1] + Math.sin(a + drift) * r];
    }
    function arc(a, b, scale = 1) {
      const steps = Math.max(2, Math.ceil(Math.abs(b - a) / 0.052));
      return Array.from({length: steps}, (_, i) => xy(point(a + (b - a) * (i + 1) / steps, scale))).join(' L');
    }
    const inner = Math.exp(-tau * 0.162);
    // A septum ends on the previous turn. Its S sweep gives a characteristic
    // concave side to each chamber at every magnification.
    function septum(a, reverse = false) {
      const high = point(a, 1), low = point(a, inner);
      const b = point(a, 0.80, -0.42), d = point(a, 0.48, 0.27);
      return reverse ? `C${xy(d)} ${xy(b)} ${xy(high)}` : `C${xy(b)} ${xy(d)} ${xy(low)}`;
    }
    let shell = '';
    const front = end - 1.08;
    // Chamber size increases with the animal while angular pitch changes little.
    const count = 41;
    for (let i = 0; i <= count; i++) {
      const a = i === count ? front : start + (front - start) * i / count;
      const b = i === count ? end : start + (front - start) * (i + 1) / count;
      const sector = `M${xy(point(a))} L${arc(a,b)} ${septum(b)} L${arc(b,a,inner)} ${septum(a,true)} Z`;
      shell += ink(sector, i === count ? '#8e8e8e' : gray(Math.round(165 + 26 * Math.sin(i * 1.74))));
      // Each shadow follows the concave septum with a widening penumbra.
      const t = a + (b-a) * 0.34;
      const shadow = `M${xy(point(a))} L${arc(a,t)} C${xy(point(t,0.78,-0.39))} ${xy(point(a,0.50,0.32))} ${xy(point(a,inner))} ${septum(a,true)} Z`;
      shell += ink(shadow, i === count ? '#585858' : '#757575');
      shell += line(`M${xy(point(a))} ${septum(a)}`, '#f6f6f6', Math.max(0.9, radii(a)*0.042));
      for (const f of [0.18,0.28,0.42]) {
        const k = a + (b-a) * f;
        shell += line(`M${xy(point(k,0.89))} Q${xy(point(k,0.67,-0.22))} ${xy(point(k,0.49,0.03))}`, '#777777', Math.max(0.4,radii(a) * 0.006));
      }
    }
    shell += line(`M${xy(point(start))} L${arc(start,end)}`, '#303030', 3.3);
    shell += line(`M${xy(point(start,0.965))} L${arc(start,end,0.965)}`, '#f3f3f3', 1.7);
    shell += line(`M${xy(point(end))} ${septum(end)}`, '#343434', 3.7);
    shell += line(`M${xy(point(end-0.025,0.97))} ${septum(end-0.025)}`, '#e0e0e0', 1.4);
    return plate(shell);
  }

  function ginkgo() {
    const dtor = Math.PI / 180;
    const base = [127,172], left = -166, right = -13;
    const polar = (a,r) => [base[0] + Math.cos(a*dtor)*r, base[1] + Math.sin(a*dtor)*r];
    function length(a) {
      const notch = (at, depth, width) => depth * Math.exp(-Math.abs((a-at)/width)*1.75);
      return 113 + 2.8*Math.sin(a*0.48) + 1.4*Math.sin(a*1.1)
        + 8*Math.sin((a-left)/(right-left)*Math.PI)
        - notch(-92,38,8) - notch(-124,11,3.6) - notch(-49,15,4) - notch(-145,5,2);
    }
    const rim = a => polar(a,length(a));
    function rimPath(a,b) {
      const n = Math.max(2,Math.ceil((b-a)*1.8));
      return Array.from({length:n}, (_,i) => xy(rim(a+(b-a)*(i+1)/n))).join(' L');
    }
    let leaf = ink('M129 166 Q132 190 120 206 Q110 220 98 238 Q96 240 95 237 Q105 216 116 202 Q127 184 124 167Z', '#444444');
    leaf += line('M128 170 Q129 189 119 204 Q106 220 99 233', '#a7a7a7', 1.2);
    // The lower sides bow outward from the stalk. The outer edge is scalloped
    // with a deep central division and a few smaller tears.
    const elbow = a => polar(a+0.19*(a+90),length(a)*0.48);
    let surface = `M${xy(base)} Q${xy(elbow(left))} ${xy(rim(left))} L${rimPath(left,right)} Q${xy(elbow(right))} ${xy(base)}Z`;
    leaf += ink(surface,'#818181');
    const sectors = 32;
    for (let i=0; i<sectors; i++) {
      const a=left+(right-left)*i/sectors, b=left+(right-left)*(i+1)/sectors;
      const shade = Math.round(121 + 25*Math.sin(i*1.22) + 22*Math.cos(i*.46));
      leaf += ink(`M${xy(base)} Q${xy(elbow(a))} ${xy(rim(a))} L${rimPath(a,b)} Q${xy(elbow(b))} ${xy(base)}Z`,gray(shade));
      const mid=(a+b)/2;
      const fork=polar(mid+0.07*(mid+90),length(mid)*0.60);
      leaf += line(`M${xy(base)} Q${xy(polar(mid+0.19*(mid+90),length(mid)*0.27))} ${xy(fork)} Q${xy(polar(mid,length(mid)*0.81))} ${xy(rim(a+0.22*(b-a)))} M${xy(fork)} Q${xy(polar(mid+1,length(mid)*0.81))} ${xy(rim(a+0.78*(b-a)))}`, i%4===0 ? '#d1d1d1' : '#a9a9a9', i%4===0 ? 1.10 : 0.74);
    }
    leaf += line(surface,'#474747',2.2);
    leaf += line(`M${xy(rim(left))} L${rimPath(left,right)}`,'#292929',1.35);
    return plate(leaf);
  }

  const specimens = [
    {id:'luna', name:'月神蛾', latin:'Actias luna', svg:luna()},
    {id:'nautilus', name:'鹦鹉螺', latin:'Nautilus pompilius', svg:nautilus()},
    {id:'ginkgo', name:'银杏叶', latin:'Ginkgo biloba', svg:ginkgo()},
  ];
  globalThis.ThreadSpecimens = specimens;
  if (typeof module === 'object' && module.exports) module.exports = specimens;
})();

/* Original cut-film studies. Positions are in an 800 by 480 specimen field. */
(function () {
  'use strict';

  // A stock name is a pair of synthetic film settings. Color is still
  // determined by the complete, ordered optical stack at the current analyzer.
  const stocks = {
    gold: [37,365], amber: [-24,945], pearl: [31,275], honey: [27,390],
    saffron: [34,935], teal: [-19,720], mint: [-33,765], turquoise: [30,735],
    jade: [-37,2310], lavender: [-43,1680], rose: [30,1520], violet: [-31,1645],
    plum: [14,2085], salmon: [-41,980], indigo: [-23,1695], blue: [29,1145],
    coral: [30,965], darkTeal: [-15,1720], cream: [35,335], wine: [-15,995],
    aquamarine: [36,715], shadow: [16,1685], paleBlue: [-45,145],
    lapis: [24,1140], blush: [40,1485], orange: [32,950], white: [-33,250],
    purple: [26,1675], midnight: [-10,1695], copper: [-19,955],
    magenta: [32,1015], raspberry: [20,1525], ice: [-32,180], lemon: [44,385]
  };

  function film(p, tone, grainAxis, texture = 'smooth') {
    const [axis, opd] = Array.isArray(tone) ? tone : stocks[tone];
    return { p, axis, opd, grainAxis, texture };
  }

  function group(id, name, shapes) {
    return { id, name, dx: 0, dy: 0, axis: 0, gain: 1, shapes };
  }

  function between(a, b, t) {
    return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
  }

  // Three adjoining faces and a rhombohedral termination form each prism.
  // The four hand-drawn profiles give individual crystals different growth habits.
  const habits = [
    { x: [-.51,-.24,.26,.5], crown: [.79,.69,.76,.89], base: [.03,-.03,.02,.09], split: .21 },
    { x: [-.5,-.32,.15,.49], crown: [.85,.76,.68,.82], base: [.08,.01,-.01,.02], split: .49 },
    { x: [-.49,-.12,.31,.51], crown: [.86,.70,.73,.84], base: [.09,-.02,.02,.05], split: .29 },
    { x: [-.5,-.27,.21,.48], crown: [.82,.73,.80,.91], base: [.08,.02,-.03,.04], split: .42 }
  ];

  function prism(foot, tip, width, habitIndex, faces, caps, fracture, fine = true) {
    const [fx, fy] = foot, [tx, ty] = tip;
    const lx = tx - fx, ly = ty - fy, length = Math.hypot(lx, ly);
    const normalX = -ly / length, normalY = lx / length;
    const grain = Math.atan2(ly, lx) * 180 / Math.PI;
    const habit = habits[habitIndex];
    const point = (x, y) => [fx + lx * y + width * x * normalX, fy + ly * y + width * x * normalY];
    const end = habit.x.map((x, i) => point(x, habit.crown[i]));
    const start = habit.x.map((x, i) => point(.79 * x + .045, habit.base[i]));
    const shapes = [];
    const secondApex = point([-.20,-.34,-.24,-.18][habitIndex],
      [.945,.915,.963,.90][habitIndex]);
    function surface(i, u, t) {
      return between(between(start[i], end[i], t), between(start[i+1], end[i+1], t), u);
    }
    for (let i = 0; i < 3; i++) {
      const q = (u, t) => surface(i, u, t);
      if (i === 1 && fracture) {
        const cutLeft = habit.split + .17, cutRight = habit.split - .035;
        shapes.push(film([q(0,0),q(1,0),q(1,cutRight),q(0,cutLeft)],fracture,grain,'fiber'));
        // The exposed face has longitudinal lamellae of slightly different
        // optical thickness. Each abuts its two neighbors along an oblique edge.
        const [axis, opd] = stocks[faces[i]];
        const seams = width > 58
          ? [[0,0],[.16,.10],[.24,.18],[.77,.83],[.86,.89],[1,1]]
          : [[0,0],[1,1]];
        const offsets = [-17,-6,0,21,10];
        for (let n = 1; n < seams.length; n++) {
          const [a, c] = seams[n-1], [b, d] = seams[n];
          const cut = u => cutLeft + (cutRight - cutLeft) * u;
          shapes.push(film([q(a,cut(a)),q(b,cut(b)),q(d,1),q(c,1)],
            [axis, opd + (seams.length > 2 ? offsets[n-1] : 0)],grain,'fiber'));
        }
      } else {
        shapes.push(film([start[i],start[i+1],end[i+1],end[i]],faces[i],grain,'fiber'));
      }
      const crown = i === 0 ? [end[0],end[1],secondApex]
        : i === 1 ? [end[1],end[2],tip,secondApex] : [end[2],end[3],tip];
      shapes.push(film(crown,caps[i],grain + 17 * (i - 1)));
    }
    if (fine) {
      // Small additional retardations represent cleavage and included lamellae.
      // A broken wedge and discontinuous growth lines lie on the flat faces.
      const detail = (i, vertices, stock) => {
        shapes.push(film(vertices.map(([u,t]) => surface(i,u,t)), stock, grain));
      };
      const tint = [28, 72 + habitIndex * 9];
      detail(1, [[.04,.09],[.12,.15],[.16,.94],[.115,.88]], tint);
      detail(1, [[.17,.43],[.19,.42],[.21,.75],[.19,.79]], [-31,74]);
      detail(2, [[.79,.05],[.86,.06],[.88,.99],[.83,.97]], [-37,88]);
      detail(0, [[.02,.38],[.99,.25],[.92,.29],[.16,.42]], [35,96]);
      detail(0, [[.03,.46],[.44,.406],[.47,.41],[.08,.466]], [-28,82]);
      if (width > 55) {
        // A compensating splinter exposes a silvery edge on the right face.
        // A 90° fast-axis offset reverses the sign of the phase lag, so
        // perpendicular films effectively subtract their retardations.
        const [axis, opd] = stocks[faces[2]];
        const sliver = opd > 265 ? [axis + 90, opd - 265] : [axis, 265 - opd];
        detail(2, [[.04,.55],[.10,.61],[.115,.97],[.055,1]], sliver);
        detail(2, [[.02,.30],[.055,.32],[.072,.47],[.05,.49]], sliver);
      }
      if (width > 60) {
        const [axis] = stocks[faces[1]];
        const split = habit.split;
        detail(1, [[0,split+.23],[.16,split+.19],[.24,split+.185],
          [.53,split+.13],[.49,split+.15],[.29,split+.19],[.24,split+.20]], [axis, 66]);
        detail(1, [[.29,split+.19],[.61,split+.162],[.40,split+.194]], [axis, 25]);
        detail(1, [[.67,.58],[1,.46],[.83,.535],[.75,.54]], [axis, 78]);
        detail(1, [[.74,.55],[1,.492],[.98,.505]], [axis, 60]);
        detail(1, [[.81,.60],[.97,.56],[.9,.582]], [axis, 54]);
        detail(1, [[.03,.74],[.16,.72],[.12,.73]], [axis, 39]);
      }
    }
    return shapes;
  }

  function crystal() {
    const rear = group('quartz-back', '后侧晶柱', [
      ...prism([359,319],[361,63],44,1,
        ['indigo','lavender','shadow'],['paleBlue','purple','lavender'],'raspberry'),
      ...prism([491,310],[531,134],34,3,
        ['plum','violet','purple'],['lavender','rose','shadow'],'indigo',false)
    ]);
    const left = group('quartz-west', '左展晶束', [
      ...prism([296,339],[116,167],63,3,
        ['teal','aquamarine','lavender'],['mint','ice','paleBlue'],'blue'),
      ...prism([294,361],[109,269],39,2,
        ['shadow','lavender','plum'],['purple','blush','lavender'],'indigo',false)
    ]);
    const right = group('quartz-east', '右展晶束', [
      ...prism([488,349],[686,203],58,2,
        ['copper','orange','rose'],['lemon','salmon','cream'],'coral'),
      ...prism([495,374],[612,315],30,0,
        ['purple','violet','plum'],['blush','lavender','purple'],'shadow',false)
    ]);
    const aqua = group('quartz-green', '青绿斜晶', [
      ...prism([438,342],[588,71],62,0,
        ['darkTeal','turquoise','blue'],['mint','ice','paleBlue'],'teal')
    ]);
    const red = group('quartz-rose', '蔷薇主晶', [
      ...prism([350,354],[251,86],83,2,
        ['raspberry','rose','coral'],['blush','salmon','gold'],'violet'),
      ...prism([322,350],[213,206],29,3,
        ['teal','jade','indigo'],['mint','turquoise','ice'],'darkTeal',false)
    ]);
    const leader = group('quartz-spire', '中央长晶', [
      ...prism([388,363],[445,31],84,1,
        ['violet','orange','gold'],['rose','salmon','cream'],'coral')
    ]);
    const front = group('quartz-front', '前景短晶', [
      ...prism([316,376],[229,279],40,3,
        ['midnight','paleBlue','lapis'],['blue','ice','lavender'],'indigo',false),
      ...prism([367,372],[325,237],39,0,
        ['plum','raspberry','blush'],['violet','rose','cream'],'rose'),
      ...prism([448,378],[538,240],51,1,
        ['teal','mint','aquamarine'],['ice','white','turquoise'],'darkTeal'),
      ...prism([405,376],[454,251],31,3,
        ['shadow','purple','lavender'],['paleBlue','blush','lavender'],'plum',false)
    ]);
    const matrix = group('quartz-foot', '晶座碎面', []);
    // Fracture network of the common base, with individually drawn sharp breaks.
    const mesh = [
      [263,340],[279,333],[312,348],[346,340],[378,351],[402,346],[431,350],
      [454,337],[485,342],[515,333],[539,347],[520,365],[506,383],[485,395],
      [452,397],[430,415],[395,426],[362,414],[329,411],[310,393],[275,380],
      [267,360],[303,366],[341,376],[374,362],[400,389],[427,366],[461,381],
      [495,357],[371,396],[420,405]
    ];
    const tiles = [
      ['shadow',0,1,2,22],['purple',21,0,22],['indigo',20,21,22],
      ['lapis',20,22,19],['paleBlue',22,2,3,23],['shadow',19,22,23],
      ['violet',3,24,23],['plum',3,4,24],['wine',4,5,24],
      ['coral',24,5,6,26],['rose',24,26,25],['indigo',23,24,25,29],
      ['raspberry',19,23,29],['plum',19,29,18],['shadow',18,29,17],
      ['purple',29,25,30],['lavender',17,29,30,16],['shadow',16,30,15],
      ['plum',26,7,27],['wine',6,7,26],['copper',7,8,28,27],
      ['teal',8,9,28],['mint',9,10,28],['darkTeal',10,11,28],
      ['lapis',11,12,28],['shadow',28,12,13,27],['teal',27,13,14],
      ['plum',25,26,27,30],['purple',30,27,14,15]
    ];
    tiles.forEach(([stock,...corners]) => {
      const face = corners.map(i => mesh[i]);
      matrix.shapes.push(film(face, stock, -63, 'fiber'));
    });
    return [rear, left, right, aqua, red, leader, front, matrix];
  }

  function ginkgo() {
    const root = [430, 347];
    const radians = Math.PI / 180;
    // Each pair locates a bend in the leaf margin by polar angle and radius.
    // The short inner radius forms the natural cleft between the two lobes.
    const margin = [
      [-78, 258], [-73, 277], [-66, 282], [-59, 290], [-53, 286],
      [-47, 307], [-41, 313], [-35, 310], [-29, 327], [-23, 321],
      [-18, 308], [-13, 314], [-9, 302], [-5, 268], [-1, 208],
      [1, 191], [3, 219], [6, 258], [10, 280], [15, 289],
      [21, 282], [27, 295], [33, 288], [39, 277], [44, 283],
      [51, 270], [58, 260], [64, 245], [70, 238], [76, 221]
    ];
    function outerRadius(angle) {
      let i = 1;
      while (i < margin.length - 1 && angle > margin[i][0]) i++;
      const [a, r] = margin[i - 1];
      const [b, s] = margin[i];
      const t = Math.max(0, Math.min(1, (angle - a) / (b - a)));
      const blend = t * t * (3 - 2 * t);
      // Fine scallops sit on the larger, irregular lobes.
      return r + (s - r) * blend - 3.2 * Math.pow(Math.abs(Math.sin((angle + 78) * .76)), 4);
    }
    function point(angle, length) {
      // The veins start almost parallel and spread out as the tissue expands.
      const spread = .73 + .27 * length;
      const curl = (1 - length) * (angle < 0 ? -5.5 : -9.5);
      const direction = (angle * spread + curl) * radians;
      const radius = outerRadius(angle) * length;
      return [
        +(root[0] + Math.sin(direction) * radius).toFixed(2),
        +(root[1] - Math.cos(direction) * radius).toFixed(2)
      ];
    }
    function bladePanel(a, b) {
      const p = [root];
      for (const t of [.18, .39, .61, .82, 1]) p.push(point(a, t));
      for (let k = 1; k <= 12; k++) p.push(point(a + (b - a) * k / 12, 1));
      for (const t of [.82, .61, .39, .18]) p.push(point(b, t));
      return p;
    }
    // The second daughter vein leaves the midrib tangentially before it
    // reaches the margin. Tapering both sides keeps the fine tips separate.
    function rib(a, b, start, end, width) {
      const left = [], right = [];
      for (let k = 0; k <= 8; k++) {
        const t = k / 8;
        const angle = a + (b - a) * t * t * (3 - 2 * t);
        const half = .5 * width * (1 - .86 * t);
        const length = start + (end - start) * t;
        left.push(point(angle - half, length));
        right.push(point(angle + half, length));
      }
      return left.concat(right.reverse());
    }
    const petiole = group('ginkgo-stalk', '叶柄', [
      film([[426,341],[434,344],[427,370],[416,396],[402,418],[387,438],
        [378,444],[379,439],[394,419],[409,394],[420,368]], 'amber', 114, 'fiber'),
      film([[429,346],[430.5,347],[423.5,370],[411.5,395],[397,419],
        [382,438],[394.5,418],[409.7,394],[421.5,369]], 'gold', 114, 'fiber')
    ]);
    const sections = [
      { id: 'outer-left', name: '左外叶', bounds: [-78,-70,-62,-54,-47,-39], tones: ['jade','teal','jade','mint','jade'], vein: 'gold' },
      { id: 'inner-left', name: '左内叶', bounds: [-39,-32,-25,-19,-13,-7,-3,1], tones: ['mint','honey','gold','honey','amber','gold','honey'], vein: 'pearl' },
      { id: 'inner-right', name: '右内叶', bounds: [1,5,11,18,25,32,39], tones: ['jade','mint','jade','turquoise','mint','jade'], vein: 'honey' },
      { id: 'outer-right', name: '右外叶', bounds: [39,46,53,60,68,76], tones: ['honey','gold','saffron','honey','amber'], vein: 'pearl' }
    ];
    const blades = sections.map(section => {
      const shapes = [];
      const veins = [];
      for (let i = 0; i < section.bounds.length - 1; i++) {
        const a = section.bounds[i], b = section.bounds[i + 1];
        const mid = (a + b) * .5;
        const grain = mid - 90;
        shapes.push(film(bladePanel(a, b), section.tones[i], grain, 'fiber'));
        veins.push(film(rib(mid, a + (b - a) * .20, .12, .98, .69), section.vein, grain, 'smooth'));
        veins.push(film(rib(mid - .03, a + (b - a) * .73, .43, .99, .48), section.vein, grain, 'smooth'));
        veins.push(film(rib(mid + (b - a) * .11, a + (b - a) * .89, .70, .975, .30), section.vein, grain, 'smooth'));
      }
      return group('ginkgo-' + section.id, section.name, shapes.concat(veins));
    });
    return [petiole, ...blades];
  }

  function wing() {
    // Each spoke has a control point and an endpoint on the wing margin.
    // The control points describe the bends in actual radial wing veins.
    const fore = {
      root: [394, 247],
      spokes: [
        [294,112,86,49], [277,134,111,96], [264,155,134,137],
        [258,179,167,171], [261,196,203,198], [271,216,244,219],
        [293,233,286,235], [325,246,329,249], [365,255,361,256]
      ],
      inner: [.52,.51,.51,.48,.45,.43,.40,.37,.31],
      outer: [.69,.74,.75,.73,.7,.65,.60,.57,.46],
      basal: ['indigo','blue','indigo','darkTeal','teal','darkTeal','indigo','darkTeal'],
      flash: ['blue','turquoise','mint','turquoise','teal','mint','turquoise','jade'],
      distal: ['indigo','indigo','blue','indigo','darkTeal','indigo','darkTeal','indigo'],
      spots: ['gold','pearl','pearl','honey','pearl','mint','turquoise','jade']
    };
    const hind = {
      root: [394, 251],
      spokes: [
        [315,213,211,196], [296,226,184,218], [294,242,179,245],
        [305,258,192,275], [318,275,211,305], [333,293,235,322],
        [349,305,261,337], [366,307,296,344], [378,301,328,333],
        [387,279,360,309]
      ],
      inner: [.38,.39,.41,.44,.47,.47,.44,.40,.37,.31],
      outer: [.65,.67,.68,.68,.67,.66,.66,.65,.59,.48],
      basal: ['indigo','teal','darkTeal','teal','darkTeal','indigo','blue','indigo','darkTeal'],
      flash: ['jade','turquoise','mint','teal','blue','turquoise','blue','teal','jade'],
      distal: ['darkTeal','indigo','indigo','plum','indigo','plum','indigo','plum','indigo'],
      spots: ['honey','gold','salmon','rose','coral','rose','salmon','honey','pearl']
    };
    const mix = (a, b, t) => a + (b - a) * t;
    function point(spec, j, u, t) {
      const a = spec.spokes[j], b = spec.spokes[j + 1];
      const cx = mix(a[0], b[0], u), cy = mix(a[1], b[1], u);
      let x = mix(a[2], b[2], u), y = mix(a[3], b[3], u);
      const distance = Math.hypot(x - spec.root[0], y - spec.root[1]);
      const scallop = Math.sin(Math.PI * u) * (spec === fore ? 2.8 : 8);
      x += (x - spec.root[0]) * scallop / distance;
      y += (y - spec.root[1]) * scallop / distance;
      return [
        (1-t)*(1-t)*spec.root[0] + 2*(1-t)*t*cx + t*t*x,
        (1-t)*(1-t)*spec.root[1] + 2*(1-t)*t*cy + t*t*y
      ];
    }
    function surface(spec, j, inside, outside) {
      const p = [];
      // A narrow space between adjoining cells lets the dark ground form
      // continuous veins. The five radial segments preserve each curved rib.
      const lo = .016, hi = .984;
      for (let k = 0; k <= 7; k++) {
        const u = mix(lo,hi,k/7);
        p.push(point(spec, j, u, inside(u)));
      }
      for (let k = 1; k < 5; k++) p.push(point(spec,j,hi,mix(inside(hi),outside(hi),k/5)));
      for (let k = 7; k >= 0; k--) {
        const u = mix(lo,hi,k/7);
        p.push(point(spec,j,u,outside(u)));
      }
      for (let k = 4; k > 0; k--) p.push(point(spec,j,lo,mix(inside(lo),outside(lo),k/5)));
      return p;
    }
    const mirror = (p, right) => p.map(([x,y]) => [
      +(right ? 800 - x : x).toFixed(2), +y.toFixed(2)
    ]);
    function wingPart(spec, right) {
      const front = spec === fore;
      const shapes = [];
      const add = (p, tone, grain) => shapes.push(
        film(mirror(p, right), tone, right ? 180 - grain : grain, 'fiber')
      );
      if (!front) {
        add([[206,297],[209,325],[211,347],[208,372],[200,400],[195,424],
          [203,417],[213,397],[222,370],[234,347],[250,326],[232,314]], 'indigo', 112);
        add([[228,325],[221,343],[215,369],[202,408],[199,416],[210,398],
          [219,372],[228,354],[236,339]], 'turquoise', 112);
      }
      for (let j = 0; j < spec.spokes.length - 1; j++) {
        const end = spec.spokes[j];
        const grain = Math.atan2(end[3] - spec.root[1],end[2] - spec.root[0]) * 180 / Math.PI;
        const r1 = u => mix(spec.inner[j],spec.inner[j+1],u) - .016 * Math.sin(Math.PI*u);
        const r2 = u => mix(spec.outer[j],spec.outer[j+1],u) + .017 * Math.sin(Math.PI*u);
        const shape = u => Math.pow(Math.max(0, Math.sin(Math.PI * (u-.016)/.968)), 1.55);
        // Two edges of the apical window meet at the veins. The dark rim,
        // window and ground belong to adjacent polygons with no double film.
        const markIn = u => (front ? .86 : .90) - (front ? .045 : .11) * shape(u);
        const markOut = u => markIn(u) + (front ? .048 : .07) * shape(u);
        add(surface(spec,j,() => .035,r1),spec.basal[j],grain);
        add(surface(spec,j,r1,r2),spec.flash[j],grain);
        add(surface(spec,j,r2,markIn),spec.distal[j],grain);
        add(surface(spec,j,markIn,markOut),spec.spots[j],grain);
        add(surface(spec,j,markOut,() => 1),j % 3 === 0 ? 'darkTeal' : 'indigo',grain);
        // Fine single scales run with the grain of the basal fields.
        if (j < spec.spokes.length - 2) {
          const scale = [[.25,.22],[.32,.255],[.45,.32],[.38,.296]]
            .map(([u,t]) => point(spec,j,u,t));
          add(scale,front ? 'blue' : 'jade',grain);
        }
      }
      const side = right ? '右' : '左';
      return group('wing-' + (right ? 'right-' : 'left-') + (front ? 'fore' : 'hind'),
        side + (front ? '前翅' : '后翅'),shapes);
    }
    function antenna(right) {
      const p = [[397,211],[395,198],[390,184],[383,170],[374,158],[362,145],
        [353,136],[347,127],[345,121],[346,117],[349,118],[349,123],
        [351,128],[356,136],[366,146],[377,158],[385,169],[392,184],[397,200]];
      return film(mirror(p,right),'honey',right ? 128 : 52,'smooth');
    }
    const bodyShapes = [antenna(false),antenna(true)];
    const bodyFilm = (p,tone) => bodyShapes.push(film(p,tone,89,'fiber'));
    bodyFilm([[396,204],[401,202],[406,205],[408,211],[406,218],[401,222],[395,219],[392,213]],'gold');
    bodyFilm([[396,217],[401,216],[407,219],[411,231],[410,243],[406,252],[399,258],
      [393,252],[389,242],[390,227]],'darkTeal');
    bodyFilm([[397,219],[400,220],[398,228],[397,241],[399,250],[396,247],
      [394,239],[394,231]],'pearl');
    bodyFilm([[395,254],[400,251],[406,254],[407,269],[405,286],[403,302],[400,317],
      [397,306],[394,290],[393,271]],'indigo');
    bodyFilm([[397,255],[399,255],[398,267],[398,282],[400,298],[397,287],[396,274]],'gold');
    return [wingPart(hind,false),wingPart(hind,true),wingPart(fore,false),wingPart(fore,true),
      group('wing-body','躯干与触角',bodyShapes)];
  }

  const catalog = [
    { id: 'crystal', name: '晶簇', en: 'Crystal Cluster', code: 'PR–01', groups: crystal() },
    { id: 'ginkgo', name: '银杏', en: 'Ginkgo Fan', code: 'PR–02', groups: ginkgo() },
    { id: 'wing', name: '蝶翼', en: 'Wing Study', code: 'PR–03', groups: wing() }
  ];
  const api = { catalog };
  if (typeof module === 'object' && module.exports) module.exports = api;
  else globalThis.PolarSpecimens = api;
})();

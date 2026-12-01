/* Procedural Ebru plates. Geometry is expressed on a 3 by 2 water surface. */
(function (root, factory) {
  const baths = factory();
  if (typeof module !== 'undefined' && module.exports) module.exports = baths;
  root.FloatBaths = baths;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  const presets = [
    {id: 'stone', name: '涡石'},
    {id: 'feather', name: '孔雀羽'},
    {id: 'tide', name: '赤潮'},
    {id: 'clear', name: '清水'}
  ];

  const colors = {
    ink: '#142e35', dark: '#183c44', blue: '#275461', slate: '#607e7e',
    jade: '#739b93', mist: '#a6bbb0', paper: '#ecdfc5', cream: '#f6e9d3',
    sand: '#c8ad87', rust: '#a84a36', red: '#d75d43', coral: '#ef805e',
    peach: '#e4a37c', gold: '#be884d'
  };
  const tau = Math.PI * 2;

  function randomFrom(seed) {
    let state = Number(seed);
    if (!Number.isFinite(state)) {
      state = 2166136261;
      for (const c of String(seed)) state = Math.imul(state ^ c.charCodeAt(0), 16777619);
    }
    return function () {
      state = (state + 0x6d2b79f5) | 0;
      let word = Math.imul(state ^ (state >>> 15), 1 | state);
      word = (word + Math.imul(word ^ (word >>> 7), 61 | word)) ^ word;
      return ((word ^ (word >>> 14)) >>> 0) / 4294967296;
    };
  }

  // Insert extra vertices where a previous drop has stretched a contour.
  function resample(points, spacing) {
    const result = [];
    for (let i = 0, j = points.length-2;i<points.length;j = i, i+=2) {
      const ax = points[j], ay = points[j+1];
      const dx = points[i]-ax, dy = points[i+1]-ay;
      const steps = Math.ceil(Math.sqrt(dx*dx + dy*dy)/spacing);
      for (let k = 1;k<=steps;k++) result.push(ax+dx*k/steps, ay+dy*k/steps);
    }
    return new Float64Array(result);
  }

  // A drop pushes earlier pigment away while conserving area.
  function displace(shapes, cx, cy, radius) {
    const area = radius * radius;
    for (const shape of shapes) {
      shape.points = resample(shape.points, .029);
      const p = shape.points;
      for (let i = 0; i < p.length; i += 2) {
        const x = p[i] - cx, y = p[i+1] - cy;
        const factor = Math.sqrt(1 + area / Math.max(1e-8, x*x + y*y));
        p[i] = cx + x * factor;
        p[i+1] = cy + y * factor;
      }
    }
  }

  const strata = [
    [['ink', .05], ['paper', .022], ['blue', .19], ['mist', .022], ['dark', .075], ['paper', .10], ['peach', .025], ['jade', .20], ['ink', .018], ['mist', .085], ['paper', 1]],
    [['cream', .018], ['rust', .035], ['red', .20], ['paper', .027], ['ink', .065], ['cream', .075], ['peach', .19], ['red', .11], ['cream', .025], ['red', 1]],
    [['paper', .055], ['jade', .115], ['dark', .022], ['mist', .21], ['cream', .016], ['slate', .06], ['jade', .13], ['dark', .04], ['blue', 1]],
    [['ink', .11], ['sand', .017], ['paper', .09], ['red', .075], ['cream', .015], ['rust', .038], ['peach', .23], ['cream', .025], ['jade', .11], ['dark', 1]],
    [['paper', .024], ['ink', .20], ['mist', .023], ['blue', .14], ['paper', .025], ['ink', .12], ['blue', .05], ['dark', 1]],
    [['cream', .095], ['slate', .018], ['sand', .07], ['paper', .25], ['ink', .014], ['jade', .082], ['paper', 1]]
  ];

  function addStone(shapes, cx, cy, radius, sequence, rng) {
    displace(shapes, cx, cy, radius);
    const phases = Array.from({length: 5}, () => rng() * tau);
    const length = Math.round(150 + radius*125);
    const leanX = (rng() - .5)*.68, leanY = (rng() - .5)*.68;
    let remaining = 1;
    // Local split veins change weight around the contour. A pale duplicate
    // along one edge is only a few hundredths of a drop radius across.
    const layers = [];
    for (const [color, thickness] of strata[sequence]) {
      const veinColor = ['paper', 'cream', 'peach', 'sand'].includes(color)?'slate':'paper';
      if (thickness<1 && thickness>.065 && rng()>.25) {
        layers.push([color, thickness*.62], [veinColor, .0035+rng()*.006], [color, thickness*.38]);
      } else {
        layers.push([color, thickness]);
      }
    }
    for (const [color, thickness] of layers) {
      const p = new Float64Array((length+1)*2);
      for (let i = 0; i <= length; i++) {
        const a = tau*i/length;
        const wave = Math.min(1, (1-remaining)*3) * (.095*Math.sin(2*a + phases[0]) + .063*Math.sin(3*a + phases[1] + remaining) +
          .025*Math.sin(5*a + phases[2] - remaining*.7) + .012*Math.cos(8*a + phases[3]));
        const layer = radius * remaining * (1 + wave);
        p[i*2] = cx + layer*Math.cos(a) + (1-remaining)*radius*leanX;
        p[i*2+1] = cy + layer*Math.sin(a) + (1-remaining)*radius*leanY;
      }
      shapes.push({color, points:p});
      remaining -= thickness * (.87 + .26*rng());
      if (remaining < .045) break;
    }
  }

  // One localized rotation of the fluid. The bell-shaped falloff leaves
  // the surrounding field fixed and stretches nearby bands into a taper.
  function stir(shapes, cx, cy, reach, twist) {
    const den = -1/(reach*reach);
    for (const {points:p} of shapes) {
      for (let i = 0; i<p.length; i+=2) {
        const x = p[i]-cx, y = p[i+1]-cy;
        const a = twist*Math.exp((x*x+y*y)*den);
        const cs = Math.cos(a), sn = Math.sin(a);
        p[i] = cx+x*cs-y*sn;
        p[i+1] = cy+x*sn+y*cs;
      }
    }
  }

  function stone(rng) {
    const shapes = [];
    // Earlier ribbons get squeezed into the spaces between later drops.
    // Sparse bands leave broad expanses of unbroken bath in the finished print.
    for (const y of [-.24, .37, 1.08, 1.81, 2.45]) {
      for (const [offset, thickness, color] of [[0, .11, 'blue'], [.018, .012, 'jade'], [.055, .004, 'paper'], [.088, .006, 'ink']]) {
        const n = 235;
        const p = new Float64Array((n+1)*4);
        for (let i = 0;i<=n;i++) {
          const x = -2+7*i/n, mid = y+.12*Math.sin(1.7*x+1.1*y)+.09*Math.sin(3.9*x+.5*y);
          const thick = thickness*(1+.34*Math.sin(2.47*x+.43*y));
          const j = 2*i, k = 2*(2*n+1-i);
          p[j] = x; p[j+1] = mid+offset;
          p[k] = x; p[k+1] = mid+offset+thick;
        }
        shapes.push({color, points:p});
      }
    }
    const layout = [
      [-.3, -.02, .86, 5], [.66, -.14, .83, 4], [1.95, -.1, .66, 0],
      [3.22, .12, .63, 1], [-.08, 1.0, .72, 0], [1.00, 1.00, .81, 3],
      [2.11, .95, .61, 4], [3.20, 1.2, .68, 2], [.2, 2.14, .68, 1],
      [1.28, 2.07, .57, 2], [2.85, 2.05, .66, 5], [2.05, 1.65, .49, 3],
      [.85, .16, .46, 0], [2.32, .08, .53, 1], [.04, .76, .34, 4],
      [.70, 1.34, .37, 2]
    ];
    for (const [x, y, r, s] of layout)
      addStone(shapes, x+(rng()-.5)*.16, y+(rng()-.5)*.14, r*(.94+rng()*.12), s, rng);

    for (const [x, y, r, t] of [[.45, .15, .70, 1.75], [1.72, 1.08, .85, -2.15],
        [2.66, .63, .63, 1.87], [.34, 1.73, .66, -2.0], [2.44, 2.0, .54, 1.7]]) {
      stir(shapes, x+(rng()-.5)*.20, y+(rng()-.5)*.20, r, t*(.87+.23*rng()));
    }
    const phase = rng()*tau;
    for (const shape of shapes) {
      shape.points = resample(shape.points, .017);
      const p = shape.points;
      for (let i = 0;i<p.length;i+=2) {
        const x = p[i], y = p[i+1];
        const track = y-.77-.21*Math.sin(1.9*x+phase);
        const stroke = .27*Math.exp(-Math.abs(track)*12) * Math.exp(-((x-1.2)**2)*.75);
        p[i] = x+stroke+.028*Math.sin(7.7*y+2.8*x+phase)+.009*Math.sin(19*y-4*x);
        p[i+1] = y+.035*Math.sin(5.9*x+3.1*y+phase)+.010*Math.sin(14.5*x-8*y);
      }
    }
    return {base:'ink', shapes};
  }

  // Pigment bands extend beyond the visible bath. Sampling adjacent bands
  // along the same curve keeps their borders joined during combing.
  function bands(rows, start, end, rng, deform) {
    const shapes = [];
    const slices = 630;
    let y = start;
    while (y < end) {
      for (const [color, thickness] of rows) {
        const next = y+thickness*(.88+.23*rng());
        const p = new Float64Array((slices+1)*4);
        for (let i = 0; i<=slices; i++) {
          const x = -1.25+i/slices*5.5;
          const top = deform(x, y), bot = deform(x, next);
          const j = 2*i, k = 2*(2*slices+1-i);
          p[j] = top[0]; p[j+1] = top[1];
          p[k] = bot[0]; p[k+1] = bot[1];
        }
        shapes.push({color, points:p});
        y = next;
      }
    }
    return shapes;
  }

  function feather(rng) {
    const phase = rng()*tau;
    const pitch = .40+rng()*.035;
    const rows = [['dark', .052], ['paper', .008], ['jade', .043], ['blue', .024],
      ['mist', .015], ['ink', .069], ['slate', .013], ['cream', .028],
      ['gold', .010], ['rust', .018], ['sand', .023], ['jade', .047]];
    const shapes = bands(rows, -1.6, 3.35, rng, (x, y) => {
      const offset = x + .16*Math.sin(y*1.73+phase) + .085*y + .037*Math.sin(y*4.4+x*2+phase);
      const wave = tau*offset/(pitch*2);
      // A pair of alternating passes produces the split, pointed vanes.
      const comb = .44*Math.sin(wave)/(1+1.42*Math.cos(wave)**2);
      const vein = .012*Math.sin(15*x+9*y+phase)+.007*Math.sin(28*y+7*x);
      return [x+.105*Math.sin(y*2.45+x+phase), y+comb+vein+.18*Math.sin(x*2.75+phase+y*.55)];
    });
    return {base:'dark', shapes};
  }

  function tide(rng) {
    const phase = rng()*tau;
    const rows = [['rust', .058], ['peach', .004], ['rust', .025], ['red', .06], ['coral', .007], ['red', .091], ['paper', .012], ['dark', .061],
      ['cream', .029], ['peach', .13], ['red', .055], ['sand', .02], ['cream', .046],
      ['rust', .028], ['coral', .118], ['dark', .018], ['paper', .075]];
    const shapes = bands(rows, -2.0, 3.6, rng, (x, y)=>[
      x+.15*Math.sin(1.8*y+phase), y-.22*(x-1.5)+.38*Math.sin(x*2.45+phase+.6*y)+.11*Math.sin(x*4.8-y+phase)+.020*Math.sin(13*x+2*y+phase)
    ]);
    stir(shapes, .69, .73, .72, 1.76);
    stir(shapes, 2.34, 1.37, .88, -1.62);
    return {base:'rust', shapes};
  }

  // Each polygon is filled into indexed pigment at twice the requested
  // linear resolution. Box coverage smooths very narrow lines at any scale.
  const names = Object.keys(colors);
  const palette = names.map(name => {
    const v = parseInt(colors[name].slice(1), 16);
    return [v>>16, (v>>8)&255, v&255];
  });

  function rasterize(shapes, w, h, base) {
    const pixels = new Uint8Array(w*h).fill(names.indexOf(base));
    const lines = Array.from({length:h}, ()=>[]);
    for (const {color, points:p} of shapes) {
      let minY = h, maxY = -1;
      const index = names.indexOf(color);
      for (let i = 0, j = p.length-2;i<p.length;j = i, i+=2) {
        const ax = p[j]*w/3, ay = p[j+1]*h/2;
        const bx = p[i]*w/3, by = p[i+1]*h/2;
        const lo = Math.max(0, Math.ceil(Math.min(ay, by)-.5));
        const hi = Math.min(h, Math.ceil(Math.max(ay, by)-.5));
        if (lo>=hi) continue;
        minY = Math.min(minY, lo); maxY = Math.max(maxY, hi-1);
        const slope = (bx-ax)/(by-ay);
        let x = ax+(lo+.5-ay)*slope;
        for (let y = lo;y<hi;y++, x+=slope) lines[y].push(x);
      }
      for (let y = minY;y<=maxY;y++) {
        const line = lines[y];
        if (line.length>2) line.sort((a, b)=>a-b);
        for (let j = 0;j+1<line.length;j+=2) {
          const left = Math.max(0, Math.ceil(Math.min(line[j], line[j+1])-.5));
          const right = Math.min(w, Math.ceil(Math.max(line[j], line[j+1])-.5));
          if (right>left) pixels.fill(index, y*w+left, y*w+right);
        }
        line.length = 0;
      }
    }
    return pixels;
  }

  function pigmentTexture(rng) {
    const grit = (rng()*2147483647)|0;
    const phase = rng()*tau;
    const density = new Int8Array(383*257);
    const latticeSize = 137;
    const lattice = Float32Array.from({length:latticeSize*latticeSize}, ()=>rng()-.5);
    function wash(u, v) {
      const ix = Math.floor(u), iy = Math.floor(v);
      const fx = u-ix, fy = v-iy;
      const wx = fx*fx*(3-2*fx), wy = fy*fy*(3-2*fy);
      const a = lattice[(iy%latticeSize)*latticeSize+ix%latticeSize];
      const b = lattice[(iy%latticeSize)*latticeSize+(ix+1)%latticeSize];
      const c = lattice[((iy+1)%latticeSize)*latticeSize+ix%latticeSize];
      const d = lattice[((iy+1)%latticeSize)*latticeSize+(ix+1)%latticeSize];
      return (a+(b-a)*wx)*(1-wy)+(c+(d-c)*wx)*wy;
    }
    for (let j = 0;j<257;j++) for (let i = 0;i<383;i++) {
      density[j*383+i] = Math.round(8*wash(i*.024, j*.024)+7*wash(i*.10, j*.10)+5*wash(i*.32, j*.32));
    }
    return {grit, phase, density};
  }

  const recipes = {
    stone,
    feather,
    tide,
    clear: () => ({base: 'cream', shapes: []})
  };
  const lastPlate = new Map();

  function render(id, seed, width, height) {
    if (!Number.isSafeInteger(width) || !Number.isSafeInteger(height) || width < 1 || height < 1) {
      throw new RangeError('Positive integer bath dimensions required');
    }
    if (!Object.prototype.hasOwnProperty.call(recipes, id)) throw new RangeError('Unknown bath preset');

    let plate = lastPlate.get(id);
    if (!plate || plate.seed !== seed) {
      const rng = randomFrom(seed);
      plate = recipes[id](rng);
      plate.seed = seed;
      plate.texture = pigmentTexture(rng);
      lastPlate.set(id, plate);
    }
    // At thumbnail sizes a hairline or comb tooth can be narrower than one
    // pixel. Extra area sampling retains the same balance of inks as the print.
    if (width <= 180 && height <= 180) {
      const large = paint(plate, width * 2, height * 2);
      const result = new Uint32Array(width * height);
      for (let y = 0; y < height; y++) {
        for (let x = 0; x < width; x++) {
          const i = 4 * y * width + 2 * x;
          const a = large[i], b = large[i + 1];
          const c = large[i + width * 2], d = large[i + width * 2 + 1];
          const redBlue = ((a & 0xff00ff) + (b & 0xff00ff) + (c & 0xff00ff) + (d & 0xff00ff)) >>> 2;
          const green = ((a & 0xff00) + (b & 0xff00) + (c & 0xff00) + (d & 0xff00)) >>> 2;
          result[y * width + x] = 0xff000000 | (redBlue & 0xff00ff) | (green & 0xff00);
        }
      }
      return result;
    }
    return paint(plate, width, height);
  }

  function paint(plate, width, height) {
    const sw = width * 2;
    const pigments = rasterize(plate.shapes, sw, height * 2, plate.base);
    const image = new Uint32Array(width * height);
    const {grit, phase, density} = plate.texture;
    const densityStrength = plate.shapes.length ? .95 : .2;
    // Texture is anchored in bath coordinates, including its fine pigment
    // speckles, so a miniature depicts the same plate as a full-size print.
    const fibre = new Float32Array(width);
    const xIndex = new Int32Array(width);
    const pigmentX = new Int32Array(width);
    for (let x = 0;x<width;x++) {
      const u = (x+.5)/width;
      pigmentX[x] = (u*383)|0;
      fibre[x] = .68*Math.sin(u*31+phase)+.44*Math.sin(u*73+phase);
      xIndex[x] = Math.imul((u*2297)|0, 374761393);
    }
    for (let y = 0;y<height;y++) {
      const v = (y+.5)/height;
      const rowNoise = Math.imul((v*1531)|0, 668265263)^grit;
      const pigmentY = ((v*257)|0)*383;
      const fibres = .58*Math.cos(v*33+phase)+.33*Math.sin(v*61+phase);
      let source = y*2*sw;
      for (let x = 0;x<width;x++, source+=2) {
        const a = palette[pigments[source]], b = palette[pigments[source+1]];
        const c = palette[pigments[source+sw]], d = palette[pigments[source+sw+1]];
        let hash = rowNoise^xIndex[x];
        hash = Math.imul(hash^(hash>>>13), 1274126177);
        const grain = (((hash>>>23)/511)-.5)*6.5 + fibre[x]+fibres+density[pigmentY+pigmentX[x]]*densityStrength;
        const r = Math.min(255, ((a[0]+b[0]+c[0]+d[0])*.25 + grain + .5) | 0);
        const g = Math.min(255, ((a[1]+b[1]+c[1]+d[1])*.25 + grain + .5) | 0);
        const blue = Math.min(255, ((a[2]+b[2]+c[2]+d[2])*.25 + grain + .5) | 0);
        image[y*width+x] = (0xff000000 | blue<<16 | g<<8 | r)>>>0;
      }
    }
    return image;
  }
  return {presets, render};
});

(function () {
  'use strict';

  const TAU = Math.PI * 2;

  function random(seed) {
    let value = seed >>> 0;
    return function () {
      value += 0x6d2b79f5;
      let n = Math.imul(value ^ (value >>> 15), 1 | value);
      n ^= n + Math.imul(n ^ (n >>> 7), 61 | n);
      return ((n ^ (n >>> 14)) >>> 0) / 4294967296;
    };
  }

  function setup(ctx) {
    ctx.save();
    ctx.fillStyle = '#000';
    ctx.strokeStyle = '#000';
    ctx.lineJoin = 'round';
    ctx.lineCap = 'round';
  }

  function path(ctx, points) {
    ctx.beginPath();
    ctx.moveTo(points[0][0], points[0][1]);
    for (let i = 1; i < points.length; i++) ctx.lineTo(points[i][0], points[i][1]);
  }

  function polygon(ctx, points) {
    path(ctx, points);
    ctx.closePath();
    ctx.fill();
  }

  function line(ctx, points, weight) {
    path(ctx, points);
    ctx.lineWidth = weight;
    ctx.stroke();
  }

  function skyline(anchors, roughness, rng) {
    const points = [anchors[0]];
    for (let i = 1; i < anchors.length; i++) {
      const [x0, y0] = anchors[i - 1];
      const [x1, y1] = anchors[i];
      const count = Math.max(2, Math.round((x1 - x0) / 5));
      let offset = 0;
      for (let j = 1; j <= count; j++) {
        const t = j / count;
        offset = offset * 0.4 + (rng() - 0.5) * roughness;
        points.push([x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + Math.sin(Math.PI * t) * offset]);
      }
    }
    return points;
  }

  function band(ctx, upper, lower) {
    polygon(ctx, upper.concat(lower.slice().reverse()));
  }

  function clipPolygon(ctx, points) {
    path(ctx, points);
    ctx.closePath();
    ctx.clip();
  }

  function crescentCut(ctx, x, y, endX, endY, bow, thickness) {
    const mx = (x + endX) / 2;
    const my = (y + endY) / 2 + bow;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.quadraticCurveTo(mx, my - thickness, endX, endY);
    ctx.quadraticCurveTo(mx, my + thickness, x, y);
    ctx.fill();
  }

  // Vary the length and spacing of the individual knife cuts along a rock face.
  function engraveFace(ctx, shape, tilt, rng, count) {
    ctx.save();
    clipPolygon(ctx, shape);
    ctx.globalCompositeOperation = 'destination-out';
    const xValues = shape.map(p => p[0]);
    const yValues = shape.map(p => p[1]);
    const xMin = Math.min(...xValues), xMax = Math.max(...xValues);
    const yMin = Math.min(...yValues), yMax = Math.max(...yValues);
    for (let i = 0; i < count; i++) {
      const x = xMin + (xMax - xMin) * rng();
      const y = yMin + (yMax - yMin) * rng();
      const length = 8 + 60 * rng() ** 2;
      const slant = tilt * (0.78 + 0.5 * rng());
      crescentCut(ctx, x, y, x + length * slant, y + length, -4 * rng(), 0.55 + rng() * 1.6);
      if (i % 5 === 0) crescentCut(ctx, x + 4, y - 1, x + 4 + length * slant * 0.62, y + length * 0.62, -2, 0.85);
    }
    ctx.restore();
  }

  const foot = [[0, 670], [600, 670]];

  function ridge(ctx, plate, seed = 1) {
    setup(ctx);
    const rng = random(seed * 1987 + 449);
    const apex = 177 + Math.round((rng() - 0.5) * 28);
    const summit = 137 + Math.round(rng() * 23);
    const farApex = 477 + Math.round((rng() - 0.5) * 28);
    const farSummit = 186 + Math.round(rng() * 15);
    const anchors = [[0, 328], [48, 280], [59, 288], [84, 252], [102, 269], [143, 210],
      [150, 211], [apex, summit], [apex + 33, 188], [apex + 40, 185], [246, 244],
      [265, 229], [310, 268], [325, 262], [352, 293], [399, 244], [414, 251],
      [farApex, farSummit], [farApex + 16, farSummit + 24], [508, 202], [539, 241], [560, 230], [600, 267]];
    const high = skyline(anchors, 9, rng);
    const mid = skyline([[0, 357], [55, 363], [136, 396], [189, 386], [256, 426], [287, 412],
      [358, 374], [403, 361], [480, 305], [512, 311], [570, 272], [600, 282]], 7, rng);
    const fore = skyline([[0, 433], [58, 419], [112, 440], [166, 456], [209, 483], [263, 469],
      [326, 494], [395, 464], [450, 458], [495, 433], [542, 426], [600, 392]], 5, rng);
    const faces = [
      [[0, 328], [48, 280], [59, 288], [37, 330], [57, 328], [0, 366]],
      [[84, 252], [102, 269], [89, 292], [96, 294], [52, 328], [62, 302]],
      [[apex, summit], [apex + 33, 188], [apex + 40, 185], [246, 244], [265, 229], [310, 268],
        [325, 262], [352, 293], [264, 349], [299, 302], [243, 330], [254, 302], [194, 345],
        [210, 312], [177, 334], [198, 285], [171, 299], [187, 260], [164, 273], [185, 218], [170, 232], [179, 193]],
      [[399, 244], [414, 251], [392, 282], [366, 295]],
      [[farApex, farSummit], [farApex + 16, farSummit + 24], [508, 202], [539, 241], [560, 230],
        [600, 267], [600, 281], [545, 266], [496, 297], [510, 272], [451, 308], [471, 268],
        [435, 284], [456, 243], [443, 252], [farApex - 2, farSummit + 21]]
    ];

    if (plate === 0) {
      band(ctx, high, fore);
      ctx.save();
      clipPolygon(ctx, high.concat(fore.slice().reverse()));
      ctx.globalCompositeOperation = 'destination-out';
      // Long, pale couloirs travel downhill from the summit.
      for (const [x, y, run, drop] of [[apex, summit + 3, -78, 151], [farApex - 2, farSummit + 4, -60, 114], [85, 254, -61, 89]]) {
        for (let i = 0; i < 14; i++) {
          const offset = i * 2.8;
          const len = 0.32 + 0.68 * rng();
          crescentCut(ctx, x - offset, y + offset * 1.75, x - offset + run * len, y + offset * 1.75 + drop * len, 5 + 9 * rng(), 0.8 + 2.2 * rng());
        }
      }
      for (let i = 0; i < 105; i++) {
        const x = rng() * 600;
        const y = 230 + rng() * 221;
        crescentCut(ctx, x, y, x - 4 - rng() * 20, y + 4 + rng() * 19, 3, 0.7 + rng() * 1.2);
      }
      ctx.restore();
    }

    if (plate === 1) {
      ctx.save();
      clipPolygon(ctx, [[0, -2], [600, -2]].concat(high.slice().reverse()));
      const mx = 366 + (rng() - 0.5) * 32, my = 157 + (rng() - 0.5) * 19;
      const radius = 102 + rng() * 10;
      ctx.beginPath();
      ctx.arc(mx, my, radius, 0, TAU);
      ctx.fill();
      ctx.restore();
      band(ctx, mid, fore);
      ctx.save();
      clipPolygon(ctx, mid.concat(fore.slice().reverse()));
      ctx.globalCompositeOperation = 'destination-out';
      for (let row = 0; row < 44; row++) {
        const base = 264 + row * 6;
        let start = -80 - rng() * 60;
        while (start < 640) {
          const run = 8 + 55 * rng() ** 1.4;
          const level = x => base - x * 0.24 + 9 * Math.sin(x / 78 + row / 16);
          crescentCut(ctx, start, level(start), start + run, level(start + run), 2, 0.55 + rng() * 1.6);
          start += run + 9 + 30 * rng();
        }
      }
      ctx.restore();
    }

    if (plate === 2) {
      for (const face of faces) {
        polygon(ctx, face);
        engraveFace(ctx, face, 0.36, rng, face.length > 8 ? 490 : 128);
      }
      // A few discrete ridgelines lift the lit side out of the ochre plane.
      for (const [x, y, run, drop] of [[apex - 6, summit + 23, -88, 148], [farApex - 12, farSummit + 31, -76, 87], [137, 236, -65, 101]]) {
        for (let i = 0; i < 20; i++) {
          const t = rng();
          const dx = x + run * t - rng() * 19;
          const dy = y + drop * t + rng() * 10;
          const length = 5 + 19 * rng();
          crescentCut(ctx, dx, dy, dx - length * 0.73, dy + length, 3, 0.65 + rng() * 1.2);
        }
      }
      band(ctx, fore, foot);
      ctx.save();
      clipPolygon(ctx, fore.concat(foot.slice().reverse()));
      ctx.globalCompositeOperation = 'destination-out';
      // Interrupted ribbons of contour bend through the valley.
      for (let row = 0; row < 47; row++) {
        const level = x => 384 + row * 6.8 + 43 * Math.sin(x / 138 + row * 0.027 - 0.85) + 12 * Math.sin(x / 55);
        let start = -70 - rng() * 40;
        while (start < 640) {
          const run = 8 + 70 * rng() ** 1.35;
          const end = start + run, center = (start + end) / 2;
          const curve = 2 * level(center) - level(start) - level(end);
          crescentCut(ctx, start, level(start), end, level(end), curve, 0.75 + rng() * 1.4);
          start = end + 5 + rng() * 35;
        }
      }
      // The river narrows to a point beyond the last saddle.
      ctx.beginPath();
      ctx.moveTo(368, 474);
      ctx.bezierCurveTo(335, 493, 409, 496, 361, 513);
      ctx.bezierCurveTo(306, 532, 236, 524, 215, 553);
      ctx.bezierCurveTo(205, 574, 338, 562, 315, 588);
      ctx.bezierCurveTo(292, 614, 169, 620, 143, 660);
      ctx.lineTo(188, 660);
      ctx.bezierCurveTo(207, 636, 318, 616, 332, 590);
      ctx.bezierCurveTo(346, 558, 219, 568, 227, 552);
      ctx.bezierCurveTo(241, 531, 327, 530, 367, 514);
      ctx.bezierCurveTo(413, 495, 344, 493, 368, 474);
      ctx.fill();
      ctx.restore();
    }
    ctx.restore();
  }

  function leafPoint(t, radius, span, variation) {
    const angle = t * span;
    const scallop = 0.027 * Math.sin(t * 20 + variation) + 0.016 * Math.sin(t * 39 - variation);
    const fork = 0.32 * Math.exp(-Math.abs(t - 0.04 * Math.sin(variation)) * 13);
    const smallerFork = 0.09 * Math.exp(-Math.abs(t + 0.47) * 25);
    const side = 1 - 0.23 * Math.abs(t) ** 2.2;
    const r = radius * (side + scallop - fork - smallerFork + 0.035 * t * Math.sin(variation));
    return [Math.sin(angle) * r, -Math.cos(angle) * r];
  }

  function ginkgoLeaf(ctx, leaf, rng) {
    const [x, y, rotation, radius, span] = leaf;
    const variation = rng() * TAU;
    ctx.save();
    const cosine = Math.cos(rotation), sine = Math.sin(rotation);
    const position = (u, v) => [x + u * cosine - v * sine, y + u * sine + v * cosine];
    const move = (u, v) => ctx.moveTo(...position(u, v));
    const edge = (u, v) => ctx.lineTo(...position(u, v));
    const cubic = (a, b, c, d, e, f) => ctx.bezierCurveTo(...position(a, b), ...position(c, d), ...position(e, f));
    const quadratic = (a, b, c, d) => ctx.quadraticCurveTo(...position(a, b), ...position(c, d));
    const crown = [];
    for (let i = 0; i <= 144; i++) crown.push(leafPoint(i / 72 - 1, radius, span, variation));
    const l = crown[0], r = crown[crown.length - 1];
    ctx.beginPath();
    move(0, 0);
    cubic(-radius * 0.12, -radius * 0.24, l[0] * 0.85, l[1] + radius * 0.16, l[0], l[1]);
    for (const [cx, cy] of crown) edge(cx, cy);
    cubic(r[0] * 0.85, r[1] + radius * 0.13, radius * 0.12, -radius * 0.23, 0, 0);
    ctx.fill();
    ctx.globalCompositeOperation = 'destination-out';
    const count = Math.round(radius / 5.5);
    for (let i = 1; i < count; i++) {
      const t = -1 + (i + (rng() - 0.5) * 0.3) * 2 / count;
      const [cx, cy] = leafPoint(t, radius, span, variation);
      const origin = 0.04 + rng() * 0.12;
      const reach = 0.92 + rng() * 0.065;
      const bow = 9 * Math.sin(t * 2.6 + variation) * radius / 165;
      const bend = t * 12 * radius / 165;
      ctx.beginPath();
      move(cx * origin * 0.6, cy * origin);
      cubic(cx * 0.24 - bend, cy * 0.25, cx * 0.64 + bow, cy * 0.73, cx * reach, cy * reach);
      const breadth = (i % 3 === 0 ? 2.7 : 1.6) * radius / 165;
      const nx = -cy / radius * breadth, ny = cx / radius * breadth;
      cubic(cx * 0.64 + bow + nx, cy * 0.73 + ny, cx * 0.24 - bend + nx, cy * 0.25 + ny, cx * origin * 0.6, cy * origin);
      ctx.fill();
      if (i % 3 !== 1) {
        const [sx, sy] = leafPoint(t + 0.97 / count, radius, span, variation);
        ctx.beginPath();
        move(cx * 0.45 + bow * 0.26 - bend * 0.35, cy * 0.48);
        quadratic(cx * 0.68 + bow, cy * 0.75, sx * reach, sy * reach);
        quadratic(cx * 0.68 + bow + nx * 0.85, cy * 0.75 + ny * 0.85, cx * 0.45 + bow * 0.26 - bend * 0.35, cy * 0.48);
        ctx.fill();
      }
    }
    ctx.restore();
  }

  function petiole(ctx, node, end, bend) {
    const [x, y] = node, [ex, ey] = end;
    const mx = (x + ex) / 2 + bend, my = (y + ey) / 2 + 10;
    ctx.beginPath();
    ctx.moveTo(x - 2.5, y);
    ctx.quadraticCurveTo(mx - 1, my, ex - 1, ey - 1);
    ctx.lineTo(ex + 1, ey - 1);
    ctx.quadraticCurveTo(mx + 2, my, x + 2.5, y);
    ctx.fill();
  }

  function ginkgo(ctx, plate, seed = 1) {
    setup(ctx);
    const rng = random(seed * 6211 + 725);
    const leaves = [
      { ink: 0, form: [364, 239, 0.62, 206, 1.29], node: [300, 312], bend: 18 },
      { ink: 1, form: [244, 271, -0.63, 212, 1.28], node: [286, 331], bend: -16 },
      { ink: 0, form: [222, 466, -0.98, 174, 1.28], node: [265, 515], bend: -12 },
      { ink: 2, form: [352, 400, 0.65, 191, 1.22], node: [262, 464], bend: 19 },
      { ink: 1, form: [335, 557, 1.12, 170, 1.26], node: [286, 603], bend: 18 },
      { ink: 2, form: [236, 589, -1.14, 128, 1.29], node: [300, 629], bend: -20 }
    ];

    if (plate === 2) {
      ctx.beginPath();
      ctx.moveTo(316, 654);
      ctx.bezierCurveTo(278, 589, 251, 532, 256, 458);
      ctx.bezierCurveTo(259, 400, 276, 340, 296, 308);
      ctx.bezierCurveTo(310, 282, 321, 253, 320, 228);
      ctx.bezierCurveTo(324, 253, 314, 284, 300, 310);
      ctx.bezierCurveTo(283, 349, 265, 407, 263, 458);
      ctx.bezierCurveTo(259, 529, 290, 598, 327, 654);
      ctx.fill();
      // Fine fissures and swollen nodes give the twig its woody character.
      ctx.save();
      ctx.globalCompositeOperation = 'destination-out';
      line(ctx, [[315, 642], [303, 620], [290, 594]], 1.1);
      line(ctx, [[270, 541], [265, 518], [262, 495]], 0.9);
      line(ctx, [[267, 409], [272, 389], [277, 369]], 0.8);
      ctx.restore();
    }
    for (const leaf of leaves) {
      const form = leaf.form.slice();
      form[0] += (rng() - 0.5) * 10;
      form[1] += (rng() - 0.5) * 10;
      form[2] += (rng() - 0.5) * 0.15;
      form[3] *= 0.97 + rng() * 0.06;
      const engraving = random(Math.floor(rng() * 0xffffffff));
      if (leaf.ink !== plate) continue;
      petiole(ctx, leaf.node, form, leaf.bend);
      ginkgoLeaf(ctx, form, engraving);
    }
    ctx.restore();
  }

  window.OtherArtworks = { ridge, ginkgo };
})();

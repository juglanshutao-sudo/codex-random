/* Original cut-paper fish. Every curve is sampled before its points are reflected. */
(function (scope) {
  const parts = [
    [
      "tail",
      [-0.35, -0.03],
      [
        [-0.62, -0.21, -0.91, -0.52, -0.89, -0.69],
        [-0.55, -0.58, -0.29, -0.31, -0.25, -0.18],
        [-0.4, 0.1, -0.49, 0.38, -0.91, 0.56],
        [-0.89, 0.3, -0.69, 0.06, -0.35, -0.03],
      ],
    ],
    [
      "fin",
      [-0.19, -0.14],
      [
        [-0.3, -0.48, -0.16, -0.77, 0.03, -0.89],
        [0.11, -0.78, 0.23, -0.71, 0.45, -0.74],
        [0.38, -0.47, 0.18, -0.28, -0.19, -0.14],
      ],
    ],
    [
      "fin",
      [-0.21, 0.16],
      [
        [0.1, 0.33, 0.14, 0.6, -0.01, 0.83],
        [-0.09, 0.61, -0.35, 0.58, -0.47, 0.42],
        [-0.43, 0.31, -0.35, 0.25, -0.21, 0.16],
      ],
    ],
    [
      "body",
      [-0.5, -0.06],
      [
        [-0.13, -0.26, 0.02, -0.51, 0.4, -0.49],
        [0.64, -0.49, 0.88, -0.32, 0.99, -0.13],
        [0.86, 0.02, 0.71, 0.15, 0.43, 0.23],
        [0.05, 0.34, -0.19, 0.13, -0.5, 0.07],
        [-0.43, 0.02, -0.46, -0.01, -0.5, -0.06],
      ],
    ],
    [
      "light",
      [-0.39, 0.031],
      [
        [-0.04, 0.018, 0.24, 0.025, 0.52, -0.096],
        [0.43, 0.075, 0.05, 0.19, -0.39, 0.031],
      ],
    ],
    [
      "ink",
      [0.48, -0.43],
      [
        [0.37, -0.29, 0.39, -0.13, 0.53, 0.12],
        [0.34, -0.04, 0.29, -0.28, 0.48, -0.43],
      ],
    ],
    [
      "eye",
      [0.72, -0.34],
      [
        [0.85, -0.36, 0.91, -0.23, 0.79, -0.18],
        [0.66, -0.14, 0.61, -0.28, 0.72, -0.34],
      ],
    ],
    [
      "ink",
      [0.756, -0.314],
      [
        [0.819, -0.325, 0.858, -0.252, 0.797, -0.227],
        [0.73, -0.206, 0.704, -0.279, 0.756, -0.314],
      ],
    ],
    [
      "ink",
      [0.945, -0.145],
      [
        [0.909, -0.113, 0.849, -0.099, 0.815, -0.106],
        [0.86, -0.096, 0.925, -0.076, 0.945, -0.145],
      ],
    ],
  ];
  for (let i = 0; i < 4; i++) {
    const k = i * 0.087;
    parts.push([
      "ink",
      [-0.22 + k, -0.26 - k * 0.43],
      [
        [
          -0.11 + k,
          -0.23 - k * 0.43,
          -0.01 + k,
          -0.2 - k * 0.43,
          0.022 + k,
          -0.139 - k * 0.43,
        ],
        [
          -0.026 + k,
          -0.16 - k * 0.43,
          -0.18 + k,
          -0.194 - k * 0.43,
          -0.22 + k,
          -0.26 - k * 0.43,
        ],
      ],
    ]);
  }
  for (const [x, y, endX, endY] of [
    [-0.85, -0.62, -0.36, -0.139],
    [-0.76, -0.42, -0.39, -0.087],
    [-0.86, 0.49, -0.39, 0.08],
    [-0.73, 0.29, -0.4, 0.05],
    [-0.013, -0.8, -0.08, -0.39],
    [0.143, -0.68, 0.047, -0.43],
    [0.32, -0.69, 0.174, -0.46],
    [-0.24, 0.37, -0.04, 0.72],
  ]) {
    const h = (x + endX) / 2,
      v = (y + endY) / 2;
    parts.push([
      "ink",
      [x, y],
      [
        [h, v - 0.026, h + 0.08, v + 0.011, endX, endY],
        [h + 0.06, v + 0.025, h, v + 0.012, x, y],
      ],
    ]);
  }
  const anchors = [
    [-0.81, -0.5],
    [0.7, -0.25],
    [-0.08, 0.61],
  ];
  function samples(detail) {
    return parts.map(([ink, start, segments]) => {
      const points = [start];
      let p = start;
      for (const [ax, ay, bx, by, x, y] of segments) {
        for (let n = 1; n <= detail; n++) {
          const t = n / detail,
            s = 1 - t;
          points.push([
            s * s * s * p[0] +
              3 * s * s * t * ax +
              3 * s * t * t * bx +
              t * t * t * x,
            s * s * s * p[1] +
              3 * s * s * t * ay +
              3 * s * t * t * by +
              t * t * t * y,
          ]);
        }
        p = [x, y];
      }
      return { ink, points };
    });
  }
  function deform([x, y], offsets) {
    let u = x,
      v = y;
    anchors.forEach(([ax, ay], i) => {
      const weight = Math.exp(-((x - ax) ** 2 + (y - ay) ** 2) * 4);
      u += weight * offsets[i][0];
      v += weight * offsets[i][1];
    });
    return [u, v];
  }
  // Build an ink outline in master coordinates before applying the nonlinear map.
  function outline(points, width = 0.038) {
    if (points.length === 1) {
      return Array.from({ length: 12 }, (_, i) => [
        points[0][0] + width * Math.cos((i * Math.PI) / 6),
        points[0][1] + width * Math.sin((i * Math.PI) / 6),
      ]);
    }
    const left = [],
      right = [];
    for (let i = 0; i < points.length; i++) {
      const [ax, ay] = points[Math.max(0, i - 1)],
        [bx, by] = points[Math.min(points.length - 1, i + 1)];
      const d = Math.hypot(bx - ax, by - ay) || 1,
        dx = (-(by - ay) * width) / d,
        dy = ((bx - ax) * width) / d;
      left.push([points[i][0] + dx, points[i][1] + dy]);
      right.push([points[i][0] - dx, points[i][1] - dy]);
    }
    return left.concat(right.reverse());
  }
  scope.CutMotif = { samples, anchors, deform, outline };
})(globalThis);

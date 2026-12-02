// Original miniature stage sets on a 400 × 75 drafting grid.
const ink = "#201e26";
function tools(ctx) {
  const rect = (x, y, w, h, color) => {
    ctx.fillStyle = color;
    ctx.fillRect(x, y, w, h);
  };
  const poly = (points, color) => {
    ctx.fillStyle = color;
    ctx.beginPath();
    points.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
    ctx.closePath();
    ctx.fill();
  };
  const oval = (x, y, rx, ry, color) => {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.ellipse(x, y, rx, ry, 0, 0, 2 * Math.PI);
    ctx.fill();
  };
  const light = (x, y, r, color) => {
    const glow = ctx.createRadialGradient(x, y, 0, x, y, r);
    glow.addColorStop(0, color);
    glow.addColorStop(1, "transparent");
    rect(x - r, y - r, 2 * r, 2 * r, glow);
  };
  const line = (x, y, x2, y2, color, width = 1) => {
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x2, y2);
    ctx.stroke();
  };
  return { rect, poly, oval, light, line };
}

function projector({ rect, poly, oval, light, line }) {
  rect(0, 0, 400, 75, "#313946");
  for (let x = 8; x < 400; x += 22) {
    rect(x, 0, 1, 65, "#404754");
  }
  rect(10, 13, 95, 45, "#171f2b");
  for (let x = 14; x < 100; x += 19) {
    rect(x, 17, 15, 37, "#43566a");
    for (let j = 0; j < 4; j++)
      rect(x + ((j * 7) % 13), 21 + j * 6, 1, 1, "#a6b1b0");
  }
  rect(113, 41, 52, 23, "#262731");
  rect(117, 44, 42, 1, "#7b6c62");
  for (let x = 119; x < 160; x += 6) rect(x, 49, 3, 10, "#534d4b");
  rect(170, 61, 69, 5, ink);
  poly(
    [
      [186, 61],
      [192, 39],
      [196, 39],
      [193, 62],
    ],
    "#26242a",
  );
  poly(
    [
      [224, 62],
      [214, 36],
      [210, 37],
      [216, 62],
    ],
    "#26242a",
  );
  rect(182, 31, 35, 16, "#776759");
  rect(188, 34, 23, 8, "#302c31");
  for (const [x, y] of [
    [187, 21],
    [210, 17],
  ]) {
    oval(x, y, 12, 12, "#a49275");
    oval(x, y, 10, 10, "#645c55");
    oval(x, y, 2, 2, "#ccc4a2");
    for (let a = 0; a < 5; a++)
      oval(
        x + 6 * Math.cos(a * 1.257),
        y + 6 * Math.sin(a * 1.257),
        2.6,
        2.6,
        "#282a31",
      );
  }
  rect(217, 33, 10, 6, "#d2b179");
  poly(
    [
      [226, 34],
      [389, 5],
      [389, 67],
      [226, 38],
    ],
    "rgba(235,205,137,.16)",
  );
  light(234, 36, 27, "rgba(239,203,127,.35)");
  rect(296, 13, 73, 46, "#272830");
  rect(300, 17, 65, 37, "#727976");
  rect(302, 19, 61, 33, "#939187");
  for (let k = 0; k < 5; k++)
    line(305 + k * 11, 47, 311 + k * 10, 36, "#858580");
}

function stage({ rect, poly, oval, light, line }) {
  rect(0, 0, 400, 75, "#323949");
  rect(50, 9, 300, 52, "#414858");
  for (let x = 65; x <= 335; x += 29) rect(x, 11, 2, 52, "#414354");
  for (const left of [true, false]) {
    const at = (x) => (left ? x : 400 - x);
    poly(
      [
        [at(0), 0],
        [at(80), 0],
        [at(63), 22],
        [at(35), 47],
        [at(52), 67],
        [at(0), 67],
      ],
      "#813f46",
    );
    for (let i = 1; i < 6; i++)
      poly(
        [
          [at(i * 12), 0],
          [at(i * 12 + 6), 0],
          [at(27 + i * 2), 43],
          [at(21 + i * 2), 42],
        ],
        i % 2 ? "#a05756" : "#56343e",
      );
    line(at(19), 42, at(43), 45, "#dda36e", 2);
  }
  for (const x of [127, 253]) {
    line(x, 0, x, 8, "#aa9381", 1.5);
    rect(x - 5, 7, 10, 6, "#d7b27a");
    poly(
      [
        [x - 2, 14],
        [x + 3, 14],
        [x + 40, 63],
        [x - 30, 63],
      ],
      "rgba(241,209,146,.10)",
    );
    light(x, 15, 24, "rgba(229,196,130,.18)");
  }
  // Grand piano, open lid and adjustable bench.
  poly(
    [
      [148, 38],
      [194, 23],
      [202, 24],
      [151, 41],
    ],
    "#171b23",
  );
  line(191, 27, 191, 41, "#b39468");
  rect(149, 40, 46, 8, "#181c25");
  oval(194, 43, 13, 5, "#171b24");
  rect(148, 42, 14, 2, "#c9bd9d");
  for (const x of [151, 187, 200]) {
    line(x, 47, x - 2, 62, "#181b21", 2.5);
    oval(x - 2, 63, 2, 1, "#b49364");
  }
  rect(134, 49, 13, 4, "#9a6555");
  rect(136, 53, 2, 10, ink);
  rect(144, 53, 2, 10, ink);
  line(255, 37, 255, 63, "#24242b", 2);
  line(248, 35, 262, 32, "#c8b194", 2);
  line(255, 59, 248, 63, "#24242b");
  line(255, 59, 263, 63, "#24242b");
  rect(52, 64, 296, 2, "#b18468");
}

function wardrobe({ rect, poly, oval, light, line }) {
  rect(0, 0, 400, 75, "#445b55");
  rect(0, 47, 400, 18, "#334b47");
  for (let x = 8; x < 400; x += 23) {
    rect(x, 0, 1, 45, "#516860");
    rect(x + 3, 51, 17, 10, "#3e5550");
  }
  rect(13, 12, 58, 43, "#806e56");
  rect(16, 15, 52, 37, "#27383b");
  for (let x = 19; x < 65; x += 9) {
    rect(x, 18, 5, 14, "#a08a63");
    rect(x, 37, 7, 12, "#716d60");
  }
  line(94, 14, 220, 14, "#b8a184", 2);
  line(96, 14, 96, 63, ink, 2);
  line(218, 14, 218, 63, ink, 2);
  const dresses = [
    "#ae7963",
    "#b98978",
    "#a79064",
    "#6d8795",
    "#9e6068",
    "#b39567",
  ];
  dresses.forEach((c, i) => {
    const x = 103 + i * 18;
    line(x + 6, 15, x + 6, 19, "#d6c498");
    poly(
      [
        [x + 5, 19],
        [x - 1, 24],
        [x - 2, 30],
        [x + 2, 32],
        [x + 3, 28],
        [x, 53 + (i % 3) * 2],
        [x + 14, 55],
        [x + 11, 29],
        [x + 15, 31],
        [x + 17, 25],
        [x + 9, 19],
      ],
      c,
    );
    line(x + 7, 25, x + 5, 49, "rgba(45,43,43,.27)");
  });
  rect(251, 42, 57, 5, "#a78969");
  rect(254, 47, 3, 17, ink);
  rect(303, 47, 3, 17, ink);
  rect(266, 35, 23, 6, ink);
  rect(268, 28, 6, 10, ink);
  oval(279, 29, 11, 3, "#333037");
  rect(284, 30, 2, 8, ink);
  oval(338, 22, 5, 6, "#aa9676");
  poly(
    [
      [333, 26],
      [343, 26],
      [348, 34],
      [342, 42],
      [348, 52],
      [328, 52],
      [334, 41],
      [329, 34],
    ],
    "#ba9d7a",
  );
  line(338, 51, 338, 63, ink, 2);
  line(331, 63, 345, 63, ink, 2);
  light(275, 11, 35, "rgba(235,204,145,.16)");
}

function lobby({ rect, poly, oval, light, line }) {
  rect(0, 0, 400, 75, "#71524c");
  rect(0, 46, 400, 18, "#483939");
  for (let x = 5; x < 399; x += 17) {
    rect(x, 2, 1, 44, "#806058");
    rect(x, 49, 11, 10, "#594441");
  }
  for (let x of [45, 355]) {
    rect(x - 12, 14, 24, 32, "#b08a62");
    rect(x - 10, 16, 20, 28, "#554347");
    poly(
      [
        [x - 9, 41],
        [x - 3, 23],
        [x + 8, 37],
        [x + 8, 42],
      ],
      "#ad7663",
    );
    rect(x - 6, 20, 12, 1, "#d0b480");
  }
  for (let x of [98, 292]) {
    rect(x - 1, 25, 2, 10, "#c09f73");
    poly(
      [
        [x - 7, 17],
        [x + 7, 17],
        [x + 4, 26],
        [x - 4, 26],
      ],
      "#e4bb80",
    );
    light(x, 19, 28, "rgba(255,207,117,.24)");
  }
  // Paired Deco doors under the fanlight.
  oval(194, 26, 37, 20, "#b29470");
  rect(157, 25, 74, 38, "#ac8b68");
  oval(194, 26, 33, 16, "#4a5659");
  rect(161, 25, 66, 38, "#394749");
  for (let i = 0; i < 9; i++) {
    const a = Math.PI + (i * Math.PI) / 8;
    line(
      194,
      26,
      194 + 32 * Math.cos(a),
      26 + 15 * Math.sin(a),
      "#b39b78",
      1.4,
    );
  }
  rect(161, 26, 66, 2, "#b39b78");
  rect(193, 26, 2, 37, "#b39b78");
  for (let x of [165, 198]) {
    rect(x, 30, 25, 25, "#617071");
    line(x + 4, 50, x + 17, 34, "#708082");
  }
  rect(189, 43, 1, 6, "#e6c58d");
  rect(198, 43, 1, 6, "#e6c58d");
  poly(
    [
      [175, 63],
      [211, 63],
      [227, 70],
      [158, 70],
    ],
    "#9a5751",
  );
}

export function drawRoom(canvas, floor) {
  const ctx = canvas.getContext("2d");
  canvas.width = 800;
  canvas.height = 150;
  ctx.scale(2, 2);
  const kit = tools(ctx);
  [null, lobby, wardrobe, stage, projector][floor](kit);
  kit.rect(0, 65, 400, 10, "#453d3b");
  kit.rect(0, 65, 400, 2, "#95826d");
  for (let x = 6; x < 425; x += 23) kit.line(x, 68, x - 8, 75, "#5e5045");
  kit.rect(0, 0, 400, 3, "#232831");
}

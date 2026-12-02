// Original pen drawing. Coordinates are in the plate's own units for offline rendering.
function drawHouse() {
  const c = document.querySelector("#house").getContext("2d");
  const ink = "#c5bc92";
  c.scale(2, 2);
  c.strokeStyle = ink;
  c.fillStyle = ink;
  c.lineWidth = 0.85;
  const line = (points, width = 0.85) => {
    c.lineWidth = width;
    c.beginPath();
    points.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y)));
    c.stroke();
  };
  const rect = (x, y, w, h) => c.strokeRect(x, y, w, h);
  const circle = (x, y, r) => {
    c.beginPath();
    c.arc(x, y, r, 0, Math.PI * 2);
    c.stroke();
  };
  let seed = 3421;
  const random = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967296;
  };
  // Street, two low wings, and the clock gable.
  line(
    [
      [12, 146],
      [54, 145],
      [105, 146],
      [210, 145],
      [305, 144],
    ],
    1.4,
  );
  line([
    [45, 143],
    [45, 91],
    [76, 66],
    [114, 66],
    [114, 144],
  ]);
  line([
    [44, 90],
    [115, 90],
  ]);
  line([
    [49, 85],
    [115, 85],
  ]);
  line([
    [205, 143],
    [205, 75],
    [235, 76],
    [269, 97],
    [269, 143],
  ]);
  line([
    [204, 96],
    [269, 96],
  ]);
  line([
    [205, 91],
    [261, 91],
  ]);
  line(
    [
      [107, 144],
      [107, 65],
      [157, 30],
      [209, 65],
      [209, 144],
    ],
    1.5,
  );
  line(
    [
      [102, 65],
      [157, 25],
      [214, 64],
      [212, 68],
      [157, 32],
      [105, 69],
    ],
    1.3,
  );
  line([
    [117, 67],
    [157, 39],
    [198, 67],
    [117, 67],
  ]);
  line([
    [108, 74],
    [209, 74],
  ]);
  line([
    [108, 78],
    [209, 78],
  ]);
  circle(157, 57, 7);
  line([
    [157, 52],
    [157, 57],
    [161, 58],
  ]);
  for (const [x, y, h] of [
    [55, 100, 26],
    [82, 100, 26],
    [118, 92, 32],
    [181, 92, 32],
    [219, 104, 22],
    [242, 104, 22],
  ]) {
    rect(x, y, 13, h);
    rect(x + 2, y + 2, 9, h - 4);
    line([
      [x + 6.5, y + 2],
      [x + 6.5, y + h - 2],
    ]);
    line([
      [x + 2, y + h * 0.45],
      [x + 11, y + h * 0.45],
    ]);
    line(
      [
        [x - 2, y + h + 1],
        [x + 15, y + h + 1],
      ],
      1.4,
    );
  }
  rect(145, 90, 25, 53);
  rect(148, 95, 19, 46);
  line([
    [157, 95],
    [157, 140],
  ]);
  line([
    [142, 90],
    [173, 90],
  ]);
  line([
    [147, 143],
    [141, 147],
  ]);
  line([
    [167, 143],
    [174, 147],
  ]);
  for (let i = 0; i < 60; i++) {
    const x = 48 + random() * 62,
      y = 69 + random() * 15;
    if (x + y >= 137)
      line(
        [
          [x, y],
          [x + 4, y - 4],
        ],
        0.35,
      );
  }
  for (let i = 0; i < 94; i++) {
    const x = 109 + random() * 97,
      y = 79 + random() * 62;
    if (
      !(
        ((x > 115 && x < 134) ||
          (x > 143 && x < 172) ||
          (x > 178 && x < 198)) &&
        y > 90
      )
    )
      line(
        [
          [x, y],
          [x + random() * 3 + 1, y],
        ],
        0.38,
      );
  }
  for (let i = 0; i < 90; i++) {
    const x = 18 + random() * 275,
      y = 146 + random() * 9;
    line(
      [
        [x, y],
        [x + 2 + random() * 10, y - 0.5],
      ],
      0.3,
    );
  }
  line([
    [23, 141],
    [23, 83],
    [29, 81],
    [29, 87],
    [23, 87],
  ]);
  line(
    [
      [281, 143],
      [281, 96],
      [292, 95],
    ],
    0.9,
  );
  // Postmark in the sky, echoing the source of the documents.
  c.save();
  c.translate(246, 39);
  c.rotate(-0.23);
  circle(0, 0, 21);
  circle(0, 0, 18);
  line(
    [
      [-16, -4],
      [16, -4],
    ],
    0.5,
  );
  line(
    [
      [-16, 7],
      [16, 7],
    ],
    0.5,
  );
  c.font = "bold 8px monospace";
  c.textAlign = "center";
  c.fillText("18 JUN", 0, 3);
  c.font = "5px monospace";
  c.fillText("BELL HOUSE", 0, -8);
  c.fillText("1984", 0, 13);
  c.restore();
  for (let i = 0; i < 3; i++) {
    c.beginPath();
    c.moveTo(265, 34 + i * 5);
    c.bezierCurveTo(278, 22 + i * 5, 288, 46 + i * 5, 309, 31 + i * 5);
    c.lineWidth = 0.6;
    c.stroke();
  }
}
function drawExhibit(id) {
  const canvas = document.querySelector("#object-drawing");
  if (!canvas) return;
  const c = canvas.getContext("2d");
  c.scale(2, 2);
  c.strokeStyle = "#334850";
  c.fillStyle = "#334850";
  c.lineWidth = 1.45;
  const line = (xy) => {
    c.beginPath();
    xy.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y)));
    c.stroke();
  };
  const circ = (x, y, r) => {
    c.beginPath();
    c.arc(x, y, r, 0, Math.PI * 2);
    c.stroke();
  };
  c.save();
  c.translate(48, 38);
  c.rotate(-0.14);
  if (id === "leader") {
    [26, 23, 16, 4].forEach((r) => circ(0, 0, r));
    for (let i = 0; i < 3; i++) {
      c.save();
      c.rotate((i * 2 * Math.PI) / 3);
      c.beginPath();
      c.ellipse(0, -10, 4, 6, 0, 0, Math.PI * 2);
      c.stroke();
      c.restore();
    }
    c.beginPath();
    c.moveTo(0, 26);
    c.bezierCurveTo(35, 31, 29, 4, 48, 12);
    c.stroke();
    c.beginPath();
    c.moveTo(0, 23);
    c.bezierCurveTo(33, 28, 29, 1, 48, 9);
    c.stroke();
  } else if (id === "tally") {
    c.strokeRect(-26, -23, 53, 48);
    for (let y = -14; y < 21; y += 7)
      line([
        [-21, y],
        [22, y],
      ]);
    for (let i = 0; i < 8; i++)
      line([
        [-17 + i * 4, -9],
        [-19 + i * 4, 4],
      ]);
    circ(14, 11, 10);
    circ(14, 11, 8);
  } else if (id === "ticket") {
    for (const offset of [-22, 1]) {
      c.strokeRect(offset, -23, 21, 48);
      c.strokeRect(offset + 3, -20, 15, 42);
      c.save();
      c.translate(offset + 7, 13);
      c.rotate(-Math.PI / 2);
      c.font = "bold 10px monospace";
      c.fillText("031", 0, 6);
      c.restore();
    }
  } else {
    c.strokeRect(-23, -25, 48, 51);
    line([
      [-26, -21],
      [-28, 27],
      [20, 28],
    ]);
    for (let i = 0; i < 6; i++)
      line([
        [-17, -16 + i * 5],
        [i % 2 ? 12 : 18, -16 + i * 5],
      ]);
    for (let i = 0; i < 5; i++) {
      c.beginPath();
      c.ellipse(14, 13, 7 - i, 10 - i, 0.3, 0, Math.PI * 2);
      c.lineWidth = 0.7;
      c.stroke();
    }
  }
  c.restore();
}

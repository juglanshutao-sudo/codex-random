(function (root) {
  'use strict';

  function layout(id, name, sourceX, rails) {
    const bars = rails.map(([x, y, length, angle, pitch], i) => ({
      id: 'r' + (i + 1), x, y, length, angle, pitch
    }));
    return { id, name, score: { presetId: id, sourceX, bars } };
  }

  const layouts = [
    layout('cascade', '折返阶梯', 100, [
      [218, 116, 140, 16, 0],
      [434, 183, 145, 13, 2],
      [714, 250, 125, -25, 4],
      [493, 320, 135, -30, 6],
      [280, 388, 128, 14, 3]
    ]),
    layout('skipping', '水面跳石', 110, [
      [224, 107, 112, -5, 2],
      [431, 152, 124, 2, 4],
      [706, 247, 110, -25, 7],
      [477, 348, 133, -22, 5]
    ]),
    layout('echo', '回声室', 420, [
      [554, 112, 150, -44, 5],
      [308, 199, 149, 9, 2],
      [151, 258, 153, 35, 5],
      [410, 332, 145, 35, 2],
      [525, 395, 145, -10, 0]
    ])
  ];

  if (typeof module !== 'undefined' && module.exports) module.exports = layouts;
  else root.DropLayouts = layouts;
})(globalThis);

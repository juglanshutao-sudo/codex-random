(() => {
  'use strict';
  const press = globalThis.Press ||= {};
  const vermilion = '#b5412d';
  const teal = '#245852';
  const blue = '#315477';
  const ochre = '#ad792e';
  const purple = '#724c71';
  const black = '#323a34';

  press.inks = [
    { name: '朱砂', hex: vermilion },
    { name: '石绿', hex: teal },
    { name: '靛蓝', hex: blue },
    { name: '金赭', hex: ochre },
    { name: '绛紫', hex: purple },
    { name: '松烟', hex: black }
  ];

  function plateLayer(fixed, rolling, hole, rotation, scale, mode, ink) {
    return { fixed, rolling, hole, rotation, scale, mode, ink };
  }

  press.editions = [
    {
      name: '鸢尾轮纹', english: 'IRIS ROSETTE',
      layers: [
        plateLayer(96, 34, 0.82, 0, 1, 'inside', vermilion),
        plateLayer(72, 46, 0.74, 5, 0.98, 'inside', teal),
        plateLayer(60, 42, 0.89, 0, 0.35, 'outside', vermilion)
      ]
    },
    {
      name: '风轮紫菀', english: 'WIND ASTER',
      layers: [
        plateLayer(96, 60, 0.68, 22, 1, 'inside', purple),
        plateLayer(96, 60, 0.63, 30, 0.99, 'inside', ochre),
        plateLayer(96, 60, 0.59, 38, 0.98, 'inside', purple)
      ]
    },
    {
      name: '日晷双环', english: 'SOLAR DIAL',
      layers: [
        plateLayer(96, 23, 0.86, 0, 1, 'inside', blue),
        plateLayer(72, 25, 0.86, 2, 0.5, 'inside', ochre)
      ]
    },
    {
      name: '碧螺旋纹', english: 'JADE WHORL',
      layers: [
        plateLayer(84, 60, 0.98, 0, 1, 'outside', teal),
        plateLayer(84, 60, 0.92, 11, 0.84, 'outside', black),
        plateLayer(84, 60, 0.90, 22, 0.68, 'outside', teal)
      ]
    }
  ];
})();

(() => {
  'use strict';

  const commonJS = typeof module !== 'undefined' && module.exports;
  const loom = commonJS ? require('./engine.js') : globalThis.LoomEngine;

  const cases = [
    {
      id: 'red-seam', name: '朱纹断线', presetId: 'vermilion',
      brief: '沿着朱砂色的斜线看，断口总落在同一列经纱上。',
      hint: '横向数四根经纱，再看下一组。每组断在第几根？沿那一根往下看它的起落。',
      explanation: '穿综循环的第 2 根经纱误入第 4 综。穿回第 2 综，这根纱就能和左右两根依次起落，接上斜纹。',
      kind: 'threading', position: 1, wrong: 3,
    }, {
      id: 'skipped-step', name: '少走的一步', presetId: 'indigo',
      brief: '靛蓝人字纹织到某一纬就错了步，过一行又能续上。',
      hint: '把四纬当成一组，沿一根经纱往下数。找出其中起落次序与原样相反的那一纬。',
      explanation: '第 3 纬该踩第 3 踏板，却踩成了第 1 踏板。两个踏板提起的综框恰好互补，所以这一整纬的经纬上下都反了。',
      kind: 'treadling', position: 2, wrong: 0,
    }, {
      id: 'stray-flax', name: '混进朱砂的米白线', presetId: 'vermilion',
      brief: '一根细米白线断断续续露出布面，斜纹本身倒是整齐。',
      hint: '找到米白色的一点，沿竖直方向追下去。留意它经过纬纱下方时，颜色会被遮住。',
      explanation: '经向配色循环的第 5 根换成了第 3 色米白纱。把它换回第 1 色朱砂纱，斜纹的起落顺序无需调整。',
      kind: 'warpOrder', position: 4, wrong: 2,
    }, {
      id: 'ochre-pick', name: '浅格里的深痕', presetId: 'ochre',
      brief: '方平布的浅色条带里多了一行深棕，成双的方格仍旧整齐。',
      hint: '沿深痕横向追踪。同一根纱在方格里时隐时现，比较它在两份样布里露出的颜色。',
      explanation: '纬向配色循环的第 3 纬用了第 4 色深棕纱。换回第 1 色浅沙纱，条带会恢复原来的明度。',
      kind: 'weftOrder', position: 2, wrong: 3,
    }, {
      id: 'missing-tie', name: '菱边上的缺口', presetId: 'moss',
      brief: '苔绿菱格的边上露出几点纬纱，每轮都在相同的位置留下缺口。',
      hint: '找出一处原样露经、次样露纬的交点。把这根经纱的综号，与这一纬的踏板号交叉核对。',
      explanation: '第 2 踏板少连了第 3 综。踩下它时，第 3 综上的经纱留在纬纱下面；把连接补上，缺失的菱边就会露出来。',
      kind: 'tieup', position: 1, shaft: 2, wrong: false,
    }, {
      id: 'broken-spine', name: '折返处的断脊', presetId: 'indigo',
      brief: '并排的人字脊中有一段斜向接不上，疵点沿经向重复。',
      hint: '这款折纹八根经纱才走完一轮。先找斜向折返的后半段，再逐根比对穿综。',
      explanation: '折纹穿综的第 6 根经纱应折回第 1 综，却误入了第 3 综。把这一根穿回去，折返段就能接上。',
      kind: 'threading', position: 5, wrong: 2,
    }, {
      id: 'double-crest', name: '峰顶多停了一拍', presetId: 'moss',
      brief: '菱纹靠近转角时停了一拍。两行起落完全相同，把尖角拉得有些钝。',
      hint: '从第一纬向下数六拍。原样在最高踏板之后立刻返回，次样在哪一拍重复了前一纬？',
      explanation: '第 4、5 纬连续踩了第 4 踏板。第 5 纬本该回踩第 3 踏板，让六纬循环的后半段反向折回。',
      kind: 'treadling', position: 4, wrong: 3,
    }, {
      id: 'extra-tie', name: '藏在折纹里的结', presetId: 'indigo',
      brief: '蓝色人字纹上多出细小的经纱浮点，每隔几纬又在同一根纱上出现。',
      hint: '挑一处原样露纬、次样露经的浮点。横着找同一纬的其他浮点，看这些经纱穿进了哪一综。',
      explanation: '第 3 踏板多连了第 1 综，本该只提第 3、4 综。解开多出的连接，第 1 综上的靛蓝经纱便会留在这一纬下面。',
      kind: 'tieup', position: 2, shaft: 0, wrong: true,
    },
  ];

  function createCase(id) {
    const item = cases.find(entry => entry.id === id);
    if (!item) throw new RangeError('Unknown weaving case');
    const source = loom.presets.find(sample => sample.id === item.presetId).draft;
    const reference = loom.clone(source);
    const faulty = loom.clone(source);
    if (item.kind === 'tieup') faulty.tieup[item.position][item.shaft] = item.wrong;
    else faulty[item.kind][item.position] = item.wrong;
    return {reference, faulty};
  }

  function smallestRepeat(values) {
    for (let size = 1; size <= values.length / 2; size++) {
      if (values.length % size === 0 && values.every((value, i) => value === values[i % size])) return size;
    }
    return values.length;
  }

  function face(draft, x, y) {
    const direction = loom.isWarpUp(draft, x, y) ? 'W' : 'F';
    return direction + loom.yarnAt(draft, x, y).toLowerCase();
  }

  function compare(reference, draft) {
    // A repair can replace one value on the case sheet, never add or remove threads.
    const sequences = ['threading', 'warpOrder', 'treadling', 'weftOrder'];
    if (sequences.some(key => reference[key].length !== draft[key].length)) {
      throw new RangeError('A repair must preserve the case repeat lengths');
    }
    const {warpPeriod, weftPeriod} = loom.stats(reference);
    const differences = [], signatures = [];
    for (let y = 0; y < weftPeriod; y++) {
      const row = [], pair = [];
      for (let x = 0; x < warpPeriod; x++) {
        const expected = face(reference, x, y);
        const actual = face(draft, x, y);
        row.push(expected !== actual);
        pair.push(expected + actual);
      }
      differences.push(row);
      signatures.push(pair);
    }
    // Find the joint period of both cloths, not just the repeating damage marks.
    const width = smallestRepeat(signatures[0].map((_, x) => signatures.map(row => row[x]).join('|')));
    const height = smallestRepeat(signatures.map(row => row.join('|')));
    const cells = differences.slice(0, height).map(row => row.slice(0, width));
    const wrong = cells.reduce((sum, row) => sum + row.filter(Boolean).length, 0);
    return {matches: wrong === 0, wrong, total: width * height, cells};
  }

  const book = {cases, createCase, compare};
  if (commonJS) module.exports = book;
  else globalThis.LoomCases = book;
})();

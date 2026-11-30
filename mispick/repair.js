/* Six cloth-repair exercises. Drafts and coordinates follow LoomWeave. */
(function (scope) {
  'use strict';
  const inNode = typeof module !== 'undefined' && module.exports;
  const weave = inNode ? require('./weave.js') : scope.LoomWeave;

  const cases = [
    {
      id: 'missed-end',
      title: '断开的人字纹',
      en: 'Broken chevron',
      kind: 'threading',
      brief: '人字纹的一边出现竖向断口。有一根经纱穿错了综框。',
      hint: '从左边数第六根经纱。看它两侧的穿综顺序，斜纹应当继续向同一方向走。',
      lesson: '同一根经纱始终受同一片综框控制。它穿错综框时，错点会沿布的纵向重复。',
    },
    {
      id: 'skipped-pick',
      title: '走偏的菱角',
      en: 'A slipped pick',
      kind: 'treadling',
      brief: '菱角在一条横线上折歪了。织这一纬时，踩下的踏板有误。',
      hint: '检查第八纬。这个菱形在踏序两端都连续踩两次相同的踏板。',
      lesson: '踏序每一步对应一根纬纱。选错踏板会同时改变这一整行经纱的起落。',
    },
    {
      id: 'rogue-warp',
      title: '混入的浅经纱',
      en: 'Stray warp yarn',
      kind: 'warp',
      brief: '千鸟格的一簇深色经纱里混入了一根浅纱。顺着竖向色带寻找它。',
      hint: '样布最左侧的四根经纱同色。逐一对照它们在上层时露出的颜色。',
      lesson: '换经纱颜色只会改变这根经纱浮在布面上的部分。纬纱盖住它的位置仍是原来的颜色。',
    },
    {
      id: 'crossed-weft',
      title: '横过方格的深线',
      en: 'Wrong weft bobbin',
      kind: 'weft',
      brief: '织方平纹时错拿了一次梭芯。一条深色断续线横穿了成对的小方格。',
      hint: '检查第十一纬。看相邻两纬露出的纬纱，它们用的是同一只浅色梭芯。',
      lesson: '方平纹中相邻两根纬纱成对交织。即使交织顺序完全正确，一根异色纬纱也会留下横印。',
    },
    {
      id: 'loose-cord',
      title: '少系的一根绳',
      en: 'A missing tie cord',
      kind: 'tieup',
      brief: '方格里有一组经纱该升起时仍留在下方。有一根踏板到综框的系绳松脱了。',
      hint: '查看第三块踏板。对照第四块踏板的连接，这两块应当升起同一组综框。',
      lesson: '系绳决定某块踏板能升起哪些综框。少系一根绳，每次踩这块踏板都会留下相同的一组错点。',
    },
    {
      id: 'twin-ends',
      title: '两处错穿的菱尖',
      en: 'Twin threading faults',
      kind: 'threading',
      brief: '同一块样布上有两个菱尖偏离了原位。找出两根错穿的经纱，逐根复原。',
      hint: '把十六根经纱分作两组，各八根。两组的第五根都在菱形转向处。',
      lesson: '延长尖点穿综会在转向处连续使用同一片综框。把样布分成小循环，同类错点更容易逐个确认。',
    },
  ];

  const colors = {
    houndstooth: ['#b44e32', '#e9ddc8', '#283b43'],
    herringbone: ['#93422f', '#e9dabb', '#293d42'],
    diamond: ['#526860', '#e6d6ad', '#ba733d'],
    basket: ['#946b39', '#e2cba7', '#404739'],
  };
  // Faults are edits to a fresh reference draft, so the reference and problem
  // never share mutable yarn or tie-up arrays.
  const faults = {
    'missed-end': { preset: 'herringbone', edits: [[5, 2]] },
    'skipped-pick': { preset: 'diamond', edits: [[7, 2]] },
    'rogue-warp': { preset: 'houndstooth', edits: [[2, 1]] },
    'crossed-weft': { preset: 'basket', edits: [[10, 2]] },
    'loose-cord': { preset: 'basket', edits: [[2, 3]] },
    'twin-ends': {
      preset: 'diamond',
      edits: [
        [4, 1],
        [12, 2],
      ],
    },
  };

  function setup(id) {
    const task = cases.find((c) => c.id === id);
    if (!task) throw new Error('找不到这份修复委托');
    const { preset, edits } = faults[id];
    const draft = weave.makeDraft(preset);
    for (const [i, v] of edits) apply(draft, task.kind, i, v);
    return { target: weave.makeDraft(preset), draft, palette: [...colors[preset]] };
  }

  function apply(draft, kind, index, value) {
    if (!['threading', 'treadling', 'warp', 'weft', 'tieup'].includes(kind)) throw new Error('修复项目无效');
    const n = kind === 'tieup' ? 4 : 16;
    const m = kind === 'warp' || kind === 'weft' ? 3 : 4;
    if (
      !Number.isInteger(index) ||
      index < 0 ||
      index >= n ||
      !Number.isInteger(value) ||
      value < 0 ||
      value >= m
    )
      throw new Error('修复位置或取值超出范围');
    if (kind === 'tieup') draft.tieup[index][value] = !draft.tieup[index][value];
    else draft[kind][index] = value;
    return draft;
  }

  function compare(target, draft, palette) {
    const dye = palette.map((hex) => hex.toLowerCase());
    const mask = new Array(256);
    let count = 0;
    for (let y = 0; y < 16; y++) {
      for (let x = 0; x < 16; x++) {
        const up = weave.warpUp(draft, x, y);
        const refUp = weave.warpUp(target, x, y);
        const visible = up ? draft.warp[x] : draft.weft[y];
        const refVisible = refUp ? target.warp[x] : target.weft[y];
        const different = up !== refUp || dye[visible] !== dye[refVisible];
        mask[y * 16 + x] = different;
        if (different) count++;
      }
    }
    return { count, mask };
  }

  const api = { cases, setup, apply, compare };
  if (inNode) module.exports = api;
  else scope.LoomRepair = api;
})(globalThis);

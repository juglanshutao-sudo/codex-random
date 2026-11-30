(function (root, factory) {
  'use strict'
  if (typeof module === 'object' && module.exports) module.exports = factory()
  else root.DispatchLevels = factory()
})(globalThis, function () {
  'use strict'

  const source = (x, y, dir, color) => ({ type: 'source', x, y, dir, color })
  const receiver = (x, y, color) => ({ type: 'receiver', x, y, color })
  const mirror = (x, y, turn) => ({ type: 'mirror', x, y, turn })
  const fixedMirror = (x, y, turn) => ({ ...mirror(x, y, turn), fixed: true })
  const splitter = (x, y, turn) => ({ type: 'splitter', x, y, turn })
  const wall = (x, y) => ({ type: 'wall', x, y })

  const red = 1
  const green = 2
  const blue = 4

  function dispatch(id, title, brief, tiles) {
    return { id, title, brief, w: 8, h: 6, tiles }
  }

  return [
    dispatch('01', '首班投递', '红件已走过两个转角。点按最后一面镜子，把光送进下方的红色邮筒。', [
      source(0, 4, 'E', red), receiver(6, 4, red),
      mirror(2, 4, 0), mirror(2, 1, 0), mirror(6, 1, 0),
      wall(0, 1), wall(4, 4)
    ]),

    dispatch('02', '沿街绕行', '绿件的直达邮路正在修缮。沿下排绕过隔墙，再折回街对面的邮筒。', [
      source(0, 1, 'E', green), receiver(7, 1, green),
      mirror(2, 1, 1), mirror(2, 4, 0), mirror(6, 4, 0), mirror(6, 1, 1),
      wall(4, 1), wall(4, 2)
    ]),

    dispatch('03', '一式两份', '分光镜让一束光直行，另一束转弯。红件有两个收件地址，各投一份。', [
      source(0, 2, 'E', red), receiver(1, 0, red), receiver(6, 5, red),
      splitter(3, 2, 1), mirror(3, 0, 0), mirror(6, 2, 0),
      wall(4, 0), wall(3, 4)
    ]),

    dispatch('04', '黄蜡封缄', '黄封件需要两枚邮戳。让红光和绿光从不同方向抵达同一个黄色邮筒。', [
      source(0, 4, 'E', red), source(7, 5, 'W', green), receiver(4, 3, red | green),
      mirror(1, 4, 0), mirror(1, 1, 1), mirror(4, 1, 0),
      mirror(6, 5, 1), mirror(6, 3, 0),
      wall(3, 4), wall(5, 1)
    ]),

    dispatch('05', '复写蓝件', '铆住的镜面已对准分拣口。把蓝件分成两份，一份单投，一份与红件合成品红。', [
      source(0, 2, 'E', red), source(7, 0, 'W', blue),
      receiver(3, 0, blue), receiver(5, 4, red | blue),
      mirror(2, 2, 0), mirror(2, 4, 0), fixedMirror(5, 0, 0),
      splitter(5, 2, 1), mirror(3, 2, 0),
      wall(2, 0), wall(7, 2)
    ]),

    dispatch('06', '三色会签', '白色总局要收齐红、绿、蓝三束光。分出一份绿件，投往北面的支局。', [
      source(0, 0, 'E', red), source(0, 2, 'E', green), source(7, 5, 'W', blue),
      receiver(4, 4, red | green | blue), receiver(6, 0, green),
      mirror(2, 0, 1), mirror(2, 4, 0), splitter(4, 2, 0),
      mirror(6, 2, 1), mirror(6, 5, 0), mirror(6, 4, 0),
      wall(4, 0), wall(1, 4), wall(7, 2)
    ]),

    dispatch('07', '环城邮线', '红件可走上环线或下环线。黄筒要收红、绿两色，另一份绿件得送到东北角。', [
      source(0, 5, 'E', red), source(7, 5, 'W', green),
      receiver(5, 2, red | green), receiver(7, 0, green),
      mirror(1, 5, 0), mirror(1, 2, 1), mirror(2, 2, 0),
      mirror(2, 0, 1), mirror(5, 0, 0), mirror(2, 4, 0), mirror(5, 4, 0),
      mirror(6, 5, 0), splitter(6, 2, 0), mirror(6, 0, 1),
      wall(3, 2), wall(4, 3)
    ]),

    dispatch('08', '午夜总分拣', '末班邮车只收双拼件。红蓝投品红，红绿投黄，绿蓝投青。三个分拣口各有两条去路。', [
      source(1, 4, 'E', red), source(3, 2, 'E', green), source(2, 3, 'N', blue),
      receiver(0, 0, red | blue), receiver(6, 5, red | green), receiver(6, 0, green | blue),
      splitter(2, 4, 0), mirror(5, 4, 0), mirror(5, 5, 1), mirror(2, 5, 1), mirror(0, 5, 1),
      splitter(5, 2, 1), mirror(6, 2, 0), mirror(5, 0, 0),
      splitter(2, 1, 1), mirror(2, 0, 0), mirror(7, 1, 0), mirror(7, 0, 0),
      wall(1, 2), wall(4, 3)
    ])
  ]
})

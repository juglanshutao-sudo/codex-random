(() => {
  'use strict';

  const nodes = {
    W: { x: 65,  y: 64,  name: '西场', next: ['A'] },
    Y: { x: 65,  y: 224, name: '西库', next: ['D'] },
    A: { x: 205, y: 64,  name: '道岔 A', next: ['B', 'D'] },
    B: { x: 445, y: 64,  name: '道岔 B', next: ['N', 'J'] },
    D: { x: 365, y: 224, name: '南线汇合点', next: ['C'] },
    C: { x: 445, y: 224, name: '道岔 C', next: ['S', 'J'] },
    J: { x: 525, y: 144, name: '中线汇合点', next: ['M'] },
    N: { x: 650, y: 64,  name: '北岭', next: [] },
    M: { x: 650, y: 144, name: '中街', next: [] },
    S: { x: 650, y: 224, name: '南港', next: [] },
  };

  const turnoutKeys = ['A', 'B', 'C'];

  function train(id, from, to, at, due) {
    return { id, from, to, at, due };
  }

  const levels = [
    {
      id: 1, title: '初上夜班', start: 1360, settings: { A: 0, B: 0, C: 0 },
      brief: '先放 K61 直行去北岭。等 K73 到了道岔 B，再让它转向中街。',
      trains: [
        train('K61', 'W', 'N', 0, 3), train('K73', 'W', 'M', 2, 6),
        train('K85', 'Y', 'S', 4, 7),
      ],
    },
    {
      id: 2, title: '南下的慢车', start: 1374, settings: { A: 0, B: 0, C: 0 },
      brief: '西场两趟车只差一分钟，头班去南港，后车去北岭。留意它们何时经过道岔 A。',
      trains: [
        train('K92', 'W', 'S', 0, 4), train('K36', 'W', 'N', 1, 4),
        train('K48', 'Y', 'M', 3, 7), train('K70', 'W', 'M', 4, 8),
      ],
    },
    {
      id: 3, title: '中街会车', start: 1387, settings: { A: 0, B: 0, C: 0 },
      brief: '两班车同时开往中街。让西场的列车经南线绕行，多走一分钟，便能错开汇合点。',
      trains: [
        train('T17', 'W', 'M', 0, 5), train('K64', 'Y', 'M', 0, 4),
        train('K21', 'W', 'N', 1, 4), train('K58', 'Y', 'S', 2, 5),
      ],
    },
    {
      id: 4, title: '三站同刻', start: 1401, settings: { A: 1, B: 0, C: 0 },
      brief: '有三列车会在同一分钟进站。看清西库来车，决定两趟中街列车各走哪条线。',
      trains: [
        train('T39', 'W', 'M', 0, 5), train('K52', 'Y', 'S', 1, 4),
        train('K33', 'W', 'N', 1, 4), train('T45', 'W', 'M', 2, 7),
        train('K78', 'Y', 'M', 2, 6),
      ],
    },
    {
      id: 5, title: '末班接续', start: 1418, settings: { A: 0, B: 1, C: 1 },
      brief: '西场连发四列车，西库再补两班。道岔 B 要在相邻两分钟放行不同方向的列车。',
      trains: [
        train('K305', 'W', 'S', 0, 4), train('T126', 'W', 'M', 1, 5),
        train('K332', 'Y', 'M', 2, 6), train('K149', 'W', 'N', 2, 5),
        train('T207', 'W', 'M', 3, 8), train('K268', 'Y', 'M', 3, 7),
      ],
    },
    {
      id: 6, title: '零点换班', start: 1432, settings: { A: 0, B: 0, C: 0 },
      brief: '零点前要接完七趟列车。头两班都去中街，最后两班将在午夜同时抵站。',
      trains: [
        train('K817', 'W', 'M', 0, 5), train('T162', 'Y', 'M', 0, 4),
        train('K239', 'W', 'N', 1, 4), train('K451', 'W', 'S', 2, 6),
        train('T508', 'W', 'M', 3, 7), train('K675', 'Y', 'M', 4, 8),
        train('T903', 'W', 'N', 5, 8),
      ],
    },
  ];

  function time(minutes) {
    const value = ((minutes % 1440) + 1440) % 1440;
    const hh = String(Math.floor(value / 60)).padStart(2, '0');
    const mm = String(value % 60).padStart(2, '0');
    return hh + ':' + mm;
  }

  function initial(level) {
    // Enter the opening minute through the same occupancy check as later departures.
    const opening = step(level, {
      tick: -1, switches: { ...level.settings }, positions: {}, delivered: [],
      status: 'ready', message: '',
    });
    if (opening.status !== 'running') return opening;
    return { ...opening, status: 'ready', message: '时刻表已就绪，可以发车。' };
  }

  function finished(state) {
    return state.status === 'won' || state.status === 'lost';
  }

  function direction(value) {
    return value === 0 ? '直行' : '转线';
  }

  function toggle(level, state, key) {
    if (finished(state) || !turnoutKeys.includes(key)) return state;
    const value = 1 - state.switches[key];
    return {
      ...state,
      switches: { ...state.switches, [key]: value },
      message: '道岔 ' + key + ' 已切至' + direction(value) + '。',
    };
  }

  // All trains move from the old snapshot before the new minute is evaluated.
  // A train entering the railway on this minute waits at its source until the next.
  function step(level, state) {
    if (finished(state)) return state;
    const tick = state.tick + 1;
    const positions = {};
    const occupied = new Map();
    const conflicted = new Set();
    const arrivals = [];
    let collision = '';
    let wrongStation = '';
    let overdue = '';
    for (const train of level.trains) {
      const from = state.positions[train.id];
      let target;
      if (from !== undefined) {
        target = nodes[from].next[state.switches[from] ?? 0];
      } else if (train.at === tick) {
        target = train.from;
      } else {
        continue;
      }
      positions[train.id] = target;
      const other = occupied.get(target);
      if (other !== undefined) {
        conflicted.add(target);
        if (!collision) collision = other + ' 与 ' + train.id + ' 同时进入' + nodes[target].name + '，区段冲突。';
      }
      occupied.set(target, train.id);
      if (target === train.to && tick <= train.due) {
        arrivals.push(train.id);
      } else if (nodes[target].next.length === 0 && target !== train.to) {
        wrongStation = train.id + ' 误入' + nodes[target].name + '，应驶往' + nodes[train.to].name + '。';
      } else if (tick >= train.due) {
        overdue = train.id + ' 到时仍未抵达' + nodes[train.to].name + '，最晚到站时间为 ' + time(level.start + train.due) + '。';
      }
    }

    const delivered = state.delivered.slice();
    for (const id of arrivals) {
      if (conflicted.has(positions[id])) continue;
      delivered.push(id);
      delete positions[id];
    }
    const failure = collision || wrongStation || overdue;
    if (failure) return { ...state, tick, positions, delivered, status: 'lost', message: failure };
    const won = delivered.length === level.trains.length;
    let message = '列车按时刻表行进。';
    if (won) message = '全部 ' + delivered.length + ' 列车已准点到站。';
    else if (arrivals.length) message = arrivals.join('、') + ' 已准点到站。';
    return { ...state, tick, positions, delivered, status: won ? 'won' : 'running', message };
  }

  // An unoccupied turnout cannot affect this move. Switching it can always
  // wait until a train reaches it, without increasing the total number of flips.
  function choices(state) {
    const occupied = new Set(Object.values(state.positions));
    const options = [{ mask: state.switches, flips: 0 }];
    for (const key of turnoutKeys) {
      if (!occupied.has(key)) continue;
      const flipped = options.map(({ mask, flips }) => ({
        mask: { ...mask, [key]: 1 - mask[key] }, flips: flips + 1,
      }));
      options.push(...flipped);
    }
    return options.sort((a, b) => a.flips - b.flips);
  }

  function hint(level, state) {
    if (finished(state)) return null;
    const memo = new Map();
    const deadline = Math.max(...level.trains.map(train => train.due));

    function best(current) {
      if (current.status === 'won') return { cost: 0 };
      if (current.status === 'lost' || current.tick >= deadline) return null;
      const key = [
        current.tick,
        turnoutKeys.map(key => current.switches[key]).join(''),
        level.trains.map(train => current.positions[train.id] || '-').join(','),
      ].join('|');
      if (memo.has(key)) return memo.get(key);
      let winner = null;
      for (const { mask, flips } of choices(current)) {
        const next = step(level, { ...current, switches: mask });
        const tail = best(next);
        if (tail && (!winner || flips + tail.cost < winner.cost)) {
          winner = { cost: flips + tail.cost, mask };
          if (winner.cost === 0) break;
        }
      }
      memo.set(key, winner);
      return winner;
    }

    const plan = best(state);
    if (!plan) return null;
    const changes = turnoutKeys.filter(key => plan.mask[key] !== state.switches[key]);
    const actions = changes.map(key => key + ' 切至' + direction(plan.mask[key]));
    return {
      mask: { ...plan.mask },
      message: actions.length ? '将道岔 ' + actions.join('、') + '，再走一分钟。' : '保持当前道岔，走一分钟。',
    };
  }

  const api = { nodes, levels, initial, toggle, step, hint, time };
  globalThis.NightRail = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})();

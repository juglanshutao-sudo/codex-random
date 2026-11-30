(function () {
  'use strict';

  const station = (id, x, y, label) => ({ id, x, y, label, type: 'station' });
  const terminal = (id, x, y, label) => ({ id, x, y, label, type: 'terminal', terminalId: id });
  const track = (id, x, y) => ({ id, x, y, type: 'track' });
  const signal = (id, x, y, label) => ({ id, x, y, label, type: 'signal' });
  const switchNames = '一二三四五六';
  const turnout = (id, x, y) => ({ id, x, y, switchId: id, type: 'switch' });
  function points(id, stem, main, siding, initial = 0) {
    return { id, node: id, name: '岔道' + switchNames[id.charCodeAt(0) - 65], stem, branches: [main, siding], initial };
  }
  function rails(...paths) {
    return paths.flatMap(path => {
      const stops = path.split(' ');
      return stops.slice(1).map((b, i) => ({ a: stops[i], b }));
    });
  }
  const fleet = [
    { id: 'amber', code: 'K17', name: '琥珀号', colorName: '琥珀', color: '#f5b66b' },
    { id: 'mint', code: 'K28', name: '青瓷号', colorName: '青瓷', color: '#77d9c1' },
    { id: 'lilac', code: 'K39', name: '紫藤号', colorName: '紫藤', color: '#b6a0ee' },
  ];
  const train = (index, start, destination, previous = null) => ({ ...fleet[index], start, destination, previous });

  const levels = [
    {
      id: 1, title: '双线会车', location: '西浦会让站', subtitle: '道岔与会车', limit: 9,
      brief: '先拨动一处道岔，让两车各走一条线。点击「推进一拍」，两车会同时前进一段。',
      nodes: [terminal('W', 72, 180, '西浦'), station('w', 205, 180, '西岗'), turnout('A', 340, 180),
        track('u', 422, 91), track('v', 578, 91), track('l', 422, 266), track('m', 578, 266),
        turnout('B', 660, 180), station('e', 795, 180, '东岗'), terminal('E', 928, 180, '东港')],
      edges: rails('W w A u v B e E', 'A l m B'),
      switches: [points('A', 'w', 'u', 'l'), points('B', 'e', 'v', 'm')],
      trains: [train(0, 'w', 'E', 'W'), train(1, 'e', 'W', 'E')],
    },
    {
      id: 2, title: '汇入干线', location: '芦湾信号所', subtitle: '错峰发车', limit: 8,
      brief: '两条支线同时发车会堵住入口。扣停其中一列一回合，再按目的站依次分流。',
      nodes: [station('w', 86, 89, '芦北'), station('s', 86, 270, '芦南'), turnout('A', 297, 178),
        signal('h', 434, 178, '湾口'), track('j', 568, 178), turnout('B', 704, 178),
        terminal('E', 918, 89, '望海'), terminal('S', 918, 270, '江湾')],
      edges: rails('w A h j B E', 's A', 'B S'),
      switches: [points('A', 'h', 'w', 's'), points('B', 'j', 'E', 'S')],
      trains: [train(0, 'w', 'E'), train(1, 's', 'S')],
    },
    {
      id: 3, title: '分岔归港', location: '南堤货场', subtitle: '会让后分流', limit: 9,
      brief: '中段的环线供两车错开。驶出环线前，记得把两端的道岔接向各自的终点站。',
      nodes: [station('w', 75, 87, '西堤'), terminal('W', 75, 269, '盐埠'), turnout('A', 225, 178),
        turnout('B', 355, 178), track('u', 431, 81), track('v', 568, 81),
        track('l', 431, 273), track('m', 568, 273), turnout('C', 646, 178), turnout('D', 775, 178),
        terminal('E', 925, 87, '南港'), station('e', 925, 269, '东堤')],
      edges: rails('w A B u v C D E', 'W A', 'B l m C', 'D e'),
      switches: [points('A', 'B', 'w', 'W'), points('B', 'A', 'u', 'l'),
        points('C', 'D', 'v', 'm'), points('D', 'C', 'e', 'E')],
      trains: [train(0, 'w', 'E'), train(1, 'e', 'W')],
    },
    {
      id: 4, title: '三站联运', location: '松岭编组场', subtitle: '三车编组', limit: 8,
      brief: '谷口的列车离干线最近。排好三车先后，再用东侧两处道岔对准三个站台。',
      nodes: [station('w', 75, 66, '北坡'), station('s', 75, 173, '松溪'), station('g', 218, 286, '谷口'),
        turnout('A', 230, 118), turnout('B', 360, 190), signal('h', 503, 190, '岭口'),
        turnout('C', 643, 190), turnout('D', 773, 118), terminal('N', 925, 66, '北仓'),
        terminal('E', 925, 172, '松岭'), terminal('S', 783, 286, '南货场')],
      edges: rails('w A B h C D N', 's A', 'g B', 'D E', 'C S'),
      switches: [points('A', 'B', 'w', 's'), points('B', 'h', 'A', 'g'),
        points('C', 'h', 'D', 'S'), points('D', 'C', 'N', 'E')],
      trains: [train(0, 'w', 'E'), train(1, 's', 'N'), train(2, 'g', 'S')],
    },
    {
      id: 5, title: '夜雾交汇', location: '雾津会让站', subtitle: '三车会让', limit: 10,
      brief: '西端两车共用入口，东端还有一列逆向车。先留出汇入干线的空档，再安排上下线会车。',
      nodes: [terminal('W', 70, 83, '白石'), station('w', 175, 83, '石桥'), station('s', 114, 263, '雾溪'),
        turnout('A', 281, 177), turnout('B', 381, 177), track('u', 448, 77), track('v', 550, 77),
        signal('l', 448, 275, '雾灯'), track('m', 550, 275), turnout('C', 619, 177), turnout('D', 719, 177),
        station('e', 825, 83, '东亭'), terminal('E', 930, 83, '柳岸'), terminal('S', 885, 263, '雾津')],
      edges: rails('W w A B u v C D e E', 's A', 'B l m C', 'D S'),
      switches: [points('A', 'B', 's', 'w'), points('B', 'A', 'u', 'l'),
        points('C', 'D', 'v', 'm'), points('D', 'C', 'e', 'S')],
      trains: [train(0, 'w', 'S', 'W'), train(1, 's', 'E'), train(2, 'e', 'W', 'E')],
    },
    {
      id: 6, title: '环城末班', location: '海环调度所', subtitle: '环线总调度', limit: 11,
      brief: '青瓷号已驶离东码头，正向南侧汇入口驶去。列车出环后，留意紧随其后的环行列车。',
      nodes: [station('w', 74, 72, '西码头'), turnout('A', 256, 121), turnout('B', 487, 121),
        terminal('N', 587, 65, '北堤'), turnout('C', 739, 121), { ...track('e', 832, 96), label: '东码头引道' }, station('port', 922, 71, '东码头'),
        turnout('D', 739, 227), terminal('east', 920, 293, '东湾'), turnout('E', 487, 227),
        turnout('F', 256, 227), terminal('S', 74, 293, '南埠'),
        track('i', 581, 279), track('j', 677, 299), station('s', 792, 299, '南码头')],
      edges: rails('A B C D E F A', 'w A', 'B N', 'port e C', 'D east', 's j i E', 'F S'),
      switches: [points('A', 'B', 'F', 'w'), points('B', 'A', 'C', 'N'), points('C', 'D', 'B', 'e'),
        points('D', 'C', 'E', 'east'), points('E', 'F', 'D', 'i'), points('F', 'E', 'A', 'S')],
      trains: [train(0, 'w', 'S'), train(1, 'e', 'N', 'port'), train(2, 's', 'east')],
    },
  ];

  const cache = new WeakMap();
  function mapOf(level) {
    let map = cache.get(level);
    if (map) return map;
    const nodes = new Map(level.nodes.map(node => [node.id, node]));
    const neighbors = new Map(level.nodes.map(node => [node.id, []]));
    const switches = new Map(level.switches.map(point => [point.node, point]));
    for (const { a, b } of level.edges) {
      neighbors.get(a).push(b);
      neighbors.get(b).push(a);
    }
    map = { nodes, neighbors, switches };
    cache.set(level, map);
    return map;
  }

  function initial(level) {
    return {
      tick: 0, settings: Object.fromEntries(level.switches.map(point => [point.id, point.initial])),
      trains: level.trains.map(train => ({ id: train.id, node: train.start, previous: train.previous ?? null, arrived: false })),
      status: 'playing', reason: '', events: [],
    };
  }

  function canHold(level, train) {
    const node = mapOf(level).nodes.get(train.node);
    return !train.arrived && (node.type === 'station' || node.type === 'signal');
  }

  function nextNode(map, train, settings) {
    const point = map.switches.get(train.node);
    if (point) {
      if (train.previous === point.stem) return point.branches[settings[point.id]];
      if (point.branches.includes(train.previous)) return point.stem;
      return null;
    }
    const routes = map.neighbors.get(train.node).filter(id => id !== train.previous);
    return routes.length === 1 ? routes[0] : null;
  }

  function step(level, state, action = {}) {
    if (state.status !== 'playing') return state;
    const map = mapOf(level);
    const settings = { ...state.settings };
    const events = [];
    for (const point of level.switches) {
      if (action.toggles?.includes(point.id)) {
        settings[point.id] = 1 - settings[point.id];
        events.push(point.name + '已换向。');
      }
    }
    let failure = '';
    const trains = state.trains.map((train, index) => {
      if (train.arrived) return train;
      const service = level.trains[index];
      if (action.holds?.includes(train.id) && canHold(level, train)) {
        events.push(service.name + '在' + map.nodes.get(train.node).label + '候车。');
        return train;
      }
      const next = nextNode(map, train, settings);
      if (next == null) {
        failure ||= service.name + '驶入了没有出路的尽头线。';
        return train;
      }
      const arrived = next === service.destination;
      const node = map.nodes.get(next);
      if (arrived) events.push(service.name + '抵达' + node.label + '。');
      else if (node.type === 'terminal') failure ||= service.name + '误入' + node.label + '，目的站是' + map.nodes.get(service.destination).label + '。';
      else if (map.neighbors.get(next).length === 1) failure ||= service.name + '驶入了尽头线，前方没有通往目的站的轨道。';
      return { id: train.id, node: next, previous: train.node, arrived };
    });
    // All trains move simultaneously. A newly arriving train still occupies its terminal this tick.
    for (let i = 0; i < trains.length; i += 1) {
      if (state.trains[i].arrived) continue;
      for (let j = i + 1; j < trains.length; j += 1) {
        if (state.trains[j].arrived) continue;
        const sameNode = trains[i].node === trains[j].node;
        const swapping = trains[i].node === state.trains[j].node && trains[j].node === state.trains[i].node;
        if (sameNode || swapping) {
          failure = level.trains[i].name + '与' + level.trains[j].name + (sameNode ? '同时占用同一轨点，发生相撞。' : '在同一区间迎面相撞。');
        }
      }
    }
    const tick = state.tick + 1;
    const completed = trains.every(train => train.arrived);
    if (!failure && !completed && tick >= level.limit) failure = '调度时限已到，仍有列车未进站。';
    const status = failure ? 'lost' : completed ? 'won' : 'playing';
    if (failure) events.push(failure);
    return { tick, settings, trains, status, reason: failure, events };
  }

  function subsets(items) {
    const sets = [[]];
    for (const item of items) {
      const withItem = sets.map(set => [...set, item]);
      sets.push(...withItem);
    }
    return sets;
  }

  function suggestedPlan(level, entries, last) {
    const plan = [];
    for (let i = last; entries[i].parent !== -1; i = entries[i].parent) plan.push(entries[i].action);
    plan.reverse();
    // Preset the next turn's turnout while the approaching train is still one track point away.
    // This is safe whenever no facing train needs the old setting on the current turn.
    let state = entries[0].state;
    for (let i = 0; i + 1 < plan.length; i += 1) {
      const busy = new Set();
      for (const train of state.trains) {
        const point = mapOf(level).switches.get(train.node);
        if (!train.arrived && point && train.previous === point.stem) busy.add(point.id);
      }
      const early = plan[i + 1].toggles.filter(id => !busy.has(id));
      plan[i] = { ...plan[i], toggles: [...plan[i].toggles, ...early] };
      plan[i + 1] = { ...plan[i + 1], toggles: plan[i + 1].toggles.filter(id => busy.has(id)) };
      state = step(level, state, plan[i]);
    }
    return plan;
  }

  function solve(level, state = initial(level), options = {}) {
    if (state.status !== 'playing') return state.status === 'won' ? [] : null;
    const map = mapOf(level);
    // A switch can be set freely before any tick. Deferring independent toggles until a
    // facing train departs preserves every route and makes equivalent search states tiny.
    function key(s) {
      return s.trains.map(t => t.arrived ? '-' : t.node + '/' + (t.previous ?? '')).join('|');
    }
    const entries = [{ state, parent: -1, action: null }];
    const visited = new Set([key(state)]);
    for (let current = 0; current < entries.length; current += 1) {
      if (options.maxStates != null && current >= options.maxStates) return null;
      const here = entries[current].state;
      const switches = [], stoppable = [];
      for (const train of here.trains) {
        if (train.arrived) continue;
        if (canHold(level, train)) stoppable.push(train.id);
        const point = map.switches.get(train.node);
        if (point && train.previous === point.stem) switches.push(point.id);
      }
      const choices = subsets(switches);
      for (const holds of subsets(stoppable)) {
        for (const toggles of choices) {
          const action = { toggles, holds };
          const next = step(level, here, action);
          if (next.status === 'lost') continue;
          const signature = key(next);
          if (visited.has(signature)) continue;
          visited.add(signature);
          entries.push({ state: next, parent: current, action });
          if (next.status === 'won') return suggestedPlan(level, entries, entries.length - 1);
        }
      }
    }
    return null;
  }

  const Rail = { levels, initial, canHold, step, solve };
  globalThis.Rail = Rail;
  if (typeof module !== 'undefined' && module.exports) module.exports = Rail;
})();

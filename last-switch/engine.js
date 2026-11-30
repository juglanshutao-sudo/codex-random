(function () {
  'use strict';

  const branches = { s1: ['s2', 's3'], s2: ['A', 'B'], s3: ['C', 'D'] };
  const durations = {
    west: { s1: 8 }, dock: { s3: 8 },
    s1: { s2: 7, s3: 7 }, s2: { A: 6, B: 6 }, s3: { C: 6, D: 6 }
  };

  function duration(from, to) {
    return durations[from][to];
  }

  function services(firstNumber, rows) {
    return rows.map(([at, from, to], index) => ({ id: 'K' + (firstNumber + index), from, to, at }));
  }

  const authoredShifts = [
    {
      id: 'first-light', name: '港湾初更', subtitle: '从西线接车，熟悉三组道岔。', code: 'HB-01', startMinute: 1360,
      trains: services(101, [
        [0, 'west', 'B'], [15, 'west', 'C'], [28, 'west', 'A'],
        [37, 'dock', 'D'], [43, 'west', 'B'], [51, 'west', 'D']
      ])
    },
    {
      id: 'cross-traffic', name: '雾中交会', subtitle: '码头支线来车，与西线交替进站。', code: 'HB-02', startMinute: 1390,
      trains: services(201, [
        [0, 'west', 'C'], [9, 'dock', 'D'], [14, 'west', 'B'], [21, 'west', 'A'],
        [26, 'dock', 'C'], [32, 'west', 'D'], [38, 'west', 'B'], [44, 'west', 'C']
      ])
    },
    {
      id: 'last-call', name: '午夜换班', subtitle: '十趟列车密集到达，留意南线交会。', code: 'HB-03', startMinute: 1425,
      trains: services(301, [
        [0, 'west', 'D'], [5, 'dock', 'C'], [10, 'west', 'B'], [14, 'west', 'C'],
        [18, 'dock', 'D'], [22, 'west', 'A'], [26, 'west', 'D'], [31, 'dock', 'C'],
        [35, 'west', 'B'], [39, 'west', 'C']
      ])
    }
  ];

  function dailyShift(date = new Date()) {
    const year = date.getFullYear();
    const month = date.getMonth() + 1;
    const day = date.getDate();
    const code = [year, String(month).padStart(2, '0'), String(day).padStart(2, '0')].join('-');
    let seed = year * 10000 + month * 100 + day;

    function randomIndex(count) {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      return Math.floor(seed / 4294967296 * count);
    }

    // At S3, west trains cross at 0 mod 5, and dock trains at 3 mod 5.
    // This preserves at least two seconds between conflicting switch requests.
    let at = 0;
    const rows = [];
    for (let index = 0; index < 9; index++) {
      if (index > 0) at += randomIndex(4) === 0 ? 10 : 5;
      const from = index % 3 === 1 ? 'dock' : 'west';
      const destinations = from === 'dock' ? ['C', 'D'] : ['A', 'B', 'C', 'D'];
      rows.push([at, from, destinations[randomIndex(destinations.length)]]);
    }
    return {
      id: 'daily', name: '每日值班', subtitle: '按今日时刻表调度九趟列车。', code, startMinute: 1380,
      trains: services(401, rows)
    };
  }

  function create(shift) {
    const trains = shift.trains.map(service => ({
      ...service, status: 'queued', actual: null,
      edgeFrom: null, edgeTo: null, edgeStart: null, progress: 0
    }));
    return { time: 0, switches: { s1: 0, s2: 0, s3: 0 }, trains, done: false };
  }

  function moveTrain(train, time, switches) {
    if (train.status === 'queued' && time >= train.at) {
      train.status = 'moving';
      train.edgeFrom = train.from;
      train.edgeTo = train.from === 'dock' ? 's3' : 's1';
      train.edgeStart = train.at;
    }
    while (train.status === 'moving') {
      const length = duration(train.edgeFrom, train.edgeTo);
      const crossingTime = train.edgeStart + length;
      if (time < crossingTime) {
        train.progress = (time - train.edgeStart) / length;
        return;
      }
      const next = branches[train.edgeTo];
      if (!next) {
        train.progress = 1;
        train.actual = train.edgeTo;
        train.status = train.actual === train.to ? 'arrived' : 'missed';
        return;
      }
      train.edgeStart = crossingTime;
      train.edgeFrom = train.edgeTo;
      train.edgeTo = next[switches[train.edgeFrom]];
    }
  }

  // Accumulate sub-nanosecond remainders so frame rounding never moves a crossing.
  const remainders = new WeakMap();

  function step(state, dt) {
    if (state.done || !Number.isFinite(dt) || dt < 0) return state;
    const elapsed = state.time + (remainders.get(state) || 0) + dt;
    const time = Math.round(elapsed * 1e9) / 1e9;
    remainders.set(state, elapsed - time);
    for (const train of state.trains) moveTrain(train, time, state.switches);
    state.time = time;
    state.done = state.trains.every(train => train.actual !== null);
    if (state.done) {
      state.time = state.trains.reduce((lastArrival, train) =>
        Math.max(lastArrival, train.edgeStart + duration(train.edgeFrom, train.edgeTo)), 0);
    }
    return state;
  }

  function toggle(state, id) {
    if (!Object.prototype.hasOwnProperty.call(branches, id)) return false;
    state.switches[id] = 1 - state.switches[id];
    return true;
  }

  const engine = { shifts: [...authoredShifts, dailyShift()], dailyShift, duration, create, step, toggle };
  if (typeof window !== 'undefined') window.RailEngine = engine;
  if (typeof module !== 'undefined' && module.exports) module.exports = engine;
})();

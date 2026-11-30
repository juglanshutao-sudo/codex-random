/* Navigation uses chart units, with north at the top and bearings clockwise. */
(function () {
  "use strict";

  const WIDTH = 1000;
  const HEIGHT = 700;
  const STEP = 90;
  const BASELINE = 70;
  const TOLERANCE = 70;
  const ALIGNMENT = 18;
  const TRAIL_LIMIT = 512;
  const OBSERVATION_LIMIT = 24;
  const VERSION = 1;
  const RAD = Math.PI / 180;

  const keepers = [
    {
      name: "雾笛屿", code: "LT-01", frequency: "180 Hz", signature: "一声长鸣",
      quote: "我修好了那支沉默十年的雾笛。第一声响起，窗台上的盐粒轻轻跳了一下。"
    },
    {
      name: "双汐礁", code: "LT-02", frequency: "240 Hz", signature: "两声短鸣",
      quote: "海雾里传来了那一声长鸣。我翻开父亲留下的号谱，照着折角的那一页，回了两声。"
    },
    {
      name: "归潮岬", code: "LT-03", frequency: "320 Hz", signature: "一短一长",
      quote: "听见两声短鸣，我知道哥哥还守着那盏灯。我回了声「等你」，把另一双筷子放上桌。"
    }
  ];

  function wrap(angle) {
    return ((angle % 360) + 360) % 360;
  }

  function normSeed(seed) {
    return Number.isFinite(seed) ? Math.trunc(seed) >>> 0 : 1871;
  }

  function randomSource(seed) {
    let word = seed;
    return function next() {
      word = (word + 0x6d2b79f5) >>> 0;
      let mixed = Math.imul(word ^ (word >>> 15), 1 | word);
      mixed ^= mixed + Math.imul(mixed ^ (mixed >>> 7), 61 | mixed);
      return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296;
    };
  }

  function makeStations(seed) {
    const random = randomSource(seed);
    const regions = [
      [265, 187], [505, 155], [739, 186], [812, 402],
      [678, 540], [315, 537], [193, 395]
    ];
    return keepers.map(keeper => {
      const i = Math.floor(random() * regions.length);
      const [x, y] = regions.splice(i, 1)[0];
      return Object.assign({}, keeper, {
        x: x + Math.round((random() - 0.5) * 62),
        y: y + Math.round((random() - 0.5) * 52),
        found: false
      });
    });
  }

  function create(seed) {
    const normalized = normSeed(seed);
    return {
      version: VERSION, seed: normalized, logTitle: "盲听群岛",
      ship: { x: 500, y: 410, heading: 0 }, trail: [{ x: 500, y: 410 }],
      stations: makeStations(normalized), observations: [], pin: null, pingAt: 0,
      activeIndex: 0, complete: false, stats: { sails: 0, listens: 0, guesses: 0 }
    };
  }

  function setHeading(state, heading) {
    if (!state.complete && Number.isFinite(heading)) state.ship.heading = wrap(heading);
    return state.ship.heading;
  }

  function turn(state, degrees) {
    return setHeading(state, state.ship.heading + degrees);
  }

  function boundedDistance(position, velocity, limit) {
    if (velocity > 0) return (limit - position) / velocity;
    if (velocity < 0) return -position / velocity;
    return Infinity;
  }

  function sail(state) {
    if (state.complete) return { ok: false, reason: "三座灯塔已收录，航程结束。" };
    const { ship } = state;
    const angle = ship.heading * RAD;
    const dx = Math.round(Math.sin(angle) * 1e10) / 1e10;
    const dy = -Math.round(Math.cos(angle) * 1e10) / 1e10;
    const reach = Math.min(STEP, boundedDistance(ship.x, dx, WIDTH), boundedDistance(ship.y, dy, HEIGHT));
    if (reach < 0.001) return { ok: false, reason: "船已抵达海图边缘，请转向海图内侧。" };
    ship.x = Math.round((ship.x + reach * dx) * 1000) / 1000;
    ship.y = Math.round((ship.y + reach * dy) * 1000) / 1000;
    state.trail.push({ x: ship.x, y: ship.y });
    if (state.trail.length > TRAIL_LIMIT) state.trail.shift();
    state.stats.sails++;
    return { ok: true, reason: reach < STEP ? "抵达海图边缘，请转向后继续。" : "已航行一个航段。" };
  }

  function distance(a, b) {
    return Math.hypot(a.x - b.x, a.y - b.y);
  }

  function measuredBearing(state) {
    const station = state.stations[state.activeIndex];
    const dx = station.x - state.ship.x;
    const dy = station.y - state.ship.y;
    if (dx === 0 && dy === 0) return state.ship.heading;
    const trueBearing = Math.atan2(dx, -dy) / RAD;
    const calibration = ((state.seed % 17 + state.activeIndex * 7) % 17 - 8) / 12;
    return wrap(Math.round((trueBearing + calibration) / 2) * 2);
  }

  function sectorName(relative) {
    const offset = Math.abs(relative);
    if (offset <= ALIGNMENT) return "船首";
    if (offset >= 162) return "船尾";
    const side = relative > 0 ? "右" : "左";
    if (offset < 67.5) return side + "前方";
    if (offset <= 112.5) return side + "舷";
    return side + "后方";
  }

  function peek(state) {
    if (state.complete) return null;
    const station = state.stations[state.activeIndex];
    const bearing = measuredBearing(state);
    const heading = state.ship.heading;
    const relative = wrap(bearing - heading + 180) - 180;
    const offset = Math.abs(relative);
    const range = distance(state.ship, station);
    const sector = sectorName(relative);
    let level = "微弱";
    if (range <= 105) level = "很强";
    else if (range <= 215) level = "清晰";
    else if (range <= 365) level = "适中";
    else if (range <= 530) level = "偏弱";
    return {
      bearing, heading, relative, distance: range, sector,
      side: sector === "船首" || sector === "船尾" ? "正中" : relative > 0 ? "右舷" : "左舷",
      front: offset < 67.5 ? "前方" : offset <= 112.5 ? "侧方" : "后方",
      level, aligned: offset <= ALIGNMENT, pan: Math.sin(relative * RAD),
      strength: 1 / (1 + Math.pow(range / 310, 1.35))
    };
  }

  function listen(state) {
    const cue = peek(state);
    if (cue) state.stats.listens++;
    return cue;
  }

  function record(state) {
    const cue = peek(state);
    if (!cue) return { ok: false, reason: "全部呼号已识别。" };
    if (!cue.aligned) {
      return { ok: false, reason: "信号在" + cue.sector + "。请转动船首，再收听一次。" };
    }
    if (state.observations.some(old => distance(old, state.ship) < BASELINE)) {
      return { ok: false, reason: "两次观测的位置太近。沿信号的侧向航行一段，再转回收听。" };
    }
    const observation = { x: state.ship.x, y: state.ship.y, bearing: cue.bearing, stationIndex: state.activeIndex };
    state.observations.push(observation);
    if (state.observations.length > OBSERVATION_LIMIT) state.observations.shift();
    return { ok: true, reason: "已将观测方位记入海图。", observation };
  }

  function has(object, keys) {
    return object !== null && typeof object === "object" && !Array.isArray(object) &&
      keys.every(key => Object.prototype.hasOwnProperty.call(object, key));
  }

  function within(value, min, max) {
    return Number.isFinite(value) && value >= min && value <= max;
  }

  function chartPoint(point) {
    return has(point, ["x", "y"]) && within(point.x, 0, WIDTH) && within(point.y, 0, HEIGHT);
  }

  function locate(state, point) {
    if (state.complete) return { ok: false, reason: "三座灯塔都已记入航海日志。" };
    const observations = state.observations;
    const separated = observations.some((a, i) => observations.slice(i + 1).some(b =>
      a.stationIndex === state.activeIndex && b.stationIndex === state.activeIndex && distance(a, b) >= BASELINE));
    if (!separated) return { ok: false, reason: "请从两个不同位置记录方位，再标记交点。" };
    if (!chartPoint(point)) return { ok: false, reason: "请在海图范围内选择方位线的交点。" };
    state.stats.guesses++;
    const station = state.stations[state.activeIndex];
    if (distance(point, station) > TOLERANCE) {
      return { ok: false, reason: "这个位置未收到灯塔应答。沿侧向多航行一段，再记录一条方位线。" };
    }
    station.found = true;
    state.activeIndex++;
    state.complete = state.activeIndex === state.stations.length;
    state.observations = [];
    state.pin = null;
    state.pingAt = 0;
    return { ok: true, reason: "收到" + station.name + "的应答。", station };
  }

  function boundedInt(value, max) {
    return Number.isSafeInteger(value) && within(value, 0, max);
  }

  function valid(state) {
    const fields = ["version", "seed", "ship", "trail", "observations", "stations", "pin", "pingAt",
      "activeIndex", "complete", "logTitle", "stats"];
    if (!has(state, fields) || state.version !== VERSION || !boundedInt(state.seed, 0xffffffff)) return false;
    if (typeof state.logTitle !== "string" || state.logTitle.length > 128) return false;
    if (!boundedInt(state.activeIndex, keepers.length) || state.complete !== (state.activeIndex === keepers.length)) return false;
    if (!chartPoint(state.ship) || !has(state.ship, ["heading"]) || !within(state.ship.heading, 0, 360) || state.ship.heading === 360) return false;
    if (state.pin !== null && !chartPoint(state.pin)) return false;
    if (!within(state.pingAt, 0, Number.MAX_SAFE_INTEGER)) return false;
    const statKeys = ["sails", "listens", "guesses"];
    if (!has(state.stats, statKeys) || !statKeys.every(key => boundedInt(state.stats[key], Number.MAX_SAFE_INTEGER))) return false;
    if (state.stats.guesses < state.activeIndex) return false;
    if (!Array.isArray(state.trail) || state.trail.length !== Math.min(state.stats.sails + 1, TRAIL_LIMIT)) return false;
    for (const point of state.trail) if (!chartPoint(point)) return false;
    const last = state.trail[state.trail.length - 1];
    if (last.x !== state.ship.x || last.y !== state.ship.y) return false;
    if (!Array.isArray(state.stations) || state.stations.length !== keepers.length) return false;
    const expected = makeStations(state.seed);
    for (let i = 0; i < expected.length; i++) {
      const actual = state.stations[i];
      const keys = Object.keys(expected[i]);
      if (!has(actual, keys) || actual.found !== (i < state.activeIndex)) return false;
      for (const key of keys) if (key !== "found" && actual[key] !== expected[i][key]) return false;
    }
    const obs = state.observations;
    if (!Array.isArray(obs) || obs.length > OBSERVATION_LIMIT || (state.complete && obs.length)) return false;
    for (let i = 0; i < obs.length; i++) {
      const item = obs[i];
      if (!chartPoint(item) || !has(item, ["bearing", "stationIndex"]) || item.stationIndex !== state.activeIndex) return false;
      if (!within(item.bearing, 0, 360) || item.bearing === 360) return false;
      for (let j = 0; j < i; j++) if (distance(item, obs[j]) < BASELINE) return false;
    }
    return true;
  }

  window.Voyage = Object.freeze({
    create, turn, setHeading, sail, peek, listen, record, locate, valid,
    width: WIDTH, height: HEIGHT, step: STEP, baseline: BASELINE, tolerance: TOLERANCE, version: VERSION
  });
})();

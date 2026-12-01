(() => {
  'use strict';

  const rate = 48000;
  const samplesPerMetre = 2 * rate / 343;
  const walls = ['north', 'east', 'south', 'west'];
  const cases = [
    { id: 'folio', title: '档案阅览室', subtitle: '四束回声，四面未知的墙。比较仪器移动前后的记录，复原阅览室的平面图。' },
    { id: 'gallery', title: '长廊展厅', subtitle: '在这座展厅，一次移动会改变回声的先后次序。追踪往返时间，为四面墙找到各自的峰。' },
    { id: 'depot', title: '旧仓库', subtitle: '仓库的两个测点都可能让回声交换次序。对照三份记录，找回四面墙的距离。' },
  ];
  const stations = {
    origin: { label: '原点', dx: 0, dy: 0 },
    east: { label: '向东 1 米', dx: 1, dy: 0 },
    north: { label: '向北 1 米', dx: 0, dy: 1 },
  };

  // Only observe() uses the fictional room geometry. The inversion receives measured samples.
  const roomRanges = {
    folio:   { north: 3.5,  east: 5.4, south: 7.4, west: 2.2 },
    gallery: { north: 3.05, east: 2.4, south: 5.0, west: 5.6 },
    depot:   { north: 5.15, east: 3.7, south: 2.9, west: 7.5 },
  };

  function rangeOffsets({ dx, dy }) {
    return { north: -dy, east: -dx, south: dy, west: dx };
  }

  function observe(caseId, station) {
    const offsets = rangeOffsets(stations[station]);
    return walls.map(wall => {
      const distance = roomRanges[caseId][wall] + offsets[wall];
      const sample = Math.round(distance * samplesPerMetre);
      // Uniform walls and geometric spreading keep gain independent of wall identity.
      return { sample, gain: Math.min(0.9, 2 * samplesPerMetre / sample) };
    }).sort((a, b) => a.sample - b.sample);
  }

  // A rectangular room gives exactly 4! bijections from wall names to original peaks.
  function permutations(remaining) {
    if (!remaining.length) return [[]];
    return remaining.flatMap((peak, i) => {
      const rest = remaining.filter((_, j) => j !== i);
      return permutations(rest).map(tail => [peak, ...tail]);
    });
  }
  const hypotheses = permutations([0, 1, 2, 3]).map(indices =>
    Object.fromEntries(walls.map((wall, i) => [wall, indices[i]]))
  );

  function candidates(observations, assignment = {}) {
    const { origin } = observations;
    const readings = ['east', 'north'].filter(key => observations[key]).map(key => ({
      offsets: rangeOffsets(stations[key]),
      samples: observations[key].map(p => p.sample).sort((a, b) => a - b),
    }));
    return hypotheses.filter(guess => {
      if (!walls.every(wall => assignment[wall] == null || assignment[wall] === guess[wall])) return false;
      return readings.every(({ samples, offsets }) => {
        const predicted = walls.map(wall =>
          origin[guess[wall]].sample + Math.round(offsets[wall] * samplesPerMetre)
        ).sort((a, b) => a - b);
        // Compare ordered *sets*: a wall's echo can cross another echo after the move.
        return predicted.every((sample, i) => Math.abs(sample - samples[i]) <= 1);
      });
    }).map(guess => ({ ...guess }));
  }

  function plan(originReading, assignment) {
    if (!hypotheses.some(guess => walls.every(wall => guess[wall] === assignment[wall]))) {
      throw new RangeError('Each wall needs one distinct original peak.');
    }
    const ranges = Object.fromEntries(walls.map(wall => [
      wall, originReading[assignment[wall]].sample / samplesPerMetre,
    ]));
    return { ...ranges, width: ranges.west + ranges.east, height: ranges.south + ranges.north };
  }

  const pingLength = 48;
  const ping = Float32Array.from({ length: pingLength }, (_, i) => {
    const t = i / (pingLength - 1);
    const envelope = Math.exp(-3 * t) * (1 + Math.cos(Math.PI * t)) / 2;
    return envelope * Math.cos(2 * Math.PI * 6000 * i / rate);
  });

  function trace(reading) {
    const last = Math.max(...reading.map(pulse => pulse.sample));
    const signal = new Float32Array(last + pingLength);
    for (const { sample, gain } of reading) {
      for (let i = 0; i < ping.length; i++) signal[sample + i] += gain * ping[i];
    }
    return signal;
  }

  globalThis.Survey = { rate, cases, stations, observe, candidates, plan, trace };
})();

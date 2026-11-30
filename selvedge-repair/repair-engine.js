(function () {
  'use strict';
  const Weave = typeof module !== 'undefined' && module.exports ? require('./weave.js') : window.Weave;
  const allModes = ['threading', 'tieup', 'treadling'];
  const four = [0, 1, 2, 3];

  function setMove(draft, move) {
    if (move.mode === 'tieup') draft.tieup[move.column][move.row] = move.value;
    else draft[move.mode][move.column] = move.value;
  }

  function mission(id, title, brief, preset, allowed, faults) {
    const target = Weave.cloneDraft(preset);
    const broken = Weave.cloneDraft(target);
    for (const [mode, column, row] of faults) {
      const value = mode === 'tieup' ? !broken.tieup[column][row] : row;
      setMove(broken, { mode, column, row, value });
    }
    return { id, title, brief, allowed, target, broken };
  }

  const missions = [
    mission('case-ridge', '走偏的山脊', '围巾上的一道山脊断了。沿着错点找出穿错综框的那根经线。',
      Weave.presets[0], ['threading'], [['threading', 5, 1]]),
    mission('case-windowpane', '少一拍的窗格', '学徒把两纬的踏板记错了。对照旧桌布，找回平纹原有的节拍。',
      Weave.presets[1], ['treadling'], [['treadling', 2, 1], ['treadling', 5, 0]]),
    mission('case-houndstooth', '缺角的千鸟', '两处系结抄错，千鸟格的尖角织钝了。看哪些错点总随同一块踏板出现。',
      Weave.presets[2], ['tieup'], [['tieup', 0, 2], ['tieup', 3, 0]]),
    mission('case-diamond', '错位的菱心', '菱纹该在折返点合拢。穿综与踩踏各错了一处，两条折线都需要校正。',
      Weave.presets[3], ['threading', 'treadling'], [['threading', 3, 0], ['treadling', 6, 3]]),
    mission('case-basket', '松脱的方格', '提篮的衬布织出大小不一的方格。检查成对走的经线，再查看踏板背面的系绳。',
      Weave.presets[4], ['threading', 'tieup'], [['threading', 1, 2], ['tieup', 1, 3], ['tieup', 3, 0]]),
    mission('case-ochre', '金线失序', '旧样本只留下金赭斜纹的正面。经线、系绳与踏板记录各有一处需要校回。',
      Weave.presets[5], allModes.slice(), [['threading', 2, 0], ['tieup', 2, 1], ['treadling', 7, 1]]),
  ];

  function score(draft, target) {
    let matches = 0;
    const wrong = Array.from({ length: 8 }, (_, pick) =>
      Array.from({ length: 8 }, (_, end) => {
        const same = Weave.warpOnTop(draft, end, pick) === Weave.warpOnTop(target, end, pick);
        if (same) matches++;
        return !same;
      })
    );
    return { matches, total: 64, wrong };
  }

  // Count changed intersections only where the proposed loom edit would act.
  function gain(draft, target, move) {
    let delta = 0;
    function count(end, pick, after) {
      if (Weave.warpOnTop(draft, end, pick) !== after) {
        delta += Weave.warpOnTop(target, end, pick) === after ? 1 : -1;
      }
    }
    if (move.mode === 'threading') {
      for (let pick = 0; pick < 8; pick++) count(move.column, pick, draft.tieup[draft.treadling[pick]][move.row]);
    } else if (move.mode === 'treadling') {
      for (let end = 0; end < 8; end++) count(end, move.column, draft.tieup[move.row][draft.threading[end]]);
    } else {
      for (let pick = 0; pick < 8; pick++) {
        if (draft.treadling[pick] !== move.column) continue;
        for (let end = 0; end < 8; end++) {
          if (draft.threading[end] === move.row) count(end, pick, move.value);
        }
      }
    }
    return delta;
  }

  function possibleMoves(draft, allowed) {
    const moves = [];
    for (const mode of allowed) {
      const columns = mode === 'tieup' ? 4 : 8;
      for (let column = 0; column < columns; column++) {
        for (const row of four) {
          const value = mode === 'tieup' ? !draft.tieup[column][row] : row;
          if (mode === 'tieup' || draft[mode][column] !== row) moves.push({ mode, column, row, value });
        }
      }
    }
    return moves;
  }

  function permutations(values) {
    if (!values.length) return [[]];
    return values.flatMap(n => permutations(values.filter(v => v !== n)).map(rest => [n, ...rest]));
  }

  const labels = permutations(four);
  const goalCache = new WeakMap();
  const bit = n => 1 << n;
  const has = (mask, n) => (mask & bit(n)) !== 0;

  function matrixBits(rows) {
    let bits = 0;
    for (const treadle of four) for (const shaft of four) {
      if (rows[treadle][shaft]) bits |= bit(treadle * 4 + shaft);
    }
    return bits;
  }

  // A relabelling of shafts and treadles leaves the fabric unchanged. Shafts
  // with identical lifts are freely interchangeable, as are equal treadles.
  // Encode all such solutions as at most 24 × 24 sets of acceptable settings.
  function goalFamilies(target) {
    if (goalCache.has(target)) return goalCache.get(target);
    const equivalentShafts = four.map(s => four.filter(k => four.every(t => target.tieup[t][s] === target.tieup[t][k])));
    const equivalentTreadles = four.map(t => four.filter(k => four.every(s => target.tieup[t][s] === target.tieup[k][s])));
    function options(assignments, equivalent, permutation) {
      return assignments.map(n => equivalent[n].reduce((mask, i) => mask | bit(permutation[i]), 0));
    }
    const goals = new Map();
    for (const shafts of labels) {
      const threading = options(target.threading, equivalentShafts, shafts);
      for (const treadles of labels) {
        const treadling = options(target.treadling, equivalentTreadles, treadles);
        let tieup = 0;
        for (const t of four) for (const s of four) {
          if (target.tieup[t][s]) tieup |= bit(treadles[t] * 4 + shafts[s]);
        }
        const key = [tieup, ...threading, ...treadling].join(',');
        if (!goals.has(key)) goals.set(key, { threading, treadling, tieup });
      }
    }
    const result = [...goals.values()];
    goalCache.set(target, result);
    return result;
  }

  function bitCount(mask) {
    let count = 0;
    while (mask) {
      mask &= mask - 1;
      count++;
    }
    return count;
  }

  function nearestGoal(draft, job) {
    const currentTieup = matrixBits(draft.tieup);
    const allowThreading = job.allowed.includes('threading');
    const allowTreadling = job.allowed.includes('treadling');
    const allowTieup = job.allowed.includes('tieup');
    let nearest = null;
    let best = Infinity;
    for (const goal of goalFamilies(job.target)) {
      const changedTies = goal.tieup ^ currentTieup;
      if (changedTies && !allowTieup) continue;
      let cost = bitCount(changedTies);
      for (let i = 0; i < 8 && cost < best; i++) {
        if (!has(goal.threading[i], draft.threading[i])) cost += allowThreading ? 1 : Infinity;
        if (!has(goal.treadling[i], draft.treadling[i])) cost += allowTreadling ? 1 : Infinity;
      }
      if (cost < best) {
        best = cost;
        nearest = goal;
      }
    }
    return nearest;
  }

  function advances(draft, goal, move) {
    if (move.mode === 'tieup') return has(goal.tieup, move.column * 4 + move.row) === move.value;
    const accepted = goal[move.mode][move.column];
    return !has(accepted, draft[move.mode][move.column]) && has(accepted, move.row);
  }

  function explain(move) {
    const column = move.column + 1;
    const row = move.row + 1;
    if (move.mode === 'threading') return '将第 ' + column + ' 根经线穿入第 ' + row + ' 综。';
    if (move.mode === 'treadling') return '织第 ' + column + ' 纬时，改踩第 ' + row + ' 块踏板。';
    return (move.value ? '系上' : '解开') + '第 ' + column + ' 块踏板与第 ' + row + ' 综之间的绳。';
  }

  function hint(draft, job) {
    const remaining = 64 - score(draft, job.target).matches;
    if (!remaining) return null;
    const moves = possibleMoves(draft, job.allowed);
    // Include one-move solutions outside the relabelling families, e.g. a
    // treadle that became unused during play and may now carry any tie-up.
    for (const move of moves) {
      move.gain = gain(draft, job.target, move);
      if (move.gain === remaining) return { mode: move.mode, column: move.column, row: move.row, value: move.value, why: explain(move) };
    }
    const goal = nearestGoal(draft, job);
    if (!goal) throw new RangeError('Locked loom settings are incompatible with this commission.');
    // Each selected edit reduces the distance to this exact solution by one.
    // Prefer the edit with the strongest immediate improvement on the cloth.
    let chosen = null;
    for (const move of moves) {
      if (advances(draft, goal, move) && (!chosen || move.gain > chosen.gain)) chosen = move;
    }
    return { mode: chosen.mode, column: chosen.column, row: chosen.row, value: chosen.value, why: explain(chosen) };
  }

  function randomFor(key) {
    let seed = 2166136261;
    for (const char of key) seed = Math.imul(seed ^ char.charCodeAt(0), 16777619) >>> 0;
    return length => {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      return Math.floor(seed / 4294967296 * length);
    };
  }

  function daily(dateKey) {
    if (typeof dateKey !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(dateKey)) throw new TypeError('Expected YYYY-MM-DD');
    const time = Date.parse(dateKey + 'T00:00:00Z');
    if (!Number.isFinite(time) || new Date(time).toISOString().slice(0, 10) !== dateKey) throw new RangeError('Invalid date');
    const roll = randomFor(dateKey);
    const preset = Weave.presets[roll(Weave.presets.length)];
    const job = mission('daily-' + dateKey, '每日委托 · ' + preset.name,
      '对照留存的样布，找出今天这份织谱中的错处。', preset, allModes.slice(), []);
    const count = 2 + roll(2);
    // Independent, visible faults. Reject a combination if a shortcut would
    // turn today's puzzle into a one-move repair.
    for (let attempt = 0; attempt < 8; attempt++) {
      job.broken = Weave.cloneDraft(job.target);
      const touched = new Set();
      for (let n = 0; n < count; n++) {
        const available = possibleMoves(job.broken, allModes).filter(move => {
          const key = move.mode + '/' + move.column + (move.mode === 'tieup' ? '/' + move.row : '');
          return !touched.has(key) && gain(job.broken, job.target, move) < 0;
        });
        const selected = available[roll(available.length)];
        touched.add(selected.mode + '/' + selected.column + (selected.mode === 'tieup' ? '/' + selected.row : ''));
        setMove(job.broken, selected);
      }
      const remaining = 64 - score(job.broken, job.target).matches;
      if (!possibleMoves(job.broken, allModes).some(move => gain(job.broken, job.target, move) === remaining)) return job;
    }
    // A pair of damaged ends with distinct shaft signatures is always visible.
    job.broken = Weave.cloneDraft(job.target);
    for (const column of [0, 5]) {
      const options = possibleMoves(job.broken, ['threading']).filter(move =>
        move.column === column && gain(job.broken, job.target, move) < 0);
      setMove(job.broken, options[0]);
    }
    return job;
  }

  const api = { missions, score, hint, daily };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  if (typeof window !== 'undefined') window.Repair = api;
})();

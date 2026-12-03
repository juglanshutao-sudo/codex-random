/* Discrete board logic. All transitions return a new state. */
(() => {
  'use strict';
  const doses = [3, 2, 1];
  const idFor = i => String.fromCharCode(65 + i);

  function check(level) {
    if (!level || typeof level.id !== 'string' || !/^[a-z-]{1,40}$/.test(level.id) ||
        !Array.isArray(level.rules) || level.rules.length < 3 || level.rules.length > 8) {
      throw Error('合约格式错误');
    }
    for (const rule of level.rules) {
      if (!Array.isArray(rule) || rule.length !== 3 || rule.some(n => !Number.isInteger(n)) ||
          rule[0] < 1 || rule[1] < rule[0] || rule[1] > 60 || rule[2] < 1 || rule[2] > 20) {
        throw Error('交单窗口或交期无效');
      }
    }
  }
  const piece = i => ({ id: idFor(i), heat: 0 });
  function start(level) {
    check(level);
    return { beat: 0, racks: [0,1,2].map(piece), front: 3, ledger: [], status: 'play', reason: null };
  }
  const ruleFor = (level, id) => level.rules[id.charCodeAt(0)-65];

  function preview(level, state, swap) {
    if (state.status !== 'play') throw Error('合约已结算');
    if (swap !== 'L' && swap !== 'R') throw Error('只能交换相邻器位');
    const k = swap === 'L' ? 0 : 1;
    const racks = state.racks.slice();
    [racks[k], racks[k+1]] = [racks[k+1], racks[k]];
    const fired = racks.map((p, i) => p ? { id:p.id, heat:p.heat+doses[i] } : null);
    const burnt = fired.filter(p => p && p.heat > ruleFor(level,p.id)[1]).map(p => p.id);
    const ready = burnt.length ? [] : fired.filter(p => p && p.heat >= ruleFor(level,p.id)[0]).map(p => p.id);
    return { beat:state.beat+1, racks:fired, ready, burnt };
  }

  function step(level, state, move) {
    if (typeof move !== 'string' || !/^[LR][-A-H]$/.test(move)) throw Error('无效动作');
    const [swap, sale] = move;
    const next = preview(level, state, swap);
    if (sale !== '-' && !next.ready.includes(sale)) throw Error('所选陶件本拍不可交单');
    const ledger = state.ledger.slice();
    let front = state.front;
    let racks = next.racks;
    let reason = null;
    if (next.burnt.length) {
      reason = { type:'over', ids:next.burnt };
    } else {
      if (sale !== '-') {
        const index = racks.findIndex(p => p?.id === sale);
        ledger.push({ id:sale, beat:next.beat, heat:racks[index].heat, zone:index });
        racks[index] = null;
      }
      racks = racks.map(p => p ?? (front < level.rules.length ? piece(front++) : null));
      const paid = new Set(ledger.map(row => row.id));
      const due = level.rules.map((rule,i) => rule[2] <= next.beat && !paid.has(idFor(i)) ? idFor(i) : null).filter(Boolean);
      if (due.length) reason = { type:'late', ids:due };
    }
    const status = reason ? 'lost' : ledger.length === level.rules.length ? 'won' : 'play';
    return { beat:next.beat, racks, front, ledger, status, reason };
  }

  function solve(level, state) {
    const memo = new Map();
    function visit(s) {
      if (s.status === 'won') return [];
      if (s.status === 'lost') return null;
      // All pieces before front absent from the board were dispatched exactly once.
      const key = JSON.stringify([s.beat,s.front,s.racks]);
      if (memo.has(key)) return memo.get(key);
      let best = null;
      for (const swap of ['L','R']) {
        const { ready, burnt } = preview(level,s,swap);
        if (burnt.length) continue;
        for (const sale of [...ready,'-']) {
          const move = swap+sale;
          const rest = visit(step(level,s,move));
          if (rest && (!best || rest.length+1 < best.length)) best = [move,...rest];
        }
      }
      memo.set(key,best);
      return best;
    }
    return { moves:visit(state), states:memo.size };
  }

  function replay(level, moves) {
    if (!Array.isArray(moves) || moves.length > 20) throw Error('回放过长或格式错误');
    return moves.reduce((s,m) => step(level,s,m), start(level));
  }
  // Losing states have no winning descendants, so a doomed history crosses this
  // boundary once. Prefer preserving the played swap to isolate the dispatch choice.
  function diagnose(level, moves) {
    const final = replay(level, moves);
    if (solve(level, final).moves !== null) return null;
    for (let turn = moves.length - 1; turn >= 0; turn--) {
      const prefix = moves.slice(0, turn);
      const before = replay(level, prefix);
      const actual = moves[turn];
      const other = actual[0] === 'L' ? 'R' : 'L';
      for (const swap of [actual[0], other]) {
        const forecast = preview(level, before, swap);
        if (forecast.burnt.length) continue;
        let best = null;
        for (const sale of [...forecast.ready, '-']) {
          const candidate = swap + sale;
          if (candidate === actual) continue;
          const next = step(level, before, candidate);
          const tail = solve(level, next).moves;
          if (tail !== null && (!best || tail.length < best.tail.length)) {
            best = { candidate, tail };
          }
          // A deferred handoff changes only the sale decision, preserving the shelf swap.
          if (swap === actual[0] && sale === '-' && tail !== null) {
            best = { candidate, tail };
            break;
          }
        }
        if (best) {
          return { beat:turn+1, prefix, actual, alternate:best.candidate,
            witness:[...prefix, best.candidate, ...best.tail] };
        }
      }
    }
    return null;
  }

  function encode(level, moves) {
    replay(level,moves);
    return ['HR1',level.id,...moves].join('/');
  }
  function decode(levels, raw) {
    if (typeof raw !== 'string' || raw.length > 128) throw Error('回放码格式错误');
    const [version, id, ...moves] = raw.trim().split('/');
    const level = levels.find(l => l.id === id);
    if (version !== 'HR1' || !level) throw Error('回放版本或合约编号无效');
    return { level, moves, state:replay(level,moves) };
  }
  globalThis.Heatwork = { start,preview,step,solve,replay,diagnose,encode,decode,ruleFor,idFor };
})();

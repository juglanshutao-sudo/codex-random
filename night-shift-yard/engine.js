(() => {
  'use strict';

  function setSwitches(current, settings) {
    const switches = { ...current };
    for (const [id, position] of Object.entries(settings || {})) {
      if (Object.hasOwn(switches, id) && (position === 0 || position === 1)) {
        switches[id] = position;
      }
    }
    return switches;
  }

  // Evaluate simultaneous moves before processing arrivals. A terminal is
  // occupied on the arrival tick and available again on the next tick.
  function settle(level, tick, switches, trains) {
    let reason = '';
    const active = trains.filter(train => train.status === 'moving');
    const occupants = new Map();
    const edges = new Map();

    function report(first, second, message) {
      first.status = 'failed';
      second.status = 'failed';
      if (!reason) reason = message;
    }

    for (const train of active) {
      const other = occupants.get(train.node);
      if (other) {
        const deployment = train.node === train.from || other.node === other.from;
        const conflict = deployment ? '发车线路被占用' : '同时驶入同一轨道节点';
        report(train, other, `${train.id} 与 ${other.id} ${conflict}。`);
      }
      occupants.set(train.node, train);
      if (train.from === train.node) continue;
      const reverse = edges.get(train.node)?.get(train.from);
      if (reverse) {
        report(train, reverse, `${train.id} 与 ${reverse.id} 在同一段轨道对向行驶。`);
      }
      if (!edges.has(train.from)) edges.set(train.from, new Map());
      edges.get(train.from).set(train.node, train);
    }

    for (const train of active) {
      if (train.status === 'failed') continue;
      const node = level.nodes[train.node];
      if (node.terminal === train.to) {
        train.status = 'arrived';
        train.deliveredAt = tick;
      } else if (node.terminal || !node.next?.length) {
        train.status = 'failed';
        if (!reason) reason = node.terminal
          ? `${train.id} 误入 ${node.terminal} 站台，计划目的地为 ${train.to} 站台。`
          : `${train.id} 驶入了没有出口的轨道。`;
      }
    }
    const delivered = trains.filter(train => train.status === 'arrived').length;
    let status = tick === 0 ? 'ready' : 'running';
    if (reason) {
      status = 'failed';
    } else if (delivered === trains.length) {
      status = 'won';
    } else if (tick >= level.maxTicks) {
      status = 'failed';
      reason = '调度时间已结束，仍有列车未到站。';
    }
    return { tick, switches, trains, delivered, status, reason };
  }

  function start(level, commands) {
    const switches = {};
    for (const node of Object.values(level.nodes)) {
      if (node.switch) switches[node.switch] = node.initial === 1 ? 1 : 0;
    }
    const trains = level.trains.map(train => ({
      id: train.id, to: train.to, node: train.origin, from: train.origin,
      status: train.at === 0 ? 'moving' : 'waiting'
    }));
    return settle(level, 0, setSwitches(switches, commands), trains);
  }

  function advance(level, state, departureSwitches, nextCommands) {
    const tick = state.tick + 1;
    const trains = state.trains.map((train, index) => {
      const next = { ...train, from: train.node };
      if (train.status === 'moving') {
        const node = level.nodes[train.node];
        next.node = node.next[node.switch ? departureSwitches[node.switch] : 0];
      } else if (train.status === 'waiting' && level.trains[index].at === tick) {
        next.status = 'moving';
      }
      return next;
    });
    return settle(level, tick, setSwitches(departureSwitches, nextCommands), trains);
  }

  function frame(level, commands = {}, tick = 0) {
    let state = start(level, commands?.[0]);
    const limit = Math.min(level.maxTicks, Math.floor(tick));
    while (state.tick < limit && state.status !== 'won' && state.status !== 'failed') {
      state = advance(level, state, state.switches, commands?.[state.tick + 1]);
    }
    return state;
  }

  // Minimum travel time ignores other trains. It gives a lower bound and
  // rules out a wrong branch as soon as a target platform is unreachable.
  function remainingDistances(level) {
    const previous = new Map();
    for (const [id, node] of Object.entries(level.nodes)) {
      for (const next of node.next || []) {
        if (!previous.has(next)) previous.set(next, []);
        previous.get(next).push(id);
      }
    }
    const platforms = new Map();
    for (const { to } of level.trains) {
      if (platforms.has(to)) continue;
      const queue = Object.keys(level.nodes).filter(id => level.nodes[id].terminal === to);
      const distances = new Map(queue.map(id => [id, 0]));
      for (let i = 0; i < queue.length; i++) {
        const node = queue[i];
        for (const source of previous.get(node) || []) {
          if (distances.has(source)) continue;
          distances.set(source, distances.get(node) + 1);
          queue.push(source);
        }
      }
      platforms.set(to, distances);
    }
    return platforms;
  }

  function solve(level) {
    const distances = remainingDistances(level);
    const visited = new Set();

    function search(state) {
      if (state.status === 'won') return {};
      if (state.status === 'failed') return null;
      const occupiedSwitches = new Set();
      for (const [i, train] of state.trains.entries()) {
        if (train.status === 'arrived') continue;
        const earliest = Math.max(state.tick, level.trains[i].at);
        const distance = distances.get(train.to).get(train.node) ?? Infinity;
        if (earliest + distance > level.maxTicks) return null;
        const id = level.nodes[train.node].switch;
        if (id && train.status === 'moving') occupiedSwitches.add(id);
      }
      const key = JSON.stringify([state.tick, Object.values(state.switches),
        state.trains.map(train => [train.node, train.status])]);
      if (visited.has(key)) return null;
      visited.add(key);

      const switchIds = [...occupiedSwitches];
      const changes = {};
      function choose(index) {
        if (index === switchIds.length) {
          const next = advance(level, state, setSwitches(state.switches, changes));
          const tail = search(next);
          if (!tail) return null;
          if (Object.keys(changes).length) tail[state.tick] = { ...changes };
          return tail;
        }
        const id = switchIds[index];
        const unchanged = choose(index + 1);
        if (unchanged) return unchanged;
        changes[id] = 1 - state.switches[id];
        const changed = choose(index + 1);
        delete changes[id];
        return changed;
      }
      return choose(0);
    }
    return search(start(level));
  }

  const api = { frame, solve };
  globalThis.YardEngine = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})();

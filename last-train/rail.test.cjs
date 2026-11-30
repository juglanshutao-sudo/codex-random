'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const Rail = require('./rail.js');

function line(nodes, edges, trains, limit = 7, switches = []) {
  return {
    nodes: nodes.map(([id, type = 'track']) => ({ id, type, label: id })),
    edges: edges.map(([a, b]) => ({ a, b })),
    trains: trains.map(([id, start, destination, previous = null]) => ({ id, name: id, start, destination, previous })),
    switches,
    limit,
  };
}

function play(level, actions, start = Rail.initial(level)) {
  return actions.reduce((state, action) => Rail.step(level, state, action), start);
}

const fork = line(
  [['始', 'station'], ['岔', 'switch'], ['北', 'terminal'], ['南', 'terminal']],
  [['始', '岔'], ['岔', '北'], ['岔', '南']], [['甲', '始', '南']], 4,
  [{ id: 'A', node: '岔', name: '甲岔', stem: '始', branches: ['北', '南'], initial: 0 }],
);

test('switches can be lined before the train arrives and keep their setting', () => {
  const start = Rail.initial(fork);
  const atSwitch = Rail.step(fork, start, { toggles: ['A'] });
  assert.equal(start.settings.A, 0);
  assert.equal(start.trains[0].node, '始');
  assert.equal(atSwitch.settings.A, 1);
  assert.equal(atSwitch.trains[0].node, '岔');
  assert.equal(Rail.step(fork, atSwitch, {}).status, 'won');
  assert.deepEqual(Rail.step(fork, start, { toggles: ['A'] }), atSwitch);
});

test('facing movements follow the selected branch and trailing movements use the stem', () => {
  const wrong = play(fork, [{}, {}]);
  assert.equal(wrong.status, 'lost');
  assert.match(wrong.reason, /北/);
  const fromBranch = { ...fork, trains: [{ id: '甲', name: '甲', start: '岔', previous: '南', destination: '始' }] };
  assert.equal(play(fromBranch, [{}]).status, 'won');
});

test('only stations and holding signals can hold a train, with one turn charged', () => {
  const level = line([['始', 'station'], ['灯', 'signal'], ['桥'], ['终', 'terminal']],
    [['始', '灯'], ['灯', '桥'], ['桥', '终']], [['甲', '始', '终']]);
  const hold = { holds: ['甲'] };
  const states = [hold, {}, hold, {}, hold].reduce((all, next) => [...all, Rail.step(level, all.at(-1), next)], [Rail.initial(level)]);
  assert.deepEqual(states.map(state => state.trains[0].node), ['始', '始', '灯', '灯', '桥', '终']);
  assert.deepEqual(states.map(state => Rail.canHold(level, state.trains[0])), [true, true, true, true, false, false]);
  assert.equal(states.at(-1).tick, 5);
});

test('a same-node collision includes a train waiting at a signal', () => {
  const level = line([['甲站', 'station'], ['灯', 'signal'], ['终', 'terminal']],
    [['甲站', '灯'], ['灯', '终']], [['甲', '甲站', '终'], ['乙', '灯', '终', '甲站']]);
  assert.equal(play(level, [{ holds: ['乙'] }]).status, 'lost');
  assert.equal(play(level, [{}, {}]).status, 'won');
});

test('opposing trains swapping ends of an edge collide between nodes', () => {
  const level = line([['西', 'terminal'], ['左', 'station'], ['右', 'station'], ['东', 'terminal']],
    [['西', '左'], ['左', '右'], ['右', '东']], [['甲', '左', '东', '西'], ['乙', '右', '西', '东']]);
  assert.match(play(level, [{}]).reason, /相撞/);
  assert.equal(Rail.solve(level), null);
});

test('a route into a dead end fails, reaching the last terminal on the time limit wins', () => {
  const dead = line([['甲', 'station'], ['尽头'], ['乙', 'terminal']], [['甲', '尽头']], [['车', '甲', '乙']]);
  assert.equal(play(dead, [{}]).status, 'lost');
  const short = { ...fork, limit: 2 };
  const won = play(short, [{ toggles: ['A'] }, {}]);
  assert.equal(won.status, 'won');
  assert.deepEqual(Rail.solve(short, won), []);
  assert.equal(Rail.step(short, won, {}), won);
  const expired = play(short, [{ holds: ['甲'] }, { holds: ['甲'] }]);
  assert.equal(expired.status, 'lost');
  assert.equal(expired.tick, 2);
  assert.equal(Rail.solve(short, expired), null);
});

test('all six dispatches are valid connected yards, each solvable before its deadline', () => {
  assert.equal(Rail.levels.length, 6);
  for (const level of Rail.levels) {
    const ids = new Set(level.nodes.map(node => node.id));
    assert.equal(ids.size, level.nodes.length);
    const connected = new Set([level.nodes[0].id]);
    for (let i = 1; i <= level.nodes.length; i += 1) {
      for (const { a, b } of level.edges) {
        assert.ok(ids.has(a) && ids.has(b));
        if (connected.has(a) || connected.has(b)) { connected.add(a); connected.add(b); }
      }
    }
    assert.equal(connected.size, ids.size);
    for (const s of level.switches) {
      const neighbors = level.edges.filter(e => e.a === s.node || e.b === s.node).map(e => e.a === s.node ? e.b : e.a);
      assert.deepEqual(neighbors.sort(), [s.stem, ...s.branches].sort());
    }
    const solution = Rail.solve(level);
    assert.ok(solution && solution.length <= level.limit, level.title);
    const won = play(level, solution);
    assert.equal(won.status, 'won', level.title);
    assert.ok(won.trains.every((train, i) => train.arrived && train.node === level.trains[i].destination));
    assert.ok(solution.some(action => action.toggles.length || action.holds.length));
    assert.equal(play(level, Array.from({ length: level.limit }, () => ({}))).status, 'lost');
  }
});

test('the final shift opens and resets an exit for a following train already committed to the ring', () => {
  const level = Rail.levels[5];
  const start = Rail.initial(level);
  assert.equal(Rail.canHold(level, start.trains[1]), false);
  const solution = Rail.solve(level, start);
  const changes = solution.flatMap(action => action.toggles);
  assert.ok(changes.filter(id => id === 'B').length >= 2);
  assert.ok(solution[0].holds.includes('lilac'));
  assert.equal(play(level, solution).status, 'won');
});

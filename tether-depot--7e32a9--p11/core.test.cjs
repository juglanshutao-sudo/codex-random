const test = require('node:test');
const assert = require('node:assert/strict');
const { parse, advance, initial, replay, scenarios, solve } = require('./core.js');

test('clear square tightens and reverse movement reels the rope', () => {
  const stage = parse('open', 2, ['#####','#O..#','#...#','#.BT#','#####']);
  const state = replay(stage, 'DRU');
  assert.equal(state.rope.length - 1, 1);
  assert.equal(replay(stage, 'DRUL').rope.length - 1, 0);
});

test('a full orbit about a pillar costs eight edges and reverse orbit pays them back', () => {
  const orb = parse('pillar', 8, ['#######','#O....#','#.#...#','#.....#','#..BT.#','#######']);
  assert.equal(replay(orb, 'RRDDLLUU').rope.length - 1, 8);
  assert.equal(replay(orb, 'RRDDLLUUDDRRUULL').rope.length - 1, 0);
});

test('blocked pushes are atomic and the shared replay rejects them', () => {
  const stage = parse('tiny', 1, ['#####','#OBT#','#...#','#####']);
  const state = initial(stage);
  assert.equal(advance(stage,state,'U').state, state);
  assert.throws(() => replay(stage,'U'));
  assert.equal(replay(stage,'R').won, true);
});

test('campaign solutions verify and their certified budgets cannot be reduced', () => {
  for (const stage of scenarios) {
    const moves = solve(stage);
    assert.ok(moves?.length);
    assert.equal(replay(stage,moves).won,true);
    assert.equal(solve({...stage,budget: stage.budget-1}),null);
  }
});

test('replay codes identify the intended bay while legacy moves use the selected bay', () => {
  const {decodeReplay, encodeReplay} = require('./core.js');
  assert.deepEqual(decodeReplay(encodeReplay(4, 'RL'),0), {index:4,moves:'RL'});
  assert.deepEqual(decodeReplay(' Dr ',2), {index:2,moves:'DR'});
  assert.throws(() => decodeReplay('TD1:missing:RL',0), /Unknown loading bay/);
  assert.throws(() => decodeReplay('TD2:turning-bay:RL',0), /Invalid Tether Depot/);
});

test('replay trace accepts the exact live run limit and rejects one extra move', () => {
  const {trace, MOVE_LIMIT} = require('./core.js');
  const moves = 'RL'.repeat(MOVE_LIMIT / 2);
  const states = trace(scenarios[1],moves);
  assert.equal(states.length, MOVE_LIMIT + 1);
  assert.deepEqual(states.at(-1), initial(scenarios[1]));
  assert.throws(() => trace(scenarios[1], moves + 'R'), /10,000 moves/);
});

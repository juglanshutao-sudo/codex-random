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

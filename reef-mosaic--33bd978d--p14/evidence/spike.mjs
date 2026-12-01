// Cut a single exit of a two-pool archipelago, then open a second exit.
import assert from 'node:assert/strict';
function disconnected(open) {
  const seen = new Set(['sea']), queue = ['sea'];
  for (const here of queue) {
    for (const [a, b] of open) {
      const next = a === here ? b : b === here ? a : null;
      if (next && !seen.has(next)) { seen.add(next); queue.push(next); }
    }
  }
  return ['A','B'].filter(id => !seen.has(id));
}
const passage = ['A','B'], west = ['sea','A'], east = ['sea','B'];
assert.deepEqual(disconnected([west,passage]), []);
assert.deepEqual(disconnected([passage]), ['A','B']);
assert.deepEqual(disconnected([east,passage]), []);
console.log('Initial: 0 enclosed; seal west: A+B enclosed (+2+3); with east exit open: 0 enclosed.');

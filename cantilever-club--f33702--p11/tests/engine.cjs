const assert = require('node:assert/strict');
const E = require('../engine.js');

// The final block can sit inside its immediate support while overturning the foot.
const lowerFailure = [
  { x: -2, w: 12, m: 1, bias: 0 },
  { x: 3, w: 10, m: 4, bias: 0 }
];
const c = E.contacts(lowerFailure);
assert.equal(c[0].stable, false);
assert.equal(c[1].stable, true);
assert.equal(c[0].center, 2);
// A neutral contact needs positive width; an exact torque tie is accepted.
assert.equal(E.contacts([{ x: 0, w: 10, m: 4, bias: 0 }])[0].stable, true);
assert.equal(E.contacts([{ x: 5, w: 10, m: 1, bias: -5 }])[0].stable, false);
console.log('core: lower failure, neutral edge, and point contact pass');

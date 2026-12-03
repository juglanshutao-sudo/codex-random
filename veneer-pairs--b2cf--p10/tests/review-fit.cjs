'use strict';

const assert = require('node:assert/strict');
const {test} = require('node:test');
const M = require('../model.js');

function rectangle(id, x, y = 20) {
  return {
    id, name: id, wood: 'maple', grain: 0,
    points: [[x, y], [x + 12, y], [x + 12, y + 15], [x, y + 15]],
  };
}

function makeProject(regions, cal = {}) {
  const project = {
    ...M.feather(), regions, back: false,
    cal: {...M.config, angle: 0, kerf: 0.4, plane: 'horizontal', ...cal},
  };
  return M.validate(project);
}

function twoRects(gap, cal) {
  return makeProject([rectangle('F01', 12), rectangle('F02', 24 + gap)], cal);
}

function between(value, low, high) {
  assert.ok(Number.isFinite(value) && value >= low - 1e-6 && value <= high + 1e-6,
    `witness ${value} outside [${low}, ${high}]`);
}

function neighbors(results, face) {
  return results.filter(issue => issue.face === face &&
    [issue.id, issue.other].sort().join('/') === 'F01/F02');
}

// The uncut strip is nominal gap minus two half-kerfs at zero tilt.
for (const [gap, expected] of [[0.20, 'merge'], [0.40, 'touch'], [2.00, null]]) {
  test(`nominal strip ${gap.toFixed(2)} mm at 0.40 mm kerf`, () => {
    const results = M.issues(twoRects(gap));
    if (expected === null) {
      assert.deepEqual(results, []);
      return;
    }
    for (const face of ['base-top', 'base-bottom']) {
      const found = neighbors(results, face);
      assert.ok(found.length, `missing ${face} risk: ${JSON.stringify(results)}`);
      for (const item of found) {
        assert.equal(item.kind, expected);
        between(item.point[0], 24 + gap - 0.20, 24.20);
        between(item.point[1], 19.80, 35.20);
      }
    }
  });
}

// A 45° cut travels a further 1 mm radially over a 1 mm top base.
test('separated at the entry face, fused on the lower base face', () => {
  const results = M.issues(twoRects(1.0, {baseT: 1, angle: 45}));
  assert.equal(neighbors(results, 'base-top').length, 0);
  assert.ok(neighbors(results, 'base-bottom').some(issue => issue.kind === 'merge'));
});

test('base reaches the board edge exactly at a 2 mm kerf', () => {
  const results = M.issues(makeProject([rectangle('F01', 1)], {kerf: 2}));
  for (const face of ['base-top','base-bottom']) {
    const issue = results.find(w => w.face === face && w.id === 'F01');
    assert.equal(issue?.kind, 'boundary-touch', JSON.stringify(results));
    between(issue.point[0], 0, 0);
  }
});

test('board breach on the lower face stays at the same physical point when viewed from behind', () => {
  const project = makeProject([rectangle('F01', 1.1)], {baseT: 1, angle: 45});
  const risks = M.issues(project);
  const edge = risks.find(issue => issue.id === 'F01' && issue.face === 'base-bottom');
  assert.equal(edge?.kind, 'boundary-break', JSON.stringify(risks));
  assert.equal(risks.some(issue => issue.face === 'base-top'), false);
  between(edge.point[0], -0.10, 0);
  assert.deepEqual(M.issues({...project, back: true}), risks);
});

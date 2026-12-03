// Two upright paper panels, viewed by +x and +y parallel cameras.
import assert from 'node:assert/strict';
function triangularLeaf(angle) {
  const radians = angle * Math.PI / 180;
  return [[0, 0], [12, 0], [4, 13]].map(([u, z]) =>
    [20 + u * Math.cos(radians), u * Math.sin(radians), z]);
}
const round = n => Math.round(n * 1e8) / 1e8;
const proj = (leaf, axis) => leaf.map(p => [round(p[axis]), p[2]]);
const positive = triangularLeaf(90), negative = triangularLeaf(-90);
assert.deepEqual(proj(positive, 0), proj(negative, 0));
assert.notDeepEqual(proj(positive, 1), proj(negative, 1));
const peak = triangularLeaf(45)[2];
assert.ok(Math.abs(peak[0] - (20 + Math.sqrt(8))) < 1e-8 && Math.abs(peak[1] - Math.sqrt(8)) < 1e-8);
console.log(JSON.stringify({frontPlus:proj(positive, 0),frontMinus:proj(negative, 0),
 sidePlus:proj(positive,1),sideMinus:proj(negative,1),peak45:peak,oneLampFalseAccept:1,twoLampFalseAccept:0},null,2));

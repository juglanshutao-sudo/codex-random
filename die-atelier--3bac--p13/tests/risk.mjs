import assert from 'node:assert/strict';
import {chance} from '../game.mjs';
const basic=['b','g','b','g','b','g'];
const variants={stock:basic, brass:['bb',...basic.slice(1)], glass:['gg',...basic.slice(1)], prism:['p',...basic.slice(1)]};
for(const [needB,needG] of [[3,1],[1,3],[2,2]]) {
  const values=Object.fromEntries(Object.entries(variants).map(([k,f])=>[k,+chance(f,needB,needG,4).toFixed(5)]));
  console.log(needB+' brass + '+needG+' glass',values);
  assert(values[needB>needG?'brass':'glass']>values.stock || needB===needG);
}
assert(chance(variants.brass,3,1,4)>chance(variants.glass,3,1,4));
assert(chance(variants.brass,1,3,4)<chance(variants.glass,1,3,4));

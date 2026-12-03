import assert from 'node:assert/strict';
import {square,setup,label,movesFrom} from '../rules.mjs';
const cases=[
 ['one arc','B2','C2',true],
 ['never capture a corner','A1','C2',false],
 ['own stones block all departures','B3 B2 B4 A3 C3','D2',false],
 ['multi-arc route','A2','D5',true]
];
for(const [kind,blue,red,expected] of cases){
  const from=square(blue.split(' ')[0]),to=square(red);
  const captures=movesFrom(setup(blue,red),from).filter(m=>m.to===to&&m.arcs);
  assert.equal(Boolean(captures.length),expected,kind);
  console.log(kind, captures.map(m=>m.arcs+' arc(s): '+m.path.map(label).join('→')).join(' | ')||'no captures');
}

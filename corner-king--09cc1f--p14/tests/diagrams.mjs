import assert from 'node:assert/strict';
import {layout,index,move,coord,surround} from '../engine.mjs';
import {choose} from '../ai.mjs';
const play=(b,s,f,t)=>move(b,s,index(f),index(t));
const taken=r=>r.captures.map(c=>coord(c.at)).sort();
function check(name,fn) {fn();console.log('PASS',name);}
check('2018 two-direction double / three-direction triple squash',()=>{
 const b=layout('C6 D7 E6 H10','B6 D8 F6 D3','G4');
 assert.deepEqual(taken(play(b,'D','D3','D6')),['C6','D7','E6']);
});
check('illustrated armed king closes a sandwich',()=>{
 const b=layout('D7 K8','C7','H7');
 assert.deepEqual(taken(play(b,'D','H7','E7')),['D7']);
});
check('king standing on throne takes four attackers',()=>{
 const b=layout('E6 G6 F5 B7','J4','F6');
 assert.equal(play(b,'A','B7','F7').result.reason,'king');
});
check('an enclosed spare attacker is not reported as a wall',()=>{
 const b=layout('F10 E9 G9 D8 H8 C7 I7 B6 J6 C5 I5 D4 H4 E3 G3 F2 F7','E6 G6','F6');
 const wall=surround(b);assert.equal(wall.length,16);assert(!wall.includes(index('F7')));
});
check('two separate cages do not make one ring around the whole side',()=>{
 const b=layout('C8 D7 C6 B7 I5 J4 I3 H4','I4','C7');
 assert.deepEqual(surround(b),[]);
});
check('AI takes an immediately available corner on its own turn',()=>{
 const b=layout('B7 K6','E8','A8');
 const [f,t]=choose({board:b,side:'D'});
 assert.equal(move(b,'D',f,t).result.reason,'escape');
});

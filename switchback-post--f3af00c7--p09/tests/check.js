const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const e=require('../engine'),courses=require('../courses');
const example=f=>JSON.parse(fs.readFileSync(path.join(__dirname,'../examples',f+'.json'),'utf8'));
test('封闭边界、擦角、通过两端却穿越内弯',()=>{
 const road=[[0,0,3,1],[2,0,3,4]];
 for(const [p,q,yes] of [[[0,1],[3,4],false],[[1,0],[3,2],true],[[0,0],[3,0],true],[[2,2],[2,2],true],[[1,3],[1,3],false]])assert.equal(e.covered(p,q,road),yes);
});
test('同笔按参数先后，逆行不盖戳，终点后越界取消整笔',()=>{
 const c={start:[0,1],roads:[[0,0,5,2]],gates:[.5,1.5,2.5].map(at=>({axis:0,at,lo:0,hi:2,dir:1}))};
 const fast={...e.initial(c),v:[3,0]};
 assert.equal(e.step(c,fast,[0,0]).status,'won');
 assert.equal(e.step({...c,gates:[c.gates[1],c.gates[0],c.gates[2]]},fast,[0,0]).gate,1);
 const reverse=e.step(c,{...fast,p:[3,2],v:[-3,0]},[0,0]);
 assert.equal(reverse.gate,0);assert.equal(reverse.events.length,3);
 assert.equal(e.step(c,{...fast,v:[6,0]},[0,0]).status,'crash');
 assert.equal(e.step(c,{...fast,p:[0,0]},[0,0]).status,'won');
});
test('三条最短回放与纸面坐标一致，错误坐标和结束后行车被拒绝',()=>{
 for(const c of courses){
  const ex=example(c.id+'-optimal'),solution=e.solve(c);
  assert.deepEqual(solution.actions,ex.actions);
  assert.deepEqual(e.fromPoints(c,ex.points),ex.actions);
  assert.equal(e.replay(c,ex.actions).at(-1).status,'won');
  assert.throws(()=>e.replay(c,[...ex.actions,[0,0]]));
 }
 const c=courses[0];
 assert.equal(e.replay(c,e.fromPoints(c,example('salt-crash').points)).at(-1).status,'crash');
 assert.match(e.replay(c,e.fromPoints(c,example('salt-reverse').points)).at(-1).events.join(),/逆向/);
 assert.throws(()=>e.fromPoints(c,[[1,1]]));
 assert.throws(()=>e.replay(c,[[2,0]]));
});

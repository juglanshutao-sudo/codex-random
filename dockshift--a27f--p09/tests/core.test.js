const test=require('node:test'),assert=require('node:assert/strict');
const Dock=require('../engine'),yards=require('../levels');
test('cargo hand-off leaves a gate occupied until the driver leaves; undo snapshot is exact',()=>{
  const b=Dock.parse(['#######','#@A!.a#','#######']);
  const a=Dock.replay(b,'R').state,u=Dock.replay(b,'RR').state,v=Dock.replay(b,'RRR').state;
  assert.equal(a.boxes[0],b.gates[0]);assert.equal(a.closed,0);assert.equal(u.player,b.gates[0]);
  assert.equal(u.closed,0);assert.equal(v.closed,1);assert.equal(Dock.move(b,v,'L'),null);
  assert.equal(Dock.key(Dock.move(b,u,'R').state),Dock.key(v));assert.equal(u.closed,0);
});
test('movement cannot push a train, enter water, cross a sealed gate, or substitute another cargo',()=>{
  const b=Dock.parse(['########','#@AB.ab#','########']);
  assert.equal(Dock.move(b,b.start,'R'),null);assert.equal(Dock.move(b,b.start,'U'),null);
  assert.equal(Dock.won(b,{...b.start,boxes:[...b.goals].reverse()}),false);
  assert.equal(Dock.won(b,{...b.start,boxes:[...b.goals]}),true);
  const g=Dock.parse(yards[1].rows),entry=g.gates[0];
  const same={...g.start,player:entry-1,boxes:[g.start.boxes[0]-g.width]};
  assert.notEqual(Dock.key(same),Dock.key({...same,closed:1}));
  assert(Dock.move(g,same,'R'));assert.equal(Dock.move(g,{...same,closed:1},'R'),null);
});
test('malformed yards, symbols, post-win moves and blocked certificates are rejected',()=>{
  for(const rows of [['###','@A#','###'],['####','#@?#','####'],['####','#@A#','####'],['###','#@.#','###']])assert.throws(()=>Dock.parse(rows));
  const b=Dock.parse(yards[0].rows);
  for(const seq of ['r','RRRL','DDD','RU?'])assert.throws(()=>Dock.replay(b,seq));
});
test('search differentiates resource limit, static deadlock, already solved berth',()=>{
  const b=Dock.parse(yards[0].rows);
  assert.equal(Dock.solve(b,b.start,0).status,'limit');
  assert.equal(Dock.solve(b,{...b.start,boxes:[b.goals[0]]},0).status,'solved');
  const g=Dock.parse(['#######','#A.@.a#','#######']);
  assert.equal(Dock.solve(g).status,'deadlock');
});
test('every original yard has a verified certificate and its known optimum',()=>{
  const costs=[[3,3],[4,8],[9,23],[6,24],[9,31],[12,32],[11,34],[16,53]];
  for(const [i,l] of yards.entries()){
    const b=Dock.parse(l.rows),result=Dock.solve(b),check=Dock.replay(b,result.route);
    assert.equal(result.status,'solved');assert(check.won);
    assert.deepEqual([check.pushes,check.steps],costs[i]);
    assert.equal(Dock.key(check.state),Dock.key(Dock.replay(b,result.route).state));
  }
});

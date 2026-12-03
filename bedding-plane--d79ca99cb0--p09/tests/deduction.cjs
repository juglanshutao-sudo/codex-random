const assert=require('node:assert/strict');
const {test}=require('node:test');
const E=require('../engine');
const {study}=require('../deduction');
function publicStudy(s,mode,cell) {
  const p=E.preview(s,mode,cell);
  const {map,activeIds}=E.evidenceForSection(s,p.rect);
  return study(map,p.rect,activeIds,mode,p.edge,E.solution);
}
const pairs=r=>r.outcomes.map(o=>[o.broken,o.lifted]);
test('same testimony gives identical possibilities, even when the hidden outcomes differ',()=>{
  const a=E.create(), b=E.create();b.groups=[[7,6,0],[10,9,3],[26,25,31]];b.seed='DIFFERENT';
  const left=publicStudy(a,'horizontal',8),right=publicStudy(b,'horizontal',8);
  assert.deepEqual(left,right);
  E.apply(a,'horizontal',8);E.apply(b,'horizontal',8);
  assert.notDeepEqual(a.status,b.status);
  console.log('indistinguishable boards:',left.total,'configurations;',pairs(left),'outcomes',a.status,b.status);
});
test('probe makes a previously uncertain line provably safe and another certain to fracture two',()=>{
  const s=E.create(), opening=publicStudy(s,'horizontal',14);
  E.apply(s,'probe',15);
  const good=publicStudy(s,'horizontal',14),bad=publicStudy(s,'horizontal',8);
  assert.ok(opening.outcomes.some(o=>o.broken>0));assert.deepEqual(pairs(good),[[0,1]]);
  assert.deepEqual(pairs(bad),[[2,1]]);
  assert.ok(good.total<opening.total);
  console.log('MARL-01 row 3/4 pre-probe',opening.total,pairs(opening),'post',good.total,pairs(good),
              'row 2/3 post',pairs(bad));
});
test('section-aware predictions include actual outcomes and witnesses are compatible',()=>{
  let studied=0;
  function inspect(s) {
    const visited=new Set();
    for(let cell=0;cell<36;cell++)for(const mode of ['horizontal','vertical']){
      const p=E.preview(s,mode,cell); if(p.error)continue;
      const key=JSON.stringify([p.rect,mode,p.edge]); if(visited.has(key))continue; visited.add(key);
      const result=publicStudy(s,mode,cell);
      assert.ok(result.total>0);
      const next=E.restore(E.save(s)); E.apply(next,mode,cell);
      const count=(status)=>next.status.filter(x=>x===status).length-s.status.filter(x=>x===status).length;
      assert.ok(result.outcomes.some(o=>o.broken===count('broken') && o.lifted===count('lifted')));
      for(const {witness} of result.outcomes){
        const footprints=witness.flatMap(w=>w.cells);
        assert.equal(new Set(footprints).size,footprints.length);
        for(const {id,cells} of witness){
          assert.ok(cells.every(i=>E.inside(p.rect,i)&&(!s.seen.includes(i)||E.owner(s,i)===id)));
          assert.ok(s.seen.filter(i=>E.owner(s,i)===id).every(i=>cells.includes(i)));
        }
      }
      studied++;
    }
  }
  for(let k=0;k<64;k++){
    const s=E.create('PROOF-'+k);inspect(s);E.apply(s,'probe',k%36);
    const m=E.solution(s.groups)[0];E.apply(s,m.mode,m.cell);inspect(s);
  }
  console.log('distinct cut forecasts checked before and after sectioning',studied);
});

const assert=require('node:assert/strict');
const {analyze,validate,at}=require('../engine.js');
const book=require('../examples/last-ferry.json');
const scene=book.scenes[0];
const actor=(name,marks,radius=.35)=>({name,radius,marks:marks.map(([t,x,y])=>({t,x,y,cue:''}))});
let count=0;
function test(name,fn){fn(); count++; console.log('ok',name)}
function equal(a,b){assert.ok(Math.abs(a-b)<1e-7, a+' ≠ '+b)}
function check(actors,sets=[]){return analyze({...scene,actors,sets})}
test('sample crosses between endpoints',()=>{validate(book); const [hit]=analyze(scene); equal(hit.time,4); equal(hit.dist,0); equal(hit.start,3.65);equal(hit.end,4.35)});
test('staggered end time cures sample',()=>{const s=structuredClone(scene);s.actors[1].marks[1].t=16;assert.equal(analyze(s).length,0)});
test('disjoint clocks split before interpolation',()=>{const a=actor('A',[[0,1,2],[8,9,2]]), b=actor('B',[[0,5,5],[2,5,5],[6,5,0]]);const [hit]=check([a,b]);assert.ok(hit.time>4&&hit.time<4.8);assert.ok(hit.dist<.5)});
test('single marks / before first / after last',()=>{const a=actor('A',[[3,2,4]]);assert.deepEqual(at(a,0),{x:2,y:4}); assert.deepEqual(at(a,7),{x:2,y:4});assert.equal(check([a,actor('B',[[0,2,4]])])[0].end,3)});
test('instantaneous only scene',()=>{assert.equal(check([actor('a',[[0,2,2]]),actor('b',[[0,2.1,2]])])[0].time,0)});
test('two separate encounters survive',()=>{let a=actor('a',[[0,1,2],[2,5,2],[4,1,2]]),b=actor('b',[[0,3,2]]);assert.equal(check([a,b]).length,2)});
const rect={name:'桌',x:4,y:3,w:2,h:1};
test('crosses rectangle before reaching endpoint',()=>{const [hit]=check([actor('A',[[0,1,3.5],[9,10,3.5]])],[rect]);equal(hit.dist,0);equal(hit.start,2.65);equal(hit.end,5.35)});
test('rounded corner and tangency',()=>{assert.equal(check([actor('a',[[0,3.7,2.7]])],[rect]).length,0);assert.equal(check([actor('a',[[0,2,2.65],[8,10,2.65]])],[rect]).length,0);assert.equal(check([actor('a',[[0,3.8,2.8]])],[rect]).length,1)});
test('parallel fixed spacing',()=>assert.equal(check([actor('a',[[0,1,2],[5,6,2]]),actor('b',[[0,2,2],[5,7,2]])]).length,0));
test('reject duplicate names and unordered/non-finite times',()=>{for(const bad of [b=>b.scenes[0].actors[1].name='守灯人',b=>b.scenes[0].actors[0].marks[1].t=0,b=>b.scenes[0].actors[0].marks[1].t=NaN,b=>b.scenes[0].sets[0].w=-2]){const b=structuredClone(book);bad(b);assert.throws(()=>validate(b));}});
console.log(count+' tests passed')

import assert from 'node:assert/strict';
import {advance,initial,layout,move,targets,index,coord,surround,readGame} from '../engine.mjs';
let count = 0;
function test(name,fn){fn(); console.log('PASS',++count,name);}
const ix=index;
const play=(b,s,f,t)=>move(b,s,ix(f),ix(t));
const caps=r=>r.captures.map(c=>coord(c.at)).sort();
test('24 attackers, 12 defenders, 1 king',()=>{
 const b=initial('opening').board;
 for(const [p,n] of Object.entries({A:24,D:12,K:1}))assert.equal(b.filter(c=>c===p).length,n);
});
test('ordinary active capture and original board untouched',()=>{
 const b=layout('B3 D5','C5','F6');const r=play(b,'A','B3','B5');
 assert.deepEqual(caps(r),['C5']);assert.equal(b[ix('C5')],'D');
});
test('one mover captures in two directions',()=>assert.deepEqual(caps(play(initial('fork').board,'D','D3','D6')),['C6','D7']));
test('moving into the sandwich is legal',()=>{
 const r=play(layout('B5 D5','C3','F6'),'D','C3','C5');
 assert.equal(r.board[ix('C5')],'D');
});
test('throne may be crossed but only king may rest there',()=>{
 const b=layout('C6','','D3');const legal=targets(b,ix('C6'));
 assert(legal.includes(ix('H6')));assert(!legal.includes(ix('F6')));
 assert(targets(layout('A5','','F3'),ix('F3')).includes(ix('F6')));
});
test('occupied throne protects defender and armed king anchors capture',()=>{
 assert.deepEqual(caps(play(layout('C4','E6','F6'),'A','C4','C6')),[]);
 assert.deepEqual(caps(play(layout('E6','D3','F6'),'D','D3','D6')),['E6']);
 assert.deepEqual(caps(play(layout('D3','E6','F6'),'A','D3','D6')),[]);
});
test('empty throne and corner are hostile, ordinary edge is neutral',()=>{
 assert.deepEqual(caps(play(layout('D3','E6','A6'),'A','D3','D6')),['E6']);
 assert.deepEqual(caps(play(layout('C4','B1','F6'),'A','C4','C1')),['B1']);
 assert.deepEqual(caps(play(layout('B4','A6','F6'),'A','B4','B6')),[]);
});
test('near throne three sides suffice; ordinary interior needs four',()=>{
 assert.equal(play(initial('throne').board,'A','B8','F8').result.reason,'king');
 const r=play(layout('B6 D6 C2','G7','C6'),'A','C2','C5');assert.equal(r.result,null);
 assert.equal(play(layout('B6 D6 C7 C2','G7','C6'),'A','C2','C5').result.reason,'king');
});
test('edge king needs sole remaining white and three attackers',()=>{
 assert.equal(play(initial('edge').board,'A','D6','B6').result,null);
 assert.equal(play(layout('A7 A5 D6 J8','','A6'),'A','D6','B6').result.reason,'king');
});
test('all defenders enclosed, gap stays open, outside defender prevents award',()=>{
 const b=initial('ring').board;assert.deepEqual(surround(b),[]);
 const r=play(b,'A','F10','F8');assert.equal(r.result.reason,'ring');assert.equal(r.result.cells.length,8);
 const outside=b.slice();outside[ix('J9')]='D';assert.equal(play(outside,'A','F10','F8').result,null);
});
test('only the king may occupy corners; noncorner board edge remains live',()=>{
 const b=initial('escape').board;assert.equal(play(b,'D','D11','A11').result.reason,'escape');
 assert.equal(play(b,'D','D11','C11').result,null);
 assert(!targets(layout('C11','','F6'),ix('C11')).includes(ix('A11')));
});
test('immobility is loss independently of ring or king capture',()=>{
 const b=layout('A2 B1','','F6');const r=play(b,'D','F6','F7');assert.equal(r.result,null);
 const locked=layout('A2','A3 B2 A5','D6');const z=play(locked,'D','D6','D7');assert.equal(z.result.reason,'immobile');
});
test('threefold uses same actor and full placement',()=>{
 const h=[initial('escape')];
 for(let i=0;i<2;i++)for(const [f,t] of [['D9','C9'],['B8','C8'],['C9','D9'],['C8','B8']])h.push(advance(h,ix(f),ix(t)));
 assert.equal(h.at(-1).result.reason,'repeat');
});
test('replay validates legality, terminal history, and version',()=>{
 const base={format:'corner-king/1',mode:'duo',start:'escape',moves:[['D11','A11']]};
 assert.equal(readGame(base).at(-1).result.reason,'escape');
 for(const corrupted of [{...base,format:'x'},{...base,moves:[['D11','B9']]},{...base,draw:true},{...base,moves:[...base.moves,['B8','B7']]}])assert.throws(()=>readGame(corrupted));
});
console.log(count+' rule groups passed.');

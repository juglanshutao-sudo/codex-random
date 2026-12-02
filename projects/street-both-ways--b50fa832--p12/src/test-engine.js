'use strict';
const assert=require('node:assert/strict'), S=require('./engine.js');
const eight=Array(8).fill('walk'), four=Array(4).fill('walk');
let paths=0;
for(const enter of ['D','M']) for (let mask=0;mask<8;mask++) for(const gift of ['blue','bill','photo']) {
 const path=[enter]; let n=0;
 for(let i=0;i<8;i++){
   path.push('walk'); const s=S.replay(path);
   if(S.sites[s.place] && ((1<<n++) & mask)) path.push('look');
 }
 path.push('post','send-'+gift);
 const out=S.replay(path), restored=S.replay(S.parse(S.pack(path)));
 assert.deepEqual(out,restored);assert.equal(out.stage,'ended');assert.equal(out.ending,gift);
 assert.equal(out.visited.filter(Boolean).length,9);paths++;
}
assert.equal(paths,48);
const centerA=['D','walk','look',...Array(3).fill('walk')];
const centerB=['M','walk','walk','look','walk','walk'];
assert.notEqual(S.echo(S.replay(centerA)),S.echo(S.replay(['D',...four])));
assert.notEqual(S.echo(S.replay(centerB)),S.echo(S.replay(['M',...four])));
const turned=S.replay([...centerA,'turn']);assert.equal(turned.visited[4],3);assert.equal(turned.first.blue,'d');
const other=S.replay([...centerA,'turn','turn','walk','walk','look','turn','walk','walk']);
assert.deepEqual(other.objects,['blue','photo']);assert.equal(S.echo(other),S.echo(turned));
const again=S.replay(['D','walk','look','turn','look','turn','look']);assert.equal(again.marks.blue,3);assert.equal(again.objects.length,1);
assert.throws(()=>S.replay(['D','walk','look','look']));
for (const invalid of [[],['D','turn','post'],['M','look'],['D',...eight,'walk'],['D','send-blue'],['M',...eight,'post','send-blue','turn'],['D',...eight,'post','send-unknown'],['D',null]]) {
 assert.throws(()=>S.parse(S.pack(invalid)));
}
for (const invalid of ['3','{}','{"version":4}', '{"work":"street-both-ways","version":1,"actions":{}}','{'])assert.throws(()=>S.parse(invalid));
const bounced=['M',...four,'turn',...four,'post','back','turn',...eight,'post','send-bill'];
assert.equal(S.replay(bounced).ending,'bill');
console.log('48 direction × object-selection × postage journeys end and round-trip exactly.');
console.log('Two approach histories, first voice and order, repeated rotation/inspection, one-sided early exit, corrupt saves, back from postage, double-back completion: PASS.');

assert.deepEqual(S.receipts(centerA.slice(0,-1)),[]);
const clipped=S.receipts(centerA);
assert.deepEqual(clipped,[{step:6,voice:'d',echo:S.echo(S.replay(centerA)),opened:false}]);
const readings=S.receipts([...centerA,'look','turn','look']);
assert.equal(clipped[0].opened,false);
assert.equal(readings.length,2);
assert.deepEqual(readings.map(v=>[v.step,v.voice,v.opened]),[[6,'d',true],[8,'m',true]]);
assert.match(readings[1].echo,/先认出她/);
assert.equal(S.receipts([...centerB,'turn'])[0].echo,S.echo(S.replay(centerB)));
console.log('Receipt stays preserve actual arrival/turn steps, voice, observed back, and the route-specific echo; an earlier prefix exposes no later knowledge: PASS.');

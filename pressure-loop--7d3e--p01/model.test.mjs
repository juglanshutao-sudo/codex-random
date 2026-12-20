import {test} from 'node:test';
import assert from 'node:assert/strict';
import {analyze} from './model.mjs';
const sample = 'reference,up,down\n0,0,0.1\n20,20.1,19.8\n100,100.8,100.2';
test('separates worst indication and direction difference, normalizes by span',()=>{
  const r=analyze(sample,1,0.5); assert.equal(r.span,100); assert.equal(r.maxError.at,100); assert.equal(r.maxGap.at,100);
  assert.ok(Math.abs(r.maxError.percent-.8)<1e-9); assert.ok(Math.abs(r.maxGap.percent-.6)<1e-9); assert.equal(r.overError,0); assert.equal(r.overGap,1);
});
test('uses max minus min with negative references and does not hide signs',()=>{
  const r=analyze('reference,up,down\n-50,-51,-49\n50,49,51',1,2);
  assert.deepEqual(r.rows[0],{x:-50,up:-51,down:-49,eu:-1,ed:1,gap:2});
  assert.equal(r.overError,0); assert.equal(r.overGap,0);
});
test('accepts copied TSV with BOM, CRLF and blank lines',()=>{
  assert.equal(analyze('\ufeffreference\tup\tdown\r\n\r\n0\t0\t0\r\n1\t1\t1',1,1).rows.length,2);
});
test('rejects partial, repeated, shuffled, and non-finite rows',()=>{
  for(const v of ['0,,0\n1,1,1','0,0,0\n0,1,1','1,1,1\n0,0,0','0,0,0\n1,Infinity,1','0,0,0\n1,1,1,1','0,0,0\n1,0x1,1'])
  assert.throws(()=>analyze('reference,up,down\n'+v,1,1),/第/);
});
test('rejects bad limits and impossible derived numbers',()=>{
  assert.throws(()=>analyze(sample,-1,0),/阈值/);
  assert.throws(()=>analyze('reference,up,down\n-1e308,0,0\n1e308,0,0',1,1),/跨度/);
});
test('warns against interpreting end points or closure as systematic separation',()=>{
 const r=analyze(sample,1,.5);
 assert.deepEqual(r.endpointOffsets,[.1,-.5999999999999943]); assert.equal(r.maxGap.at,100);
});
test('classifies decimal ties, just below, and just above the threshold exactly',()=>{
  for(const [up,want] of [['100.199',0],['100.2',0],['100.201',1],['1.002e2',0]]){
    const r=analyze('reference,up,down\n100,'+up+',100\n110,110,110',2,2);
    assert.deepEqual([r.overError,r.overGap],[want,want]);
  }
});
test('threshold uses all entered digits, not the rounded number input',()=>{
  const r=analyze('reference,up,down\n100,100.2,100\n110,110,110','1.999999999999999999','2.000');
  assert.deepEqual([r.overError,r.overGap],[1,0]);
});

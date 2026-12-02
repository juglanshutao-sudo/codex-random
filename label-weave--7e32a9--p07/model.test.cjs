const test = require('node:test');
const assert = require('node:assert/strict');
const {parse, pack, textGrid, project, reopen, edit, audit} = require('./model.js');

const source = '\uFEFF0\t4\tOuter "vowel"\r\n1\t2\tInner\r\n2\t3\tNext\r\n1\t1\tClick\r\n1\t1\tMarker\r\n\\\t-1\t4500\r\n';

test('partitions nested intervals and tied points while preserving source provenance', () => {
  const labels = parse(source);
  assert.deepEqual(labels.map(e => e.line), [1, 2, 3, 4, 5]);
  assert.deepEqual(labels[4].frequency, [-1, 4500]);
  assert.deepEqual(pack(labels).map(t => t.entries.map(e => e.id)), [[1], [2, 3], [4], [5]]);
  assert.match(textGrid(project('test.txt', labels)), /Outer ""vowel""/);
});

test('rejects malformed time and incomplete frequency with line diagnostics', () => {
  for (const bad of ['1\t0\tz','NaN\t2\tz','\t2\tz','0x0\t2\tz','0\t2','\\\t2\t3','1\t1\tz\n\\\t5\t4']) {
    assert.throws(() => parse(bad), /Line [12]/);
  }
});

test('packs with the optimal layer count across tied boundaries', () => {
  const data = Array.from({length: 180}, (_,i) => ({id:i+1,start:i%23,end:i%23+1+(i*11)%9,text:''}));
  const layers = pack(data);
  const peak = Math.max(...data.map(a => data.filter(b => b.start <= a.start && a.start < b.end).length));
  assert.equal(layers.length, peak);
  layers.forEach(t => t.entries.slice(1).forEach((e,i) => assert.ok(e.start >= t.entries[i].end)));
});

test('moves, trims, reopens and audits without data loss', () => {
  const p = project('test.txt', parse(source));
  assert.throws(() => edit(p,{assign:{2:'I1'}}), /overlaps/);
  assert.throws(() => edit(p,{assign:{4:'P2'}}), /same time/);
  assert.throws(() => edit(p,{end:2}), /at least/);
  const q = edit(p,{assign:{3:'I3'},names:{I1:'Speech'},end:6});
  assert.equal(textGrid(reopen(JSON.stringify(q))), textGrid(q));
  assert.match(audit(q), /Marker.*4500/);
  assert.match(textGrid(q), /name = "Speech"/);
  assert.match(textGrid(q), /xmax = 6/);
  assert.throws(() => reopen(JSON.stringify({...q,labels:[]})), /empty/i);
});

const test = require('node:test');
const assert = require('node:assert/strict');
const {resolve, verify, fromLabel, pair, compare} = require('./calendar.js');
const charter = {year:1325, rule:'julian', feast:'ascension', relation:'after', weekday:'mon'};
test('archival quitclaim and reverse endorsement', () => {
  const result = resolve(charter);
  assert.equal(result.easter.julian,'1325-04-07');
  assert.equal(result.feastDay.julian,'1325-05-16');
  assert.equal(result.date.julian,'1325-05-20');
  assert.equal(result.date.gregorian,'1325-05-28');
  assert.equal(result.date.weekday,'mon');
  assert.equal(result.shift,4);
  const checked = verify({...charter,label:'1325-05-20',civil:'julian'});
  assert.equal(checked.matches,true);
  assert.equal(checked.fromFeast,4);
  assert.equal(verify({...charter,label:'1325-05-13',civil:'julian'}).matches,false);
});
test('two different computus rules and one common day scale', () => {
  const r = compare(2024);
  assert.equal(r.gregorian.gregorian,'2024-03-31');
  assert.equal(r.julian.julian,'2024-04-22');
  assert.equal(r.julian.gregorian,'2024-05-05');
  assert.equal(r.difference,35);
  assert.equal(compare(2025).difference,0);
});
test('the same weekday strictly before and after', () => {
  assert.equal(resolve({...charter,weekday:'thu'}).shift,7);
  assert.equal(resolve({...charter,weekday:'thu',relation:'before'}).shift,-7);
});
test('cutovers and valid leap days', () => {
  for (const [profile, last, next, gap] of [
    ['rome1582','1582-10-04','1582-10-15','1582-10-12'],
    ['britain1752','1752-09-02','1752-09-14','1752-09-09']]){
    assert.equal(fromLabel(next,profile) - fromLabel(last,profile),1);
    assert.throws(()=>fromLabel(gap,profile), /改革/);
  }
  assert.throws(()=>fromLabel('1900-02-29','gregorian'));
  assert.equal(pair(fromLabel('1900-02-29','julian')).gregorian,'1900-03-13');
});
test('errors are actionable', () => {
  for (const bad of [{year:''},{year:4099.5},{rule:'mixed'},{feast:'local'},
    {relation:'near'},{weekday:'x'},{year:1300,rule:'gregorian'}]){
    assert.throws(()=>resolve({...charter,...bad}),Error);
  }
  assert.throws(()=>fromLabel('1752-9','julian'));
});
test('reopens old-format records in all modes and recomputes observations', () => {
  const desk = require('./calendar.js');
  for (const [mode,data] of [
    ['resolve',desk.resolve(charter)], ['compare',desk.compare(2024)],
    ['verify',desk.verify({...charter,label:'1325-05-13',civil:'julian'})]
  ]) {
    const original = desk.record(mode,data);
    const replay = desk.audit(JSON.stringify(original));
    assert.equal(replay.consistent,true);
    assert.deepEqual(replay.computed,original);
  }
});
test('audit localizes stale results and schema, omits no missing fields', () => {
  const desk = require('./calendar.js');
  const original = desk.record('resolve',desk.resolve(charter));
  original.result.date.julian='1325-05-19';
  delete original.result.date.jdn;
  original.assumptions.yearStart='Lady Day';
  const replay = desk.audit(JSON.stringify(original));
  assert.equal(replay.consistent,false);
  assert.deepEqual(replay.differences.map(d=>d.path).sort(),[
    'assumptions.yearStart','result.date.jdn','result.date.julian']);
  assert.equal(replay.computed.result.date.julian,'1325-05-20');
  assert.throws(()=>desk.audit('{'),/JSON/);
  assert.throws(()=>desk.audit('{"schema":"paschal-desk/2"}'),/版本/);
  assert.throws(()=>desk.audit(JSON.stringify({...original,result:{}})));
});

// Exercise both sides of the wire using an ordinary JavaScript JSON parser.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const caseURL = new URL('../examples/wide-integers.json', import.meta.url);
const caseData = JSON.parse(readFileSync(caseURL, 'utf8'));
const expectedInitial = 1152921504606846977n;
const expectedModulus = 1152921504606846979n;
const expectedIndex = 2n ** 128n;
assert.equal(BigInt(caseData.initial[0]), expectedInitial);
assert.equal(BigInt(caseData.modulus), expectedModulus);
assert.equal(BigInt(caseData.index), expectedIndex);
assert.equal(BigInt(caseData.coefficients[0]), -1n);

if (process.argv[2] === 'emit') {
  process.stdout.write(JSON.stringify(caseData));
  process.exitCode = 0;
} else if (process.argv[2] === 'check') {
  checkTrace(JSON.parse(readFileSync(0, 'utf8')));
} else {
  throw new Error('use emit to write a case or check to read a trace from stdin');
}

function checkTrace(trace) {
  assert.deepEqual(JSON.parse(JSON.stringify(trace)), trace);

  function checkLeaves(value) {
    if (typeof value === 'boolean') return;
    if (value !== null && typeof value === 'object') {
      for (const item of Object.values(value)) checkLeaves(item);
      return;
    }
    assert.equal(typeof value, 'string', 'found a numeric leaf subject to JSON.parse rounding');
    assert.match(value, /^(?:0|[1-9][0-9]*)$/);
    assert.equal(BigInt(value).toString(), value);
  }

  checkLeaves(trace);
  assert.equal(BigInt(trace.index), expectedIndex);
  assert.equal(BigInt(trace.modulus), expectedModulus);
  assert.equal(BigInt(trace.initial[0]), expectedInitial);
  assert.equal(BigInt(trace.coefficients[0]), expectedModulus - 1n);
  assert.equal(BigInt(trace.value), expectedInitial);
  assert.equal(trace.verification.value, trace.value);
  assert.equal(trace.verification.match, true);
  let remaining = expectedIndex;
  for (const row of trace.trace) {
    assert.equal(BigInt(row.index), remaining);
    assert.equal(BigInt(row.bit), remaining & 1n);
    assert.equal(row.odd_denominator_zero, true);
    assert.equal(row.denominator_product[1], '0');
    remaining >>= 1n;
  }
  assert.equal(remaining, 0n);
  assert.equal(trace.trace.length, 129);
  console.log(`Node ${process.versions.node} JSON.parse → JSON.stringify → Python → JSON.parse`);
  console.log(`index=${trace.index} modulus=${trace.modulus} initial=${trace.initial[0]}`);
  console.log(`rounds=${trace.rounds} result=${trace.value} witness=${trace.verification.value}`);
  console.log('PASS: integer leaves are canonical strings; BigInt parity, value and denominators agree');
}

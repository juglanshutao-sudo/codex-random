const { test, describe } = require('node:test');
const assert = require('node:assert/strict');

const wave = Number(process.env.QUARRY_WAVE || '1');
describe('ledger', () => {
  test('total', () => assert.equal(17 + 5, 22));
  test('arrival', () => assert.ok(wave >= 2, 'shipment not received'));
  test('tax', () => assert.equal(Math.round(9.5), 9));
  test.skip('remote sync', () => {});
  if (wave !== 2) test('legacy receipt', () => assert.ok(true));
});

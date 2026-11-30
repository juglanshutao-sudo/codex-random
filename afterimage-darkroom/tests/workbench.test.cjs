const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const { browserOptions, launch } = require('./browser.cjs');

test('a portrait print can be compared across its entire width and survives a missing original', browserOptions, async t => {
  const browser = await launch();
  t.after(() => browser.close());
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
  const dir = path.join(__dirname, '..');
  await page.route('http://localhost/**', route => {
    const resource = new URL(route.request().url()).pathname.slice(1) || 'index.html';
    return route.fulfill({ path: path.join(dir, resource) });
  });
  await page.goto('http://localhost/');
  await page.evaluate(() => DarkroomBench.ready);
  await page.locator('.negative-card').nth(2).click();
  await page.waitForFunction(() => document.querySelector('#photo-name').textContent === DarkroomPhotos[2].title);
  await page.locator('#save-print').click();
  await page.waitForFunction(() => document.querySelector('#album-count').textContent === '1');
  await page.locator('#open-album').click();
  await page.locator('.album-card').click();
  const geometry = await page.locator('#detail-original').evaluate(async img => {
    await img.decode();
    const frame = img.parentElement.getBoundingClientRect();
    return { ratio: frame.width / frame.height, expected: img.naturalWidth / img.naturalHeight };
  });
  assert.ok(Math.abs(geometry.ratio - geometry.expected) < 0.01);
  const area = await page.locator('#detail-comparison').boundingBox();
  await page.mouse.click(area.x + area.width * 0.15, area.y + area.height / 2);
  assert.equal(await page.locator('#detail-slider').inputValue(), '15');

  await page.locator('#detail-close').click();
  const original = await page.evaluate(() => {
    const saved = DarkroomPhotos[2].src;
    DarkroomPhotos[2].src = 'data:image/jpeg;base64,broken';
    return saved;
  });
  await page.locator('.album-card').click();
  await page.locator('#comparison-note').waitFor({ state: 'visible' });
  assert.equal(await page.locator('#detail-slider').inputValue(), '100');
  assert.equal(await page.locator('#detail-slider').isDisabled(), true);
  await page.locator('#detail-print').evaluate(img => img.decode());
  await page.locator('#detail-close').click();
  await page.evaluate(src => { DarkroomPhotos[2].src = src; }, original);
  await page.locator('.album-card').click();
  await page.locator('#detail-original').evaluate(img => img.decode());
  assert.equal(await page.locator('#detail-slider').isEnabled(), true);
});

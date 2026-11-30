const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const { browserOptions, launch } = require('./browser.cjs');

test('offline collection in Chromium', browserOptions, async t => {
  const script = path.resolve(__dirname, '../collection.js');
  const browser = await launch();
  t.after(() => browser.close());
  const page = await browser.newPage();
  await page.route('http://localhost/**', route => {
    if (route.request().url().endsWith('/collection.js')) {
      return fs.existsSync(script) ? route.fulfill({ path: script }) : route.fulfill({ status: 404 });
    }
    return route.fulfill({ contentType: 'text/html; charset=utf-8', body: '<canvas width="81" height="47"></canvas><script src="/collection.js"></script>' });
  });
  await page.goto('http://localhost/');
  assert.equal(await page.evaluate(() => typeof window.DarkroomCollection), 'object');

  await t.test('concurrent prints survive reload, remain distinct, and can be deleted', async () => {
    const first = await page.evaluate(async () => {
      const canvas = document.querySelector('canvas');
      const settings = { title: '远山', author: '林', year: 2024, exposure: 8, grade: 2, tone: 'warm' };
      const prints = await Promise.all([1, 2].map(() => DarkroomCollection.save({ canvas, ...settings })));
      return prints.map(print => print.id);
    });
    assert.equal(new Set(first).size, 2);
    await page.reload();
    const records = await page.evaluate(async () => {
      const prints = await DarkroomCollection.list();
      return prints.map(({ blob, ...fields }) => ({ ...fields, mime: blob.type, bytes: blob.size }));
    });
    assert.equal(records.length, 2);
    assert.ok(records[0].createdAt >= records[1].createdAt);
    for (const { id, createdAt, bytes, ...fields } of records) {
      assert.ok(first.includes(id));
      assert.ok(createdAt > 0 && bytes > 0);
      assert.deepEqual(fields, { title: '远山', author: '林', year: 2024, exposure: 8, grade: 2, tone: 'warm', mime: 'image/jpeg' });
    }
    await page.evaluate(id => DarkroomCollection.remove(String(id)), first[0]);
    assert.deepEqual(await page.evaluate(async () => (await DarkroomCollection.list()).map(p => p.id)), [first[1]]);
  });

  await t.test('exports full-resolution PNG and the saved JPEG', async () => {
    for (const ext of ['png', 'jpg']) {
      const [download] = await Promise.all([
        page.waitForEvent('download'),
        page.evaluate(async ext => {
          const print = { canvas: document.querySelector('canvas'), title: '远山' };
          if (ext === 'jpg') return DarkroomCollection.downloadSaved(await DarkroomCollection.save(print));
          await DarkroomCollection.download(print);
        }, ext),
      ]);
      assert.equal(download.suggestedFilename(), `远山.${ext}`);
      const bytes = fs.readFileSync(await download.path());
      if (ext === 'jpg') {
        assert.equal(bytes.readUInt16BE(), 0xffd8);
      } else {
        assert.equal(bytes.subarray(1, 4).toString(), 'PNG');
        assert.deepEqual([bytes.readUInt32BE(16), bytes.readUInt32BE(20)], [81, 47]);
      }
    }
  });

  await t.test('storage-denied save and list explain the problem in Chinese and recover on retry', async () => {
    const storage = await page.evaluateHandle(() => window.indexedDB);
    await page.evaluate(() => Object.defineProperty(window, 'indexedDB', { value: undefined, configurable: true }));
    for (const operation of ['list', 'save']) {
      await assert.rejects(page.evaluate(async operation => {
        await DarkroomCollection[operation]({ canvas: document.querySelector('canvas') });
      }, operation), /存储/);
    }
    await page.evaluate(db => Object.defineProperty(window, 'indexedDB', { value: db }), storage);
    assert.ok(await page.evaluate(async () => (await DarkroomCollection.list()).length > 0));
  });
});

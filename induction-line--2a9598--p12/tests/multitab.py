"""Run the P12 stale-rule regression in three same-origin Chromium tabs."""
import json
import unittest

from playwright.sync_api import sync_playwright

from review import deal, server

SAVE = 'orrery.induction.line.1'


class RulePersistence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.http = server()
        cls.url = f'http://127.0.0.1:{cls.http.server_port}/'
        cls.runtime = sync_playwright().start()
        cls.browser = cls.runtime.chromium.launch(executable_path='/usr/bin/chromium')
        print('Chromium', cls.browser.version, flush=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.runtime.stop()
        cls.http.shutdown()
        cls.http.server_close()

    def setUp(self):
        self.context = self.browser.new_context()
        self.addCleanup(self.context.close)

    def tab(self):
        page = self.context.new_page()
        page.goto(self.url)
        return page

    def record(self, page):
        return json.loads(page.evaluate('key => localStorage.getItem(key)', SAVE))

    def stale_selection(self, use_ledger, next_seed):
        a, b = self.tab(), self.tab()
        if use_ledger:
            b.click('#ledger')
            b.locator('#modal details summary').nth(2).click()
        if next_seed != 417:
            deal(a, next_seed)
        a.locator('.handcard').nth(0).click()
        raw = a.evaluate('key => localStorage.getItem(key)', SAVE)
        before = json.loads(raw)
        action = {'kind': 'test', 'value': 0}
        self.assertEqual((before['seed'], before['actions'], before['selected']), (next_seed, [action], 4))
        if use_ledger:
            b.click('.choose[data-r="2"]')
        else:
            b.select_option('#rule', '2')
        c = self.tab()
        after = self.record(c)
        c.click('#journal')
        journal = c.locator('#modal .series').inner_text()
        observed = (after['seed'], after['actions'], c.locator('#trials').inner_text(), journal)
        print('ledger' if use_ledger else 'dropdown', 'A:', next_seed, before['actions'],
              'after B, C restores:', observed, flush=True)
        self.assertEqual(observed[:3], (next_seed, [action], '5'))
        self.assertEqual(c.evaluate('key => localStorage.getItem(key)', SAVE), raw)
        self.assertIn('步骤 1 / 1', journal)
        self.assertIn(f'{next_seed:06d}', journal)

    def test_dropdown_after_action(self):
        self.stale_selection(False, 417)

    def test_open_ledger_after_action(self):
        self.stale_selection(True, 417)

    def test_dropdown_after_different_deal(self):
        self.stale_selection(False, 730412)

    def test_open_ledger_after_different_deal(self):
        self.stale_selection(True, 730412)

    def test_selection_only_and_same_seed_restart(self):
        a = self.tab()
        a.select_option('#rule', '0')
        a.reload()
        self.assertEqual(a.locator('#rule').input_value(), '0')
        a.click('#ledger')
        a.locator('#modal summary').nth(7).click()
        a.click('.choose[data-r="7"]')
        self.assertEqual(self.tab().locator('#rule').input_value(), '7')
        deal(a, 417)
        a.reload()
        self.assertEqual(a.locator('#rule').input_value(), '4')
        self.assertEqual(self.record(a)['actions'], [])
        a.select_option('#rule', '2')
        deal(a, 417)
        self.assertEqual(self.tab().locator('#rule').input_value(), '4')

    def test_stale_ledger_preserves_current_draft_and_terminal_claim(self):
        a, b = self.tab(), self.tab()
        b.click('#ledger')
        b.locator('#modal summary').nth(2).click()
        a.locator('.handcard').nth(0).click()
        a.select_option('#rule', '7')
        b.click('.choose[data-r="2"]')
        c = self.tab()
        self.assertEqual(c.locator('#rule').input_value(), '7')
        self.assertEqual(c.locator('#trials').inner_text(), '5')
        c.click('#claim')
        c.click('#confirm')
        self.assertTrue(c.get_by_role('heading', name='规则已破译').is_visible())
        terminal = self.record(c)
        a.select_option('#rule', '0')
        restored = self.tab()
        self.assertEqual(self.record(restored), terminal)
        self.assertTrue(restored.locator('#rule').is_disabled())
        restored.click('#journal')
        self.assertIn('步骤 2 / 2', restored.locator('#modal .series').inner_text())
        restored.click('#prev')
        self.assertIn('步骤 1 / 2', restored.locator('#modal .series').inner_text())

    def test_existing_format_one_choice(self):
        a = self.tab()
        old = {'format': 1, 'seed': 417, 'actions': [{'kind': 'test', 'value': 0}], 'selected': 0}
        a.evaluate('([key, value]) => localStorage.setItem(key, JSON.stringify(value))', [SAVE, old])
        a.reload()
        self.assertEqual(a.locator('#rule').input_value(), '0')
        self.assertEqual(a.locator('#trials').inner_text(), '5')


if __name__ == '__main__':
    unittest.main(verbosity=2)

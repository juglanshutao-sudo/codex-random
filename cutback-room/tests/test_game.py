"""Run with python -m unittest discover -s cutback-room/tests -v (requires Playwright)."""

import os
import shutil
import threading
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
REELS = (
    ("末班渡口", "KRFMB", "BF"),
    ("屋顶放映", "VHQDN", "VD"),
    ("凌晨付印", "SCWJP", "JW"),
)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class CutbackGame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(ROOT)))
        cls.addClassCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cls.addClassCleanup(server.shutdown)
        cls.url = f"http://127.0.0.1:{server.server_port}/"
        playwright = sync_playwright().start()
        cls.addClassCleanup(playwright.stop)
        executable = os.environ.get("CHROMIUM_PATH") or shutil.which("chromium")
        cls.browser = playwright.chromium.launch(executable_path=executable)
        cls.addClassCleanup(cls.browser.close)

    def open_game(self, **options):
        context = self.browser.new_context(**options)
        self.addCleanup(context.close)
        page = context.new_page()
        page.goto(self.url)
        return page

    def assert_png(self, download, context):
        with TemporaryDirectory() as directory:
            path = Path(directory) / download.suggested_filename
            download.save_as(path)
            self.assertEqual(path.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
            decoder = context.new_page()
            try:
                decoder.set_content('<input type="file">')
                file_input = decoder.locator("input")
                file_input.set_input_files(path)
                dimensions = file_input.evaluate("""async input => {
                    const bitmap = await createImageBitmap(input.files[0]);
                    return [bitmap.width, bitmap.height];
                }""")
                self.assertEqual(dimensions, [1600, 2272])
            finally:
                decoder.close()

    def test_restore_all_reels_then_reset_one(self):
        page = self.open_game(viewport={"width": 1440, "height": 960})
        clips = page.locator("#strip button")
        for index, (title, order, sounds) in enumerate(REELS):
            with self.subTest(reel=title):
                expect(page.locator("#case-title")).to_have_text(title)
                page.click("#verify")
                expect(page.locator("#feedback")).to_contain_text("已接对")
                for position, frame in enumerate(order):
                    clip = page.locator(f'[data-frame="{frame}"]')
                    ids = clips.evaluate_all("clips => clips.map(c => c.dataset.frame)")
                    if ids[position] != frame:
                        clip.drag_to(clips.nth(position))
                page.click("#verify")
                expect(page.locator("#dialog-heading")).to_have_text("给画面配声")
                first, second = page.locator("[data-link]").all()
                check = page.locator('[data-act="check-sound"]')
                check.click()
                expect(page.locator("#sync-msg")).to_contain_text("请先")
                first.select_option(sounds[0])
                page.reload()
                page.click("#verify")
                expect(first).to_have_value(sounds[0])
                expect(second).to_have_value("")
                second.select_option(sounds[0])
                check.click()
                expect(page.locator("#sync-msg")).to_contain_text("还没有对齐")
                second.select_option(sounds[1])
                check.click()
                expect(page.locator("#dialog-heading")).to_contain_text(title + "》已修复")
                if index == 0:
                    with page.expect_download() as result:
                        page.click('[data-act="export"]')
                    self.assert_png(result.value, page.context)
                    page.clock.install()
                    page.click('[data-act="project"]')
                    subtitles = []
                    for frame in order:
                        expect(page.locator(f'[data-frame="{frame}"]')).to_have_attribute("aria-pressed", "true")
                        expect(page.locator("#subtitle")).to_be_visible()
                        subtitles.append(page.locator("#subtitle").inner_text())
                        page.clock.run_for(3000)
                    self.assertEqual(len(set(subtitles)), len(order))
                    self.assertNotIn("", subtitles)
                    expect(page.locator("#subtitle")).to_be_hidden()
                    page.click("#verify")
                page.click('[data-act="next-reel"]')

        expect(page.locator(".library-status", has_text="已修复")).to_have_count(3)
        page.click('[data-case="cinema"]')
        page.click("#verify")
        page.click('[data-act="reset"]')
        page.click('[data-act="confirm-reset"]')
        page.reload()
        expect(page.locator("#verify")).to_contain_text("核对剪辑")
        page.click("#library")
        expect(page.locator('[data-case="cinema"]')).to_contain_text("待剪辑")
        expect(page.locator(".library-status", has_text="已修复")).to_have_count(2)

    def test_corrupt_completed_soundtrack_reopens_sound_sync(self):
        page = self.open_game()
        page.evaluate("""() => {
            const key = 'cutback-room:v1', save = JSON.parse(localStorage.getItem(key));
            Object.assign(save.reels.ferry, {order: [...'KRFMB'], stage: 2, links: ['X', 'F']});
            localStorage.setItem(key, JSON.stringify(save));
        }""")
        page.reload()
        expect(page.locator("#verify")).to_contain_text("匹配声轨")
        page.click("#verify")
        expect(page.locator('[data-link="0"]')).to_have_value("")
        expect(page.locator('[data-link="1"]')).to_have_value("F")

    def test_mobile_clues_and_offscreen_frame(self):
        page = self.open_game(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
        expect(page.locator("#note-prev")).to_be_disabled()
        page.tap("#note-next")
        note = page.locator('[data-note="1"]')
        expect(note).to_be_visible()
        note.tap()
        expect(note).to_have_attribute("aria-pressed", "true")
        page.tap("#note-next")
        expect(page.locator("#note-next")).to_be_disabled()
        page.tap("#note-prev")
        expect(note).to_have_attribute("aria-pressed", "true")

        strip = page.locator("#strip")
        self.assertTrue(strip.evaluate("s => s.scrollWidth > s.clientWidth"))
        for _ in range(4):
            page.tap("#next")
        last = page.locator('[data-frame="F"]')
        expect(last).to_have_attribute("aria-pressed", "true")
        self.assertGreater(strip.evaluate("s => s.scrollLeft"), 0)
        page.tap("#move-back")
        expect(strip.locator("button").nth(3)).to_have_attribute("data-frame", "F")
        page.keyboard.press("Shift+ArrowLeft")
        expect(strip.locator("button").nth(2)).to_have_attribute("data-frame", "F")


if __name__ == "__main__":
    unittest.main()

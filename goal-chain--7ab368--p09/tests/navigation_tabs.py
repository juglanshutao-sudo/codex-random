"""Same-origin Chromium regression for Goal Chain navigation and replay."""
import json
import shutil
import threading
from functools import partial
from http.server import ThreadingHTTPServer

from playwright.sync_api import sync_playwright



def book(page):
    return page.evaluate("JSON.parse(localStorage.getItem('endline.club.1'))")


def actions(page, chapter):
    return book(page)["records"][chapter]["actions"]


def ball(page):
    return page.locator("#grid .ball").get_attribute("data-cell")


def play(page, square):
    page.locator(f'[data-cell="{square}"]').click()


def open_tab(context, url):
    page = context.new_page()
    page.goto(url)
    page.locator("#grid .ball").wait_for()
    return page


def run(browser, url, log=print):
    jump = [{"type": "jump", "to": 12}]
    place = [{"type": "place", "to": 32}]
    with browser.new_context() as context:
        a = open_tab(context, url)
        b = open_tab(context, url)
        play(a, "D2")
        b.reload()
        assert ball(b) == "D2"
        b.click("#duel")
        fresh_control = actions(b, "switchback")
        log("Control (B reloads before navigating):", fresh_control)
        assert fresh_control == jump

    with browser.new_context() as context:
        a = open_tab(context, url)
        b = open_tab(context, url)
        assert ball(a) == ball(b) == "D4"
        play(a, "D2")
        after_jump = actions(a, "switchback")
        assert after_jump == jump and ball(a) == "D2"
        b.click("#duel")
        after_nav = actions(b, "switchback")
        c = open_tab(context, url)
        c.reload()
        assert c.locator("#duel").evaluate("el => el.classList.contains('active')")
        c.click("#tactics")
        observed = dict(after_jump=after_jump, after_stale_navigation=after_nav,
                        fresh_tab_after_reload=ball(c), fresh_tab_actions=actions(c, "switchback"))
        log("A jump / B navigation / fresh C:", json.dumps(observed))
        assert after_nav == jump and observed["fresh_tab_after_reload"] == "D2" and observed["fresh_tab_actions"] == jump, observed

        # Stale B's actual duel move must save its own game; C is still in switchback.
        play(b, "F4")
        assert actions(b, "duel") == place and actions(b, "switchback") == jump
        resumed = open_tab(context, url)
        assert resumed.locator("#duel").evaluate("el => el.classList.contains('active')"), "latest played game must reopen"
        resumed.close()
        # Observe calls without substituting the browser's native storage.
        c.evaluate("""() => {
          window.replayWrites = [];
          const setItem = Storage.prototype.setItem;
          Storage.prototype.setItem = function(key, value) {
            window.replayWrites.push(key);
            return setItem.call(this, key, value);
          };
        }""")
        c.click("#replay")
        c.click("#next")
        a.click("#undo")
        before_exit = a.evaluate("JSON.stringify({...localStorage})")
        c.click("#exit")
        assert c.evaluate("JSON.stringify({...localStorage})") == before_exit
        assert c.evaluate("replayWrites") == []
        assert ball(c) == "D4" and actions(c, "duel") == place
        log("Replay including exit: 0 storage writes; after A undid D2, live ball D4; duel F4 retained.")

        play(c, "D2")
        c.click("#restart")
        c.click("#resetConfirm")
        c.reload()
        assert ball(c) == "D4" and actions(c, "switchback") == [] and actions(c, "duel") == place
        c.click("#duel")
        c.reload()
        assert c.locator('[data-cell="F4"]').get_attribute("aria-label") == "F4 桥子"
        log("Confirmed restart + reload: switchback empty at D4; duel F4 survives its own reload.")

    # On upgrade an existing endline.club.1 book has no separate navigation key.
    with browser.new_context() as context:
        legacy = open_tab(context, url)
        legacy_book = {
            "selected": "duel", "chapter": "retreat",
            "records": {"duel": {"format": "endline/1", "id": "duel", "actions": place},
                        "switchback": {"format": "endline/1", "id": "switchback", "actions": jump}},
        }
        legacy.evaluate("(value) => localStorage.setItem('endline.club.1', JSON.stringify(value))", legacy_book)
        legacy.reload()
        assert legacy.locator('[data-cell="F4"]').get_attribute("aria-label") == "F4 桥子"
        legacy.click("#tactics")
        assert legacy.locator("#chapterSelect").input_value() == "retreat"
        legacy.select_option("#chapterSelect", "switchback")
        legacy.reload()
        assert ball(legacy) == "D2" and book(legacy) == legacy_book
        log("Legacy book: resumed duel F4, remembered retreat, selected switchback D2; records unchanged.")


if __name__ == "__main__":
    from browser import Quiet, ROOT
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(ROOT))) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
                print("Chromium", browser.version, flush=True)
                run(browser, f"http://127.0.0.1:{server.server_port}/")
        finally:
            server.shutdown()

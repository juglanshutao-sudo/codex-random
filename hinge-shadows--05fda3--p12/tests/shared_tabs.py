"""Exercise the game's actual controls in two Chromium tabs on the same origin."""
import argparse
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

from browser import fold, server


def act(page, number):
    page.locator("#acts button").nth(number - 1).click()


def state(page):
    return page.evaluate("""() => ({
        act: document.querySelector('#actno').textContent,
        angles: Array.from(document.querySelectorAll('#joints button'),
            b => parseInt(b.textContent.split('·')[1])),
        moves: parseInt(document.querySelector('#moves').textContent)
    })""")


def snapshot(label, a, b):
    raw = b.evaluate("""() => Object.fromEntries(Object.keys(localStorage).sort()
        .map(key => [key, JSON.parse(localStorage.getItem(key))]))""")
    print(json.dumps({"step": label, "A": state(a), "B": state(b), "storage": raw},
                     ensure_ascii=False), flush=True)


def verify_legacy_save(browser, url):
    legacy = {"index": 1, "games": [
        {"angles": [90, -90], "completed": True, "moves": 5},
        {"angles": [0, 45, -45], "completed": False, "moves": 8},
    ]}
    origin = {"origin": url.rstrip("/"), "localStorage": [
        {"name": "tide-mail-play-v1", "value": json.dumps(legacy)}
    ]}
    with browser.new_context(storage_state={"cookies": [], "origins": [origin]}) as ctx:
        page = ctx.new_page()
        page.goto(url)
        page.locator("#angles button").last.wait_for()
        second = {"act": "第二场", "angles": [0, 45, -45], "moves": 8}
        assert state(page) == second
        act(page, 1)
        assert state(page) == {"act": "第一场", "angles": [90, -90], "moves": 5}
        page.locator("#restart").click()
        page.reload()
        page.locator("#angles button").last.wait_for()
        assert state(page) == {"act": "第一场", "angles": [45, -45], "moves": 0}
        assert "✓" in page.locator("#acts button").first.inner_text()
        act(page, 2)
        assert state(page) == second
        assert page.evaluate("JSON.parse(localStorage.getItem('tide-mail-play-v1'))") == legacy
        print("Legacy save: last act, both poses and completion restored; Act 1 restart "
              "survives reload while untouched Act 2 still has eight moves.")


def verify(screenshot=None):
    with server() as url, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
        with browser.new_context() as ctx:
            a, b = ctx.new_page(), ctx.new_page()
            for page in (a, b):
                page.goto(url)
                page.locator("#angles button").last.wait_for()
            print(f"Chromium {browser.version}, two tabs, origin {url}", flush=True)
            start = {"act": "第一场", "angles": [45, -45], "moves": 0}
            moved = {"act": "第一场", "angles": [-90, -45], "moves": 1}
            assert state(a) == state(b) == start
            snapshot("both open", a, b)
            fold(a, 1, -90)
            assert state(a) == moved
            snapshot("A folds Act 1", a, b)
            act(b, 2)
            snapshot("B only browses to Act 2", a, b)
            for page in (a, b):
                page.reload()
                page.locator("#angles button").last.wait_for()
            snapshot("both refreshed", a, b)
            for page in (a, b):
                act(page, 1)
            snapshot("both revisit Act 1", a, b)
            if screenshot:
                a.locator(".controls").screenshot(path=screenshot)
            assert state(a) == state(b) == moved, "Act 1 lost after B's navigation and refresh"

            act(b, 2)
            fold(b, 1, 0)
            second_move = {"act": "第二场", "angles": [0, 45, -45], "moves": 1}
            assert state(b) == second_move
            fold(a, 1, 90)
            assert state(a)["moves"] == 2
            act(a, 3)
            act(a, 1)
            a.locator("#undo").click()
            assert state(a) == moved
            a.locator("#restart").click()
            assert state(a) == start
            b.reload()
            act(b, 2)
            assert state(b) == second_move
            act(b, 1)
            assert state(b) == start
            snapshot("fold, undo across navigation, restart; Act 2 kept its move", a, b)
            fold(a, 1, -90)
            act(b, 2)
            act(b, 1)
            assert state(b) == moved
            print("B revisited Act 1 without reloading and read A's latest fold.")
        verify_legacy_save(browser, url)
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshot", type=Path)
    verify(parser.parse_args().screenshot)

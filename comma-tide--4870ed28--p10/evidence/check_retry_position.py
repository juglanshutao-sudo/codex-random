"""Run real Chromium against the shipped FLACs; gate only the first mooring HTTP response."""
from contextlib import contextmanager
from pathlib import Path
import shutil

from playwright.sync_api import sync_playwright

from check_player import settled, simple_server


def snapshot(page):
    return page.evaluate("""() => ({
        track: document.querySelector('[data-track][aria-pressed=true]').dataset.track,
        slider: Number(document.querySelector('#seek').value),
        media: current.currentTime,
        paused: current.paused,
        sounding: [...tracks.values()].filter(t => !t.audio.paused).map(t => t.name),
        started: window.playingEvents.slice(),
        error: document.querySelector('#error').textContent
    })""")


@contextmanager
def active_switch(browser, url, pause_before=False):
    page = browser.new_page()
    held = []
    faults = []
    page.on("pageerror", lambda exc: faults.append(str(exc)))
    page.route("**/audio/mooring.flac", lambda route: held.append(route), times=1)
    try:
        page.goto(url)
        page.evaluate("""() => {
            window.playingEvents = [];
            for (const {name, audio} of tracks.values())
                audio.addEventListener('playing', () => window.playingEvents.push(name));
        }""")
        page.locator("#jumps button").nth(2).click()
        settled(page, True)
        page.wait_for_function("current.currentTime >= 31.90")
        if pause_before:
            page.locator("#play").click()
            settled(page, False)
        with page.expect_request("**/audio/mooring.flac"):
            page.locator('[data-track="mooring"]').click()
        page.wait_for_function("document.querySelector('#error').textContent.includes('正在定位')")
        assert len(held) == 1
        request = snapshot(page)
        assert 31.76 <= request["slider"] < 33, request
        assert request["paused"] and not request["sounding"], request
        yield page, held[0], request["slider"]
        assert not faults, faults
    finally:
        page.close()


def paused_at(page, name, target):
    settled(page, False)
    # A stable actual media clock and no other playing element distinguish a
    # real paused retry from an optimistic display or a transient observation.
    first = snapshot(page)
    page.wait_for_timeout(450)
    last = snapshot(page)
    print(f"  {name=} {target=:.2f} first={first} later={last}", flush=True)
    for state in (first, last):
        assert state["paused"] and not state["sounding"] and not state["error"], state
        assert set(state["started"]) == {"comma-tide"}, state
        assert state["track"] == name, state
        assert abs(state["media"] - target) < .035 and abs(state["slider"] - target) < .035, state
    assert abs(last["media"] - first["media"]) < .002


def retry(browser, url):
    with active_switch(browser, url) as (page, route, target):
        route.fulfill(status=503, body="temporary")
        page.wait_for_function("document.querySelector('#error').textContent.includes('503')")
        failure = snapshot(page)
        print("503 after active switch:", failure, flush=True)
        assert failure["paused"] and not failure["sounding"] and failure["slider"] == target
        page.locator('[data-track="mooring"]').click()
        paused_at(page, "mooring", target)
        page.locator("#play").click()
        settled(page, True)
        page.wait_for_function("t => current.currentTime > t + .20", arg=target)
        resumed = snapshot(page)
        assert resumed["sounding"] == ["mooring"] and target < resumed["media"] < target + 1.5
        print("  explicit play:", resumed, flush=True)


def zero_after_failure(browser, url):
    with active_switch(browser, url, pause_before=True) as (page, route, target):
        route.fulfill(status=503, body="temporary")
        page.wait_for_function("document.querySelector('#error').textContent.includes('503')")
        assert snapshot(page)["slider"] == target
        page.locator("#seek").press("Home")
        paused_at(page, "mooring", 0)
        page.locator('[data-track="mooring"]').click()
        paused_at(page, "mooring", 0)


def supersede(browser, url, late_status):
    with active_switch(browser, url) as (page, route, target):
        if late_status == 503:
            # Cancel the pending play intent, leave the unloaded track, then
            # deliberately choose zero while the first response is still held.
            page.locator("#play").click()
            page.locator('[data-track="comma-tide"]').click()
            paused_at(page, "comma-tide", target)
            page.locator("#seek").press("Home")
            paused_at(page, "comma-tide", 0)
            route.fulfill(status=503, body="late failure")
            page.wait_for_function("tracks.get('mooring').loading === null")
            paused_at(page, "comma-tide", 0)
        else:
            page.locator('[data-track="drift"]').click()
            page.locator("#jumps button").nth(0).click()
            settled(page, True)
            route.continue_()
            page.wait_for_function("tracks.get('mooring').audio.readyState >= 3")
            page.wait_for_timeout(450)
            state = snapshot(page)
            print("  delayed 200 after newer track and cue:", state, flush=True)
            assert state["track"] == "drift" and state["sounding"] == ["drift"]
            assert "mooring" not in state["started"], state
            assert 11.28 < state["media"] < 13 and not state["error"]


if __name__ == "__main__":
    with simple_server() as url, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        print(f"Chromium {browser.version}; unchanged audio from {Path(__file__).resolve().parents[1].name}", flush=True)
        retry(browser, url)
        zero_after_failure(browser, url)
        supersede(browser, url, 503)
        supersede(browser, url, 200)
        browser.close()
        print("PASS: manual retry, pause, resume, explicit zero, late 503 and late 200.")

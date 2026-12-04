"""Exercise the anonymous player in Chromium. All input strings are technical fixtures."""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from serve import create_server


def export(page, path):
    with page.expect_download() as pending:
        page.locator("#save").click()
    download = pending.value
    assert download.failure() is None
    download.save_as(path)
    return json.loads(path.read_bytes())


def switch(page, cue):
    page.locator("#windows button").nth(cue - 1).click()
    expect(page.locator("#windowTitle")).to_contain_text(str(cue))


def expect_blind(page, requests):
    expect(page.locator("#answer")).to_be_hidden()
    expect(page.locator("#playDry")).to_be_hidden()
    expect(page.locator('a[href="index.html"]')).to_be_hidden()
    assert not any(path.endswith("/blind-data.js") for path in requests)
    body = page.locator("body").inner_text()
    assert not any(word in body for word in ("厨房", "海港", "粗缆", "蒸布", "靠岸", "灶台"))


def play(page, track, *, finish):
    page.locator("#play" + track).click()
    expect(page.locator("#status")).to_contain_text("播放中")
    assert float(page.locator("#time").inner_text().split()[0]) < 1
    if finish:
        expect(page.locator("#status")).to_contain_text("已播完", timeout=20_000)
    else:
        page.wait_for_function("parseFloat(document.querySelector('#time').innerText) >= .4")


def exercise(browser, base_url, root, out, order, width, height, cue):
    prefix = "TECH_ONLY-" + order
    page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
    page.set_default_timeout(8_000)
    requests, responses, errors = [], [], []
    page.on("request", lambda request: requests.append(urlsplit(request.url).path))
    page.on("response", lambda response: responses.append({
        "path": urlsplit(response.url).path, "http": response.status
    }))
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{base_url}/listen.html?order={order}&cue={cue}")
    expect(page).to_have_title("六段声音 · 匿名对听")
    reveal = page.locator("#reveal")
    expect(reveal).to_be_disabled()
    expect_blind(page, requests)

    # Visit another cue and interrupt real playback by changing the selected cue.
    other_cue = 3
    switch(page, other_cue)
    other_draft = prefix + " CROSS_CUE"
    page.locator("#noteB").fill(other_draft)
    play(page, "B", finish=False)
    switch(page, cue)
    expect(reveal).to_be_disabled()
    expect(page.locator("#noteB")).to_have_value("")

    paths = {"A": "one", "B": "two"} if order == "ab" else {"A": "two", "B": "one"}
    source = lambda number, track: f"audio/windows/{number:02d}/{paths[track]}.flac"
    # The first request alone gets a 404. Retry loads the original asset over HTTP.
    if order == "ba":
        page.route("**/" + source(cue, "A"), lambda route: route.fulfill(status=404, body="missing"), times=1)
        page.locator("#playA").click()
        expect(page.locator("#status")).to_contain_text("未能播放")
        expect(reveal).to_be_disabled()
    play(page, "A", finish=True)
    expect(reveal).to_be_disabled()
    play(page, "B", finish=True)
    expect(reveal).to_be_enabled()

    # Keep one genuine absence of input. Do not invent a listener's observation.
    notes = {"A": prefix + " FIRST_A", "B": prefix + " FIRST_B", "common": ""}
    page.locator("#noteA").fill(notes["A"])
    page.locator("#noteB").fill(notes["B"])
    reveal.click()
    expect(page.locator("#confirmReveal")).to_be_visible()
    expect_blind(page, requests)
    page.locator("#cancelReveal").click()
    expect(page.locator("#confirmReveal")).to_be_hidden()
    expect_blind(page, requests)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    page.screenshot(path=str(out / (prefix + "-blind.png")), full_page=True)
    before = export(page, out / (prefix + "-before.json"))
    assert before["schema"] == 2 and before["order"] == order
    assert before["first_reveal"] is None and before["locked_at"] is None
    assert all(not row["after_any_reveal"] for row in before["playback"])

    reveal.click()
    page.locator("#confirmReveal").click()
    expect(page.locator("#answer")).to_be_visible()
    expect(page.locator("#playDry")).to_be_visible()
    lines = page.locator("#answer p").all_inner_texts()
    proof_words = ("粗缆", "蒸布") if order == "ab" else ("碗", "靠岸")
    assert proof_words[0] in lines[0] and proof_words[1] in lines[1], lines
    assert any(path.endswith("/blind-data.js") for path in requests)
    for selector in ("#noteA", "#noteB", "#noteSame"):
        assert page.locator(selector).get_attribute("readonly") is not None
    first = page.locator("#noteA")
    first.focus()
    first.press("End")
    first.press("X")
    expect(first).to_have_value(notes["A"])
    follow_up = prefix + " POST_REVEAL"
    page.locator("#postNote").fill(follow_up)
    play(page, "Dry", finish=False)
    page.locator("#stop").click()
    page.screenshot(path=str(out / (prefix + "-revealed.png")), full_page=True)
    switch(page, other_cue)
    expect(page.locator("#noteB")).to_have_value(other_draft)
    assert page.locator("#noteB").get_attribute("readonly") is not None
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")

    after = export(page, out / (prefix + "-after.json"))
    assert after["session"] == before["session"] and after["first_reveal"]["cue"] == cue
    records = after["records"]
    assert len(records) == 6
    first = records[cue - 1]
    assert {key: first[key] for key in notes} == notes
    assert first["pre_reveal"] == first["before_any_reveal"] == notes
    assert records[other_cue - 1]["before_any_reveal"]["B"] == other_draft
    assert first["post_reveal_note"] == follow_up

    seq = after["playback"]
    expected = [(other_cue, "B", source(other_cue, "B"))]
    if order == "ba":
        expected.append((cue, "A", source(cue, "A")))
    expected += [(cue, track, source(cue, track)) for track in ("A", "B")]
    expected.append((cue, "Dry", f"audio/windows/{cue:02d}/dry.flac"))
    assert [(row["cue"], row["track"], row["source"]) for row in seq] == expected
    assert [row["seq"] for row in seq] == list(range(1, len(seq) + 1))
    assert before["playback"] == seq[:-1]
    assert first["plays"] == [row for row in seq if row["cue"] == cue]
    assert seq[-1]["after_reveal"] and seq[-1]["after_any_reveal"]
    assert not any(row["after_any_reveal"] for row in seq[:-1])
    assert seq[0]["status"] not in ("ended", "failed", "loading", "playing", "played")
    assert seq[-1]["status"] == seq[0]["status"]
    for row in (seq[0], seq[-1]):
        assert 0 < row["heard_seconds"] < 3
    if order == "ba":
        failure = seq[1]
        assert failure["status"] == "failed" and failure["playback_seq"] is None
        assert not failure["heard_seconds"]
        assert failure["source_verified"] is False and failure["received_sha256"] is None
        assert failure["failure_reason"] == "http_404"
        codes = [r["http"] for r in responses if r["path"].lstrip("/") == failure["source"]]
        assert 404 in codes and any(code in (200, 206) for code in codes), codes
    started = [row["playback_seq"] for row in seq if row["playback_seq"] is not None]
    assert started == list(range(1, len(started) + 1))
    windows = json.loads((root / "audio/windows/levels.json").read_bytes())
    for row in seq:
        assert row["source_sha256"] == hashlib.sha256((root / row["source"]).read_bytes()).hexdigest()
        if row["playback_seq"] is not None:
            assert row["source_verified"] is True
            assert row["received_sha256"] == row["source_sha256"]
            assert row["failure_reason"] is None
        expected_window = windows[row["cue"] - 1]
        for field in ("start_frame", "frames", "anchor_offset"):
            assert row[field] == expected_window[field]
    assert after["sample_rate"] == 48_000 and after["locked_at"] <= after["first_reveal"]["at"]
    window = windows[cue - 1]
    duration = window["frames"] / 48_000
    for full in seq[-3:-1]:
        assert full["status"] == "ended" and abs(full["heard_seconds"] - duration) < .02
    assert all(any(r["path"].lstrip("/") == path and r["http"] in (200, 206)
                   for r in responses) for _, _, path in expected)
    assert not errors, errors
    page.close()
    return {
        "order": order, "viewport": [width, height], "cue": cue,
        "natural_end_seconds": [row["heard_seconds"] for row in seq[-3:-1]],
        "window_frames": window["frames"], "http": responses,
        "attempts": len(seq), "media_playing_events": len(started),
        "answer_script_requested_only_after_confirmation": True,
        "cancel_preserved_blind_state": True, "snapshot_and_readonly_verified": True,
        "all_exported_source_hashes_and_frame_positions_verified": True,
        "no_horizontal_overflow": True, "page_errors": errors
    }


def exercise_replaced_responses(browser, base_url, root, out):
    # These are HTTP response bodies from the original two assets. No media events are synthesized.
    cue = 4
    base = "audio/windows/04/"
    one = (root / base / "one.flac").read_bytes()
    two = (root / base / "two.flac").read_bytes()
    manifest = json.loads((root / "audio/windows/levels.json").read_bytes())
    duration = manifest[cue - 1]["frames"] / 48_000
    page = browser.new_page()
    page.goto(f"{base_url}/listen.html?order=ab&cue={cue}")
    reveal = page.locator("#reveal")
    page.locator("#noteA").fill("TECH_ONLY HTTP_BODY_INTEGRITY")
    replacements = [
        ("A", "one.flac", one, one[:30_000]),
        ("B", "two.flac", two, two[:30_000]),
        ("A", "one.flac", one, two),  # Complete B window has the same PCM duration as A.
    ]
    for track, filename, original, substitute in replacements:
        assert original != substitute
        page.route("**/" + base + filename,
                   lambda route: route.fulfill(status=200, content_type="audio/flac", body=substitute),
                   times=1)
        page.locator("#play" + track).click()
        # Track the attempt via the real UI's asynchronous loading -> rejection.
        expect(page.locator("#status")).to_contain_text("未能播放")
        expect(reveal).to_be_disabled()
        expect(page.locator("#answer")).to_be_hidden()
    blocked = export(page, out / "TECH_ONLY-integrity-rejected.json")
    assert blocked["first_reveal"] is None and blocked["locked_at"] is None
    assert len(blocked["playback"]) == len(replacements)
    for index, (track, filename, original, substitute) in enumerate(replacements):
        row = blocked["playback"][index]
        assert row["seq"] == index + 1 and row["cue"] == cue and row["track"] == track
        assert row["source"] == base + filename and row["status"] == "failed"
        assert row["source_sha256"] == hashlib.sha256(original).hexdigest()
        assert row["received_sha256"] == hashlib.sha256(substitute).hexdigest()
        assert row["source_verified"] is False and row["failure_reason"] == "hash_mismatch"
        assert row["playback_seq"] is None and row["heard_seconds"] == 0
    # Restore both original resources, this time intentionally choosing B first.
    play(page, "B", finish=True)
    expect(reveal).to_be_disabled()
    play(page, "A", finish=True)
    expect(reveal).to_be_enabled()
    recovered = export(page, out / "TECH_ONLY-integrity-recovered.json")
    assert blocked["session"] == recovered["session"]
    assert recovered["playback"][:3] == blocked["playback"]
    good = recovered["playback"][3:]
    assert [(r["track"], r["playback_seq"]) for r in good] == [("B", 1), ("A", 2)]
    for row, asset in zip(good, (two, one)):
        assert row["received_sha256"] == row["source_sha256"] == hashlib.sha256(asset).hexdigest()
        assert row["source_verified"] is True and row["failure_reason"] is None
        assert row["status"] == "ended" and abs(row["heard_seconds"] - duration) < .02
    page.close()
    return {
        "cue": cue, "replacement_http_status": 200, "failed_attempts": len(replacements),
        "received_lengths_bytes": [len(body) for _, _, _, body in replacements],
        "attempt_order": [row["track"] for row in recovered["playback"]],
        "verified_playback_order": [row["track"] for row in good],
        "recovered_on_same_page": True, "natural_end_seconds": [row["heard_seconds"] for row in good],
    }


def run(out, root):
    out.mkdir(parents=True, exist_ok=True)
    with create_server(root) as server, sync_playwright() as playwright:
        Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            browser = playwright.chromium.launch(executable_path=shutil.which("chromium"))
            report = {
                "fixture": "TECH_ONLY automated Chromium check. No human responses.",
                "chromium": browser.version,
                "sessions": [
                    exercise(browser, base, root, out, "ab", 1120, 900, 1),
                    exercise(browser, base, root, out, "ba", 360, 780, 6)
                ]
            }
            report["integrity"] = exercise_replaced_responses(browser, base, root, out)
            page = browser.new_page()
            page.goto(base + "/index.html")
            page.locator("#cues button").nth(4).click()
            page.locator("#openBlind").click()
            expect(page.locator("#windowTitle")).to_have_text("第 5 段")
            report["main_anchor_link"] = 5
            browser.close()
            (out / "browser.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        finally:
            server.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--project", type=Path, default=ROOT)
    args = parser.parse_args()
    run(args.out, args.project)

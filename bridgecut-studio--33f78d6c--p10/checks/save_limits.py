"""Check the physical 3 MB boundary and recovery of an older protected autosave."""
import argparse
import gzip
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from dense_saves import PROJECT, KEY, count, download, encode, open_file, sha, site, snapshot, stored


LIMIT = 3_000_000


def exact_boundary(source):
    design = snapshot(source, 3000)
    # A short bridge at the protected rim changes no pixels. Repeat it to vary
    # the serialized length without changing the real, nontrivial 3000-bridge mask.
    harmless = {"a": {"x": 0, "y": 0}, "b": {"x": 0, "y": 0}, "width": 1}
    size = len(encode(harmless)) + 1
    repeats, remainder = divmod(LIMIT - len(encode(design)), size)
    design["bridges"].extend([harmless] * repeats)
    design["latin"] += "X" * remainder
    payload = encode(design)
    assert len(design["latin"]) <= 120 and len(payload) == LIMIT
    return design, payload


def at_capacity(page, source):
    design, payload = exact_boundary(source)
    n = len(design["bridges"])
    open_file(page, payload)
    assert count(page) == n and download(page, "#save") == payload
    notices = {}
    for selector in ("#apply", "#all"):
        page.locator(selector).click(timeout=60000)
        expect(page.locator("#notice")).to_contain_text("3 MB")
        notices[selector] = page.locator("#notice").inner_text()
        assert count(page) == n
    # The same append guard applies to a hand-drawn bridge. Endpoints are
    # taken from the original next bridge, so the attempted edit crosses a real opening.
    page.locator('[data-tool="bridge"]').click()
    page.locator("#notice").evaluate("el => el.textContent = ''")
    art = page.locator("#art")
    bounds = art.bounding_box()
    for endpoint in ("a", "b"):
        point = source["bridges"][3000][endpoint]
        art.click(position={"x": (point["x"] + 0.5) * bounds["width"] / 216,
                            "y": (point["y"] + 0.5) * bounds["height"] / 144})
    expect(page.locator("#notice")).to_contain_text("3 MB")
    assert count(page) == n
    page.keyboard.press("Escape")
    # Moving the slider from integer width 1 to 1.5 grows the file by two bytes.
    page.locator("#width").fill("1.5")
    expect(page.locator("#width")).to_have_value("1")
    assert download(page, "#save") == payload
    assert stored(page).encode() == payload
    page.locator("#bridges button").first.click()
    page.locator("#width").fill("1.5")
    expect(page.locator("#width")).to_have_value("1")
    assert download(page, "#save") == payload
    too_big = payload + b"\n"
    notices["file"] = open_file(page, too_big, accepted=False)
    assert "3 MB" in notices["file"]
    assert count(page) == n and download(page, "#save") == payload
    assert stored(page).encode() == payload
    # Rejections did not create history entries. The last accepted change was opening this file.
    page.locator("#undo").click(timeout=60000)
    assert count(page) == 0
    page.locator("#redo").click(timeout=60000)
    assert download(page, "#save") == payload
    return {"file_bytes": len(payload), "bridges": n, "sha256": sha(payload),
            "rejected_file_bytes": len(too_big), "notices": notices}


def protected_draft(page, source):
    # Simulate storage left by an earlier release. The original bytes must remain
    # available even while a different design is being edited and downloaded.
    saved = encode(source) + b" " * (LIMIT + 1 - len(encode(source)))
    page.evaluate("([key, text]) => localStorage.setItem(key, text)", [KEY, saved.decode()])
    page.reload()
    expect(page.locator("#storageStatus")).to_be_visible()
    expect(page.locator("#storageMessage")).to_contain_text("3 MB")
    open_file(page, encode(snapshot(source, 3001)))
    assert count(page) == 3001 and stored(page).encode() == saved
    assert download(page, "#recoverDraft") == saved
    current = download(page, "#save")
    assert current == encode(snapshot(source, 3001))
    page.once("dialog", lambda dialog: dialog.dismiss())
    page.locator("#replaceDraft").click()
    assert stored(page).encode() == saved
    page.once("dialog", lambda dialog: dialog.accept())
    page.locator("#replaceDraft").click()
    expect(page.locator("#storageStatus")).to_be_hidden()
    assert stored(page).encode() == current
    page.reload()
    assert count(page) == 3001
    # Storage quota can also be exhausted by unrelated origin data. A failed
    # storage write must preserve the earlier draft and leave manual save usable.
    page.evaluate("""() => {
      Storage.prototype.setItem = () => { throw new DOMException('Full', 'QuotaExceededError'); };
    }""")
    page.locator("#apply").click()
    expect(page.locator("#storageMessage")).to_contain_text("未能自动保存")
    assert stored(page).encode() == current
    assert download(page, "#save") == encode(snapshot(source, 3002))
    return {"protected_bytes": len(saved), "old_draft_download_sha256": sha(saved),
            "cancel_preserved_original": True, "confirmed_replacement_count": 3001,
            "quota_failure_retained_previous": 3001, "manual_download_after_quota_failure": 3002}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, default=PROJECT)
    args = parser.parse_args()
    source = json.loads(gzip.decompress((PROJECT / "checks/fixtures/v3-checker.bridgecut.json.gz").read_bytes()))
    with site(args.site) as url, sync_playwright() as api:
        browser = api.chromium.launch(executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium"),
                                      args=["--no-sandbox", "--disable-dev-shm-usage"])
        page = browser.new_page()
        page.set_default_timeout(60000)
        page.goto(url)
        boundary = at_capacity(page, source)
        page.close()
        page = browser.new_page()
        page.goto(url)
        recovery = protected_draft(page, source)
        print(json.dumps({"chromium": browser.version, "limit": boundary, "recovery": recovery},
                         ensure_ascii=False, indent=2))
        browser.close()


if __name__ == "__main__":
    main()

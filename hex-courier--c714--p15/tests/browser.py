"""Exercise the rendered game, including reopening downloaded evidence on a fresh tab."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import json
import os
import subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright, expect


def named_dialog(page, title):
    dialog = page.get_by_role("dialog", name=title, exact=True)
    expect(dialog).to_be_visible()
    expect(dialog.get_by_role("heading", name=title, exact=True)).to_be_visible()
    session = page.context.new_cdp_session(page)
    try:
        nodes = session.send("Accessibility.getFullAXTree")["nodes"]
    finally:
        session.detach()
    names = [node["name"]["value"] for node in nodes
             if not node["ignored"] and node["role"]["value"] == "dialog"]
    assert names == [title], (title, names)
    print(f"Chromium accessibility tree: dialog {names[0]!r}")
    return dialog


root = Path(__file__).resolve().parents[1]
server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(root)))
Thread(target=server.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{server.server_port}/"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM", "/usr/bin/chromium"), args=["--no-sandbox"])
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(url)
    page.screenshot(path=root / "evidence/desktop.png", full_page=True)
    help_button = page.get_by_role("button", name="How to play", exact=True)
    help_button.press("Enter")
    help_dialog = named_dialog(page, "How to play")
    expect(help_dialog.get_by_role("button", name="Close")).to_be_focused()
    page.keyboard.press("Escape")
    expect(help_dialog).to_be_hidden()
    expect(help_button).to_be_focused()
    page.get_by_role("button", name="Wait one turn").click()
    assert page.locator("#turn").inner_text() == "1"
    page.get_by_role("button", name="Undo", exact=True).click()
    invalid = page.locator("[data-addr='C7']")
    invalid.click()
    assert page.locator("#turn").inner_text() == "0"
    assert "unavailable" in page.locator("#status").inner_text()
    page.locator("[data-action='E']").focus()
    page.keyboard.press("Enter")
    page.reload()
    assert page.locator("#turn").inner_text() == "1"
    for action in ["NE","E","E","E","E","SE"]:
        page.locator(f"[data-action='{action}']").click()
    assert "Shortest route certified" in page.locator("#status").inner_text()
    assert page.locator("#note").inner_text().startswith("Every dispatch is stamped.")
    with page.expect_download() as dl:
        page.locator("#export").click()
    dl.value.save_as(root / "demo/saltmere.json")
    page.locator("#next").click()
    assert page.locator("h1").inner_text() == "Sill Crossing"
    with page.expect_file_chooser() as chooser:
        page.get_by_role("button", name="Open route", exact=True).press("Enter")
    chooser.value.set_files(root / "demo/saltmere.json")
    page.wait_for_function("document.querySelector('h1').textContent==='Saltmere Sound'")
    assert page.locator("#best").inner_text() == "7"
    page.screenshot(path=root / "evidence/certified.png", full_page=True)
    page.locator("#replay").click()
    review = named_dialog(page, "Review crossing")
    review.get_by_role("button", name="Certified witness · 7 turns", exact=True).press("Enter")
    expect(page.locator("#scrub")).to_be_focused()
    assert page.locator("#turn").inner_text() == "0"
    page.locator("#nextturn").click()
    assert page.locator("#turn").inner_text() == "1"
    page.locator("#scrub").fill("3")
    assert "collected" in page.locator("#status").inner_text()
    page.screenshot(path=root / "evidence/replay.png", full_page=True)
    page.locator("#prevturn").click()
    page.locator("#backlive").click()
    assert page.locator("#turn").inner_text() == "7"
    damaged = json.loads((root/"demo/saltmere.json").read_bytes())
    damaged["certificate"]["minimum"] += 1
    page.locator("#file").set_input_files({"name":"wrong.json","mimeType":"application/json","buffer":json.dumps(damaged).encode()})
    error_dialog = named_dialog(page, "Could not open route")
    expect(error_dialog.locator("#reason")).to_have_text("Certificate does not verify.")
    error_dialog.get_by_role("button", name="Close").press("Enter")
    assert page.locator("#turn").inner_text() == "7"
    for content, expected in [(b"null", "Expected a Hex Courier route object."), (b"[]", "Expected a Hex Courier route object."), (b"12", "Expected a Hex Courier route object."), (b'{"broken"', "This file does not contain valid route JSON."), (b"{}", "Unknown chart or format.")]:
        page.locator("#file").set_input_files({"name":"invalid.json","mimeType":"application/json","buffer":content})
        expect(page.locator("#reason")).to_have_text(expected)
        page.locator("#close").click()
        assert page.locator("#turn").inner_text() == "7"
    page.locator("#charts").click()
    index = named_dialog(page, "Chart index")
    index.locator("[data-level='5']").press("Enter")
    def travel(action):
        page.locator("#wait" if action=="WAIT" else f"[data-action='{action}']").click()
    for action in ["SE","SE","WAIT","WAIT","WAIT","E","E"]:
        travel(action)
    assert page.locator("#recover").is_visible()
    page.locator("#recover").click()
    assert page.locator("#turn").inner_text()=="6"
    routes = json.loads(subprocess.check_output(["node","-p",
        "JSON.stringify(require('./levels').map(l=>require('./engine').solve(l).witness))"], cwd=root))
    for i, route in enumerate(routes):
        page.locator("#charts").click()
        page.locator(f"[data-level='{i}']").click()
        if page.locator("#restart").is_enabled():
            page.locator("#restart").click()
        for action in route:
            travel(action)
        assert "Shortest route certified" in page.locator("#status").inner_text()
    assert "6 / 6 charts delivered · 6 shortest" == page.locator("#progress").text_content()
    page.locator("#next").click()
    expect(named_dialog(page, "Chart index").locator(".pick")).to_have_count(6)
    mobile = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    mobile.goto(url)
    mobile.screenshot(path=root / "evidence/mobile.png", full_page=True)
    assert mobile.evaluate("document.documentElement.scrollWidth<=innerWidth")
    mobile.locator("#hint").tap()
    assert mobile.locator("#status").inner_text().startswith("Hint:")
    box = mobile.locator("#status").bounding_box()
    assert 0 <= box["y"] and box["y"] + box["height"] <= 844
    print(f"Mobile hint occupied y={box['y']:.0f}–{box['y']+box['height']:.0f} in the 844px viewport.")
    mobile.screenshot(path=root / "evidence/mobile-hint.png")
    mobile.locator("[data-action='E']").tap()
    assert mobile.locator("#turn").inner_text() == "1"
    mobile.locator("#rules").tap()
    named_dialog(mobile, "How to play")
    assert not errors, errors
    print("Chromium",browser.version,"desktop 1280x900, mobile 390x844. Route completed, persisted, exported and reopened. Illegal click, keyboard, touch, undo and help verified. Stepped and scrubbed witness, rejected a forged import, recovered a stranded route, completed six charts and opened the final index.")
    browser.close()

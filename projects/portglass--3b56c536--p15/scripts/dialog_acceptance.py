"""Run with python3 -B scripts/dialog_acceptance.py; stdout is the JSON evidence."""
from contextlib import contextmanager
from functools import partial
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
from threading import Thread

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {"#rules": "How to play", "#reset-dialog": "Restart this chamber?"}


@contextmanager
def local_site():
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=ROOT)) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            worker.join()


def native_dialog(cdp, selector):
    doc = cdp.send("DOM.getDocument")["root"]["nodeId"]
    node_id = cdp.send("DOM.querySelector", {"nodeId": doc, "selector": selector})["nodeId"]
    backend_id = cdp.send("DOM.describeNode", {"nodeId": node_id})["node"]["backendNodeId"]
    tree = cdp.send("Accessibility.getFullAXTree")["nodes"]
    node, = [n for n in tree if not n["ignored"] and n.get("backendDOMNodeId") == backend_id]
    assert node["role"]["value"] == "dialog"
    name = node["name"]
    return {
        "role": node["role"]["value"],
        "name": name["value"],
        "label_ids": [related["idref"] for source in name.get("sources", [])
                      if source.get("attribute") == "aria-labelledby" and not source.get("superseded")
                      for related in source.get("attributeValue", {}).get("relatedNodes", [])],
    }


def board_state(page):
    return {"pairs": page.locator("#pairs").inner_text(), "layouts": page.locator("#count").inner_text(),
            "first_socket": page.locator("#s0").get_attribute("aria-label")}


def dialog_action(page, cdp, selector, trigger, action):
    button = page.locator(trigger)
    button.press("Enter")
    modal = page.locator(selector)
    expect(modal).to_be_visible()
    ax = native_dialog(cdp, selector)
    if action == "Escape":
        page.keyboard.press("Escape")
    else:
        modal.get_by_role("button", name=action, exact=True).press("Enter")
    expect(modal).to_be_hidden()
    expect(button).to_be_focused()
    return {"dialog": selector, "ax": ax, "dismissed_by": action,
            "focus_after": page.evaluate("document.activeElement.id")}


def main():
    records = []
    with local_site() as url, sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"),
                                     args=["--force-renderer-accessibility"])
        page = browser.new_page()
        page.goto(url)
        cdp = page.context.new_cdp_session(page)
        cdp.send("Accessibility.enable")
        pristine = board_state(page)
        page.locator("#p0").press("Enter")
        page.locator("#s0").press("Enter")
        played = board_state(page)
        assert played["pairs"] == "1 PAIR" and played["first_socket"] == "Socket A, slash"
        assert played["layouts"] != pristine["layouts"]

        for selector, trigger, action in [
            ("#rules", "#help", "Escape"), ("#reset-dialog", "#reset", "Escape"),
            ("#reset-dialog", "#reset", "Keep playing"), ("#reset-dialog", "#reset", "Restart"),
        ]:
            record = dialog_action(page, cdp, selector, trigger, action)
            expected_board = pristine if action == "Restart" else played
            # The reset procedure runs in the native dialog's queued close event.
            expect(page.locator("#pairs")).to_have_text(expected_board["pairs"])
            expect(page.locator("#count")).to_have_text(expected_board["layouts"])
            expect(page.locator("#s0")).to_have_attribute("aria-label", expected_board["first_socket"])
            record["board_after"] = board_state(page)
            assert record["board_after"] == expected_board, record
            if action in ("Keep playing", "Restart"):
                page.reload()
                record["board_after_reload"] = board_state(page)
                assert record["board_after_reload"] == expected_board, record
            records.append(record)
        product = cdp.send("Browser.getVersion")["product"]
        browser.close()

    replays = {}
    for name, chamber in [("first-light", "1"), ("vanishing-point", "4")]:
        fixture = ROOT / "evidence" / name
        actual = subprocess.check_output(["node", "cli.cjs", chamber], cwd=ROOT,
                                         input=fixture.with_suffix(".commands").read_bytes())
        assert actual == fixture.with_suffix(".txt").read_bytes(), name
        replays[name] = {"bytes": len(actual), "sha256": hashlib.sha256(actual).hexdigest()}
    failures = sorted({r["dialog"] for r in records if r["ax"]["name"] != EXPECTED[r["dialog"]]})
    print(json.dumps({"browser": product, "protocol": "Accessibility.getFullAXTree",
                      "index_html_sha256": hashlib.sha256((ROOT / "index.html").read_bytes()).hexdigest(),
                      "fresh_board": pristine, "played_board": played, "dialogs": records,
                      "exact_name_failures": failures, "byte_identical_cli_replays": replays}, indent=2))
    if failures:
        raise SystemExit("Chromium AX name mismatch: " + ", ".join(failures))


if __name__ == "__main__":
    main()

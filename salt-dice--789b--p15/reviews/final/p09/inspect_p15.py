"""Independent Salt Survey UI acceptance check. Run from the P15 project root."""
import argparse
import json
import os
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright


ORIGIN = "http://p15-independent.test"
STORAGE_KEY = "salt-survey/v1"
ASSETS = {
    "index.html": "text/html",
    "game.js": "text/javascript",
    "app.js": "text/javascript",
    "art.js": "text/javascript",
    "style.css": "text/css",
}


def open_game(page, project, errors):
    def local_file(route):
        address = urlsplit(route.request.url)
        name = address.path.removeprefix("/")
        if address.hostname == "p15-independent.test" and name in ASSETS:
            route.fulfill(content_type=ASSETS[name] + "; charset=utf-8",
                          body=(project / name).read_bytes())
        else:
            route.abort()

    page.route("**/*", local_file)
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    page.goto(ORIGIN + "/index.html")
    assert page.evaluate("location.origin") == ORIGIN


def hold(page):
    return int(page.locator("#load").inner_text().split()[0])


def save_bytes(page):
    return page.evaluate("key => localStorage.getItem(key)", STORAGE_KEY)


def play(project, screenshots):
    errors = []
    fixture = project / "evidence/voyage.json"
    actions = json.loads(fixture.read_text())["actions"]
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=os.environ.get("CHROMIUM") or None,
            args=["--disable-crashpad-for-testing"],
        )
        desktop = browser.new_page(viewport={"width": 1280, "height": 880})
        open_game(desktop, project, errors)
        risks = desktop.locator("#regions button small").all_inner_texts()
        assert risks == ["塌陷 2/12", "塌陷 3/12", "塌陷 4/12"]
        desktop.locator("#regions button").nth(1).click()
        desktop.locator("#draw").click()
        desktop.locator("#draw").click()
        assert hold(desktop) == 12 and "3 / 10" in desktop.locator("#risk").inner_text()

        held_save = save_bytes(desktop)
        assert json.loads(held_save)["actions"] == ["z1", "draw", "draw"]
        desktop.reload()
        assert hold(desktop) == 12 and save_bytes(desktop) == held_save
        assert all(button.is_disabled() for button in desktop.locator("#regions button").all())
        desktop.locator("#forecast summary").click()
        forecast = desktop.locator("#outlook").inner_text()
        assert all(value in forecast for value in ["12.00", "9.90", "13.50"])
        desktop.screenshot(path=screenshots / "independent-desktop.png")

        desktop.locator("#bank").click()
        desktop.reload()
        assert desktop.locator("#score").inner_text() == "12"
        banked_save = save_bytes(desktop)
        desktop.locator("#settings").click()
        desktop.locator("#file").set_input_files(fixture)
        for _ in actions:
            desktop.locator("#next").click()
        assert desktop.locator("#score").inner_text() == "25"
        assert desktop.locator("#end h2").inner_text() == "合同达成"
        desktop.locator("#exitReplay").click()
        assert desktop.locator("#score").inner_text() == "12"
        assert save_bytes(desktop) == banked_save

        phone = browser.new_page(viewport={"width": 375, "height": 812},
                                 has_touch=True, is_mobile=True)
        open_game(phone, project, errors)
        phone.locator("#settings").tap()
        bad_files = [{"mode": ["gale"]}, {}, {"mode": "Gale"}]
        for fields in bad_files:
            record = {"format": "salt-expedition/1", "seed": "A", "actions": ["draw"], **fields}
            phone.locator("#file").set_input_files({
                "name": "bad.json", "mimeType": "application/json",
                "buffer": json.dumps(record).encode(),
            })
            expect(phone.locator("#dlgErr")).to_contain_text("无效")
            phone.locator("#close").tap()
            phone.locator("#settings").tap()
            expect(phone.locator("#dlgErr")).to_have_text("")

        phone.locator("#file").set_input_files(fixture)
        phone.locator("#next").tap()
        phone.locator("#next").tap()
        assert hold(phone) == 6
        phone.locator("#continueReplay").tap()
        phone.locator("#confirmResume").tap()
        phone.reload()
        assert hold(phone) == 6 and json.loads(save_bytes(phone))["actions"] == actions[:2]
        assert phone.evaluate("document.documentElement.scrollWidth === innerWidth")
        phone.locator("#forecast summary").tap()
        phone.screenshot(path=screenshots / "independent-mobile.png", full_page=True)
        phone.locator("#bank").tap()
        assert phone.locator("#score").inner_text() == "6"

        bad_saves = [{"mode": ["gale"]}, {}]
        for fields in bad_saves:
            record = {"format": "salt-expedition/1", "seed": "A", "actions": [], **fields}
            phone.evaluate("([k,v]) => localStorage.setItem(k,JSON.stringify(v))",
                           [STORAGE_KEY, record])
            phone.reload()
            assert "未能读取" in phone.locator("#storage").inner_text()
            assert phone.locator("#score").inner_text() == "0"

        assert not errors, errors
        result = {
            "browser": browser.version, "origin": ORIGIN, "initialRisks": risks,
            "hold12": held_save, "forecast": forecast, "exportedVoyageSteps": len(actions),
            "campaignScore": 25, "branchScore": 6, "corruptFileCases": len(bad_files),
            "corruptAutosaveCases": len(bad_saves), "errors": errors,
        }
        browser.close()
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshots", type=Path,
                        help="Optional directory for copies of the two screenshots.")
    args = parser.parse_args()
    project = Path.cwd()
    if not all((project / name).is_file() for name in [*ASSETS, "evidence/voyage.json"]):
        parser.error("Run from the salt-dice project root.")
    with TemporaryDirectory(prefix="salt-independent-") as scratch:
        output = Path(scratch)
        result = play(project, output)
        if args.screenshots:
            args.screenshots.mkdir(parents=True, exist_ok=True)
            for image in output.glob("*.png"):
                shutil.copyfile(image, args.screenshots / image.name)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

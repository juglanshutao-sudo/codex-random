"""Real-browser regression runs for long archives and repeatable alternative files."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parent


class Desk:
    def __init__(self, page):
        self.page = page

    def action(self, name):
        parent = self.page.locator("dialog[open]") if self.page.locator("dialog[open]").count() else self.page
        parent.locator(f'[data-action="{name}"]:visible').click()

    def tab(self, n):
        self.page.locator(f'#tabs [data-tab="{n}"]').click()

    def upload(self, archive):
        self.page.locator("#files").click()
        self.page.locator("#importer").set_input_files(
            {"name": "study.json", "mimeType": "application/json",
             "buffer": json.dumps(archive, separators=(",", ":")).encode()})
        self.page.locator("#acceptImport").click()
        expect(self.page.locator("dialog")).not_to_be_visible()

    def investigate(self, i, expected):
        self.tab(0)
        self.page.locator(f'[data-open="{i}"]').click()
        expect(self.page.locator(f"#receipt-{i} .reading")).to_contain_text(expected)

    def seal(self, route, people):
        self.tab(2)
        for name, val in zip(["route", "o0", "o1", "o2"], [route, *people]):
            self.page.locator(f'select[name="{name}"]').select_option(str(val))
        self.page.get_by_role("button", name="核对并封卷").click()
        self.action("seal")
        expect(self.page.locator("#work h2")).to_have_text("判决成立")

    def export(self, path):
        self.page.locator("#files").click()
        with self.page.expect_download() as download:
            self.action("export")
        download.value.save_as(path)
        self.page.keyboard.press("Escape")
        return json.loads(path.read_text())


def capacity(desk, out):
    notes = [{"kind": "mark", "route": "AA"}] * 1500
    archive = {"case": "watch", "version": 1, "events": notes, "unused": "x" * 132000}
    size = len(json.dumps(archive, separators=(",", ":")).encode())
    assert 170000 < size < 180000
    desk.upload(archive)
    expect(desk.page.locator(".note").first).to_contain_text("仍可调取")
    desk.investigate(0, "许岚")
    desk.investigate(1, "单件赠予")
    desk.seal("BA", [1, 2, 2])
    result = desk.export(out / "long-watch.json")
    assert result["events"][:1500] == notes and len(result["events"]) == 1503
    assert "unused" not in result
    desk.upload(result)
    desk.tab(3)
    desk.page.locator('[data-step="-1"]').click()
    expect(desk.page.locator("#playframe")).to_contain_text("已查 2 件")
    desk.page.screenshot(path=out / "long-replay.png", full_page=True)
    print(f"Capacity: imported {size} bytes / 1500 V1 note frames; two receipts, correct signature; exported and imported all 1503 frames; frame 1502 shows two receipts. PASS")


def variants(desk, out):
    page = desk.page
    page.locator("#casepick").select_option("tide")
    expect(page.locator(".plate-kicker")).to_contain_text("T41")
    archives = {}
    for volume, second, third, third_value, route, owners in (
            ("T41", "留在原处", 3, "梁海", "BAA", [1, 2, 1]),
            ("T58", "发生转移", 2, "梁海", "BBA", [2, 1, 1])):
        if volume == "T58":
            page.set_viewport_size({"width": 390, "height": 844})
            page.locator("#files").click()
            desk.action("newVolume")
            page.locator("#volumePick").select_option(volume)
            desk.action("doNewVolume")
        expect(page.locator(".plate-kicker")).to_contain_text(volume)
        desk.investigate(1, "梁海")
        desk.investigate(4, second)
        desk.action("hint")
        recommended = "镜套交班簿" if third == 3 else "末班签注"
        expect(page.locator(".note").last).to_contain_text(recommended)
        desk.investigate(third, third_value)
        expect(page.locator(".budget")).to_contain_text("余 0 / 3")
        desk.seal(route, owners)
        page.screenshot(path=out / (volume + "-judgment.png"), full_page=True)
        archive = desk.export(out / (volume + ".json"))
        assert archive["volume"] == volume and archive["version"] == 2
        assert archive["ruleset"] == "nanpu-1" and archive["case"] == "tide"
        archives[volume] = archive
        print(f"{volume}: 1 -> 梁海, 4 -> {second}, free hint -> {recommended}, {third} -> {third_value}, remaining 0, {route} {owners}; won and exported.")
    for volume, archive in archives.items():
        desk.upload(archive)
        page.reload()
        expect(page.locator(".plate-kicker")).to_contain_text(volume)
        expect(page.locator("#work h2")).to_have_text("判决成立")
        desk.tab(3)
        for _ in range(3):
            page.locator('[data-step="-1"]').click()
        expect(page.locator("#playframe")).to_contain_text("余 1 印")
        expect(page.locator("#playframe")).to_contain_text("留在原处" if volume == "T41" else "发生转移")
        print(volume, "restored after import/reload; frame 2 displays correct branch, two receipts and one stamp.")
    page.locator("#files").click()
    desk.action("restart"); desk.action("doRestart")
    expect(page.locator(".plate-kicker")).to_contain_text("T58")
    expect(page.locator(".budget")).to_contain_text("余 3 / 3")
    desk.investigate(4, "发生转移")
    page.locator("#files").click()
    desk.action("newVolume"); desk.action("doNewVolume")
    expect(page.locator(".plate-kicker")).not_to_contain_text("T58")
    expect(page.locator(".budget")).to_contain_text("余 3 / 3")
    old = json.loads((ROOT / "reviews/play-evidence/v1-tide-finished.json").read_text())
    desk.upload(old)
    expect(page.locator(".plate-kicker")).to_contain_text("T41")
    expect(page.locator("#work h2")).to_have_text("判决成立")
    migrated = desk.export(out / "migrated-v1-tide.json")
    assert migrated["volume"] == "T41" and migrated["events"] == old["events"]
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    print("Restart same T58, random draw different, legacy V1 tide replay migrates to T41 with identical events. Narrow screen has no horizontal overflow. PASS")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen([sys.executable, "-B", str(ROOT / "serve.py"), "--port", "0"],
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    try:
        address = proc.stdout.readline().strip().split()[-1]
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
            page = browser.new_page(viewport={"width": 1100, "height": 800}, accept_downloads=True)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(address)
            expect(page.locator("#title")).to_contain_text("九点")
            print(address, browser.version)
            desk = Desk(page)
            capacity(desk, args.out)
            variants(desk, args.out)
            assert not errors, errors
            browser.close()
    finally:
        proc.terminate()
        proc.wait()


if __name__ == "__main__":
    main()

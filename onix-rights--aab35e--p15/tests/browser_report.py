"""Optional check of the bundled report using Playwright and a local Chromium."""
import argparse
from pathlib import Path
import shutil

from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=Path(__file__).resolve().parents[1] / "report.html")
    parser.add_argument("--shots", type=Path)
    parser.add_argument("--chromium", default=shutil.which("chromium") or shutil.which("google-chrome"))
    args = parser.parse_args()
    if args.shots:
        args.shots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.chromium)
        for width, height in [(390, 844), (1280, 880)]:
            page = browser.new_page(viewport={"width": width, "height": height}, locale="zh-CN")
            page.set_content(args.report.read_text(encoding="utf-8"))
            page.locator("#actions").select_option("needed")
            assert page.locator("summary").count() == 7
            page.locator("#next").focus()
            page.keyboard.press("Enter")
            assert page.locator("summary:focus").count() == 1
            assert "CA-OVERLAP" in page.locator("summary:focus").inner_text()
            page.keyboard.press("Alt+ArrowDown")
            assert "重号" in page.locator("summary:focus").inner_text()
            page.locator("#actions").select_option("missing_reference")
            page.locator("#country").select_option("NZ")
            page.locator("#next").focus()
            page.keyboard.press("Enter")
            assert "非排他授权" in page.locator("summary:focus").inner_text()
            assert "Product[1]" in page.locator("details[open] .trace").inner_text()
            page.locator("#actions").select_option("rights_conflict")
            page.locator("#country").select_option("CA")
            page.locator("#prev").focus()
            page.keyboard.press("Enter")
            row = page.locator("details").filter(has=page.locator("summary:focus"))
            evidence = row.locator(".trace").inner_text()
            assert "01 排他授权" in evidence and "02 非排他授权" in evidence
            assert "Product[2]" in evidence and "Product[1]" in evidence
            assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
            if args.shots:
                page.screenshot(path=args.shots / f"review-{width}.png")
            row.get_by_role("button", name="查看 examples/mixed/atlantic.xml · Product[1]").focus()
            page.keyboard.press("Enter")
            assert page.locator("#actions").input_value() == "duplicate_reference"
            assert "非排他授权" in page.locator("summary:focus").inner_text()
            page.keyboard.press("Alt+ArrowUp")
            assert "声明冲突" in page.locator("summary:focus").inner_text()
            page.locator("#query").fill("no-such-product")
            assert page.locator("#next").is_disabled() and page.locator("#prev").is_disabled()
            print(f"{width}x{height}: seven pending rows, missing identifier, conflict and peer navigation verified")
            page.close()
        browser.close()


if __name__ == "__main__":
    main()

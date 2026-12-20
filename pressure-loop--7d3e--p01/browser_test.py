"""Optional author smoke test: CHROME_BIN=/path/to/chromium python browser_test.py."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright

here = Path(__file__).resolve().parent
desktop = {"width": 1440, "height": 960}
mobile = {"width": 390, "height": 844}
with TemporaryDirectory() as download_dir, sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get("CHROME_BIN"))
    errors, network = [], []
    page = browser.new_page(viewport=desktop, offline=True)
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda request: network.append(request.url))
    url = (here / "index.html").as_uri()
    page.goto(url)
    assert page.locator("#e-m").inner_text() == "1.22%"
    assert page.locator("#g-m").inner_text() == "0.86%"
    assert page.locator("#rows tr").count() == 6
    assert "合成示例" in page.locator("#status").inner_text()
    page.screenshot(path=here/"evidence/desktop.png", full_page=True)
    with page.expect_download() as download_info:
        page.get_by_role("button", name="导出 CSV").click()
    download = download_info.value
    path = Path(download_dir) / download.suggested_filename
    download.save_as(path)
    assert path.name == "pressure-loop.csv"
    lines = path.read_text().splitlines()
    assert len(lines) == 7 and lines[1].startswith("synthetic,kPa,0,")
    page.locator("#raw").fill("reference,up,down\n0,,0\n100,101,100")
    assert page.locator("#export").is_disabled() and page.locator("#rows tr").count() == 0
    page.get_by_role("button", name="分析读数").focus()
    page.keyboard.press("Enter")
    assert "第 2 行" in page.locator("#status").inner_text()
    page.locator("#raw").fill("reference\tup\tdown\n-50\t-51\t-49\n50\t49\t51")
    page.locator("#unit").select_option("bar")
    page.get_by_role("button", name="分析读数").click()
    assert page.locator("#e-m").inner_text() == "1%"
    assert page.locator("#g-m").inner_text() == "2%"
    assert "bar" in page.locator("#caption").inner_text()
    assert "用户输入" in page.locator("#status").inner_text()
    for up, count in [("100.199", 0), ("100.2", 0), ("100.201", 1)]:
        page.locator("#raw").fill(f"reference,up,down\n100,{up},100\n110,110,110")
        page.locator("#err").fill("2")
        page.locator("#gap").fill("2")
        page.get_by_role("button", name="分析读数").click()
        assert f"示值误差超阈值 {count} 点，方向差超阈值 {count} 点" in page.locator("#status").inner_text()
    page.get_by_role("button", name="载入合成示例").click()
    assert page.locator("#unit").input_value() == "kPa"
    page.set_viewport_size(mobile)
    page.screenshot(path=here/"evidence/mobile.png", full_page=True)
    for width in (390, 320):
        page.set_viewport_size({"width":width,"height":844})
        assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    assert not errors, errors
    assert network == [url], network
    print(f"Chromium {browser.version}: offline file, demo, export, stale state, invalid input, keyboard, TSV, units, 390/320px, no external requests — PASS")
    browser.close()

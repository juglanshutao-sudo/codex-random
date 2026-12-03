from pathlib import Path
import os, sys, subprocess
from playwright.sync_api import sync_playwright, expect
server=subprocess.Popen([sys.executable,"-B","booking.py","serve","--port","0"],stdout=subprocess.PIPE,text=True)
try:
    url=server.stdout.readline().strip()
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ["CHROME_PATH"])
        page=browser.new_page(viewport={"width":390,"height":844})
        page.goto(url)
        expect(page.locator("#best")).to_have_text("43")
        print("DOM HEADERS",page.locator("th").all_text_contents(),flush=True)
        print("TABLE AX",page.locator("table").first.aria_snapshot()[:240],flush=True)
        print("SERVED",url,page.title(),flush=True)
        cost=page.get_by_text("期望损失",exact=True)
        print("cost count",cost.count())
        bounds=cost.first.bounding_box(timeout=3500)
        assert bounds and 0<=bounds["x"] and bounds["x"]+bounds["width"]<=390
        path=Path("evidence/v2-screens/mobile.png")
        path.parent.mkdir(parents=True,exist_ok=True)
        page.screenshot(path=str(path),full_page=True)
        browser.close()
finally:
    server.terminate()
    server.wait()

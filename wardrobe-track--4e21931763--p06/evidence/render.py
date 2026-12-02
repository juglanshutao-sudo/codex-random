from pathlib import Path
from playwright.sync_api import sync_playwright
out = Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--no-zygote','--single-process','--disable-gpu','--disable-dev-shm-usage','--disable-crashpad-for-testing','--disable-background-networking'],timeout=12000)
    page = b.new_page(viewport={'width':390,'height':844})
    page.set_default_timeout(12000)
    page.set_content((out/'demo/dresser-sheets.html').read_text(),wait_until='load')
    print(page.title(),page.locator('article').count(),flush=True)
    page.screenshot(path=str(out/'evidence/phone.png'),timeout=12000)
    page.pdf(path=str(out/'demo/dresser-sheets.pdf'),prefer_css_page_size=True,print_background=True)
    print('exported PDF',flush=True)
    b.close()

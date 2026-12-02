"""Run the loaded game disconnected, using real keyboard controls and narrow views."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from localweb import local_site
root=Path(__file__).resolve().parents[1]
with local_site(root) as url, sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox","--disable-dev-shm-usage"])
    context=browser.new_context(reduced_motion="reduce")
    page=context.new_page()
    external=[]
    page.on("request",lambda req:external.append(req.url) if not req.url.startswith(url.rsplit("/",1)[0]+"/") and not req.url.startswith("data:") else None)
    page.goto(url)
    context.set_offline(True)
    page.locator("[data-filter='1']").focus()
    page.keyboard.press("Enter")
    page.locator("#scan").focus()
    page.keyboard.press("Enter")
    expect(page.locator(".entry")).to_have_count(1)
    page.locator("#forecast summary").focus()
    page.keyboard.press("Enter")
    expect(page.locator("#forecastbody tbody tr")).to_have_count(2)
    for width in [320,390,768,1150]:
        page.set_viewport_size({"width":width,"height":780})
        assert page.evaluate("document.documentElement.scrollWidth === innerWidth"),width
    page.locator("[data-profile='0']").focus()
    page.keyboard.press("Space")
    page.locator("#file").focus()
    page.keyboard.press("Enter")
    page.locator("#commit").focus()
    page.keyboard.press("Enter")
    expect(page.locator("#advance")).to_be_enabled()
    assert not external,external
    print("No external requests. After disconnecting browser network, keyboard-only lens, scan, forecast, selection and filing completed.")
    print("Viewport widths 320, 390, 768 and 1150: no horizontal overflow with open forecast.")
    browser.close()

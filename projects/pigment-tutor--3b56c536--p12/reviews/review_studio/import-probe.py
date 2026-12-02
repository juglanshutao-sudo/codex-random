import json
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
    page=browser.new_page()
    page.goto("http://127.0.0.1:18812/")
    page.wait_for_selector("#fit:enabled")
    session=page.request.get("http://127.0.0.1:18812/api/sample").json()
    session.pop("model")
    validate=page.request.post("http://127.0.0.1:18812/api/validate",data={"project":session})
    print("API validate (missing model)",validate.status,validate.json())
    page.locator("#file-session").set_input_files({"name":"labels-only.json","mimeType":"application/json","buffer":json.dumps(session).encode()})
    page.wait_for_function("document.querySelector('#message').textContent.includes('Restored')")
    print("after Open",page.locator("#message").inner_text(),page.locator("#model-status").inner_text(),page.locator("#stroke-count").inner_text())
    page.locator("#fit").click()
    page.wait_for_selector("#message.error")
    print("Fit error",repr(page.locator("#message").inner_text()))
    browser.close()

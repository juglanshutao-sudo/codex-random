import json, os
from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ["CHROME_PATH"])
    page = browser.new_page(reduced_motion="reduce")
    page.goto((Path.cwd() / "index.html").as_uri())
    state = page.evaluate("""() => {
      const q = id => document.getElementById(id)
      const seek = value => { q("seek").value = value; q("seek").dispatchEvent(new Event("input")) }
      seek(11.125)
      const release = {label:q("contact").textContent, a:q("handL").classList.contains("touched"), b:q("handR").classList.contains("touched")}
      seek(96)
      return {release, end:q("seek").getAttribute("aria-valuetext")}
    }""")
    print(json.dumps(state, ensure_ascii=False))
    assert state["release"] == {"label":"乙留指","a":True,"b":True}
    browser.close()

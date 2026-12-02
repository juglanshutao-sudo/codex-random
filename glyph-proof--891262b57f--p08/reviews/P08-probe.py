"""Run from Glyph Proof project root. --legacy only replays the original truncations.
Optional --study DIR uses already generated release_study.py output.
"""
import argparse
import functools
import http.server
import json
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

args = argparse.ArgumentParser()
args.add_argument("--legacy", action="store_true")
args.add_argument("--study", type=Path)
settings = args.parse_args()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    source = Path("examples/source.ttf")
    for n in (7, 50, 300, 700):
        candidate = root / f"short{n}.ttf"
        out = root / f"out{n}"
        candidate.write_bytes(source.read_bytes()[:n])
        p = subprocess.run([sys.executable, "-B", "audit.py", source, candidate, "examples/phrases.tsv", out],
                           capture_output=True, text=True)
        expect = 1 if settings.legacy and n != 7 else 2
        print(n, p.returncode, p.stderr.splitlines()[-1])
        assert p.returncode == expect and not out.exists()
        if not settings.legacy:
            assert "Traceback" not in p.stderr
    if settings.legacy:
        sys.exit()
    study = (settings.study or root/"study").resolve()
    if not settings.study:
        subprocess.run([sys.executable,"-B","release_study.py",study], check=True)
    expected = {"office-heading","stacked-accent","arabic-office","hebrew-greeting"}
    proof = study/"without-liga-marks"
    data = json.loads((proof/"report.json").read_text())
    assert {r["id"] for r in data["rows"] if r["differences"]} == expected
    scripts = {r["script"] for r in data["rows"]}
    assert scripts == {"Latn","Arab","Hebr","Grek","Cyrl"}
    for row in data["rows"]:
        if row["direction"] == "rtl":
            assert row["candidate"][0]["cluster"] >= row["candidate"][-1]["cluster"]
    from playwright.sync_api import sync_playwright
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(study))
    with http.server.ThreadingHTTPServer(("127.0.0.1",0),handler) as serve, sync_playwright() as pw:
        threading.Thread(target=serve.serve_forever,daemon=True).start()
        base = f"http://127.0.0.1:{serve.server_port}"
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
        for width in [375,1200]:
            page = browser.new_page(viewport={"width":width,"height":820})
            page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base+"/") else route.abort())
            page.goto(base+"/without-liga-marks/proof.html")
            cards = page.locator("article:visible")
            assert cards.count() == 8
            page.keyboard.press("Tab"); page.keyboard.press("Tab"); page.keyboard.press("Space")
            assert cards.count() == 4
            page.keyboard.press("Tab"); page.keyboard.press("Enter")
            assert "+0.01514 em" in cards.first.inner_text()
            assert [x.split()[0] for x in cards.locator(".meta").all_inner_texts()] == [
                "office-heading","stacked-accent","arabic-office","hebrew-greeting"]
            assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
            page.get_by_role("button",name="全部样文").click()
            assert cards.count() == 8
            page.goto(base+"/retained/proof.html")
            page.get_by_role("button",name="仅看差异").click()
            assert page.get_by_text("全部样文通过。").is_visible() and cards.count() == 0
            print("viewport",width,"8→4→8; +0.01514 em; retained empty filter OK")
            page.close()
        browser.close()

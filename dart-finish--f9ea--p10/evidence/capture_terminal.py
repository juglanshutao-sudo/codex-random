"""Capture the live CLI in a local, line-oriented Chromium terminal using a real PTY.

Optional evidence tools: pexpect 4.9, Playwright and Chromium. The game needs only Python.
"""
from pathlib import Path
import os
import sys
import pexpect
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
session = pexpect.spawn(sys.executable, ["-B","darts.py","play","--profile","perfect",
                        "--score","32","--visits","2","--seed","7"],
                        cwd=str(ROOT), encoding="utf8", timeout=10)
session.expect_exact("aim> ")
initial = session.before + "aim> "

def submit(line):
    session.sendline(line)
    stop = session.expect_exact(["aim> ",pexpect.EOF])
    return session.before + ("aim> " if stop == 0 else "")

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),
                                args=["--no-sandbox"])
    page = browser.new_page(viewport={"width":980,"height":590})
    page.expose_function("sendLine",submit)
    page.set_content("""<!doctype html><meta charset=utf-8><title>Checkout notebook PTY</title>
      <style>
        body {margin:24px;background:#171d1b;color:#e4e9e5}
        pre,input {font:17px/1.48 monospace;white-space:pre-wrap;overflow-wrap:anywhere}
        input {border:0;border-bottom:1px solid #b7d0be;background:transparent;color:inherit}
      </style><pre id="log" role="log"></pre><input id="line" autofocus aria-label="Terminal input">
      <script>
        line.onkeydown=async e=>{
          if(e.key==='Enter'){
            const s=line.value;line.value='';
            log.textContent+=await window.sendLine(s);
          }
        }
      </script>""")
    page.locator("#log").evaluate("(el,text)=>el.textContent=text",initial)
    for command, marker in [("S16","16 left"),("T20","BUST: overscore"),("D16","CHECKOUT WON")]:
        page.locator("input").fill(command)
        page.locator("input").press("Enter")
        page.wait_for_function("s=>document.querySelector('#log').textContent.includes(s)",arg=marker)
    page.locator("input").evaluate("el=>el.remove()")
    page.screenshot(path=str(ROOT/"evidence"/"terminal-checkout.png"))
    browser.close()

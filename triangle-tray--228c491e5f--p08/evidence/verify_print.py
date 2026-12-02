"""Optional verification tool. Requires Playwright Python, Chromium and Poppler."""
import argparse
import csv
from pathlib import Path
import re
import os
from playwright.sync_api import sync_playwright
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
P=argparse.ArgumentParser()
P.add_argument("--labels",action="store_true",help="also check cut-apart cup labels")
P.add_argument("--preview",type=Path,help="save first label page as PNG")
args=P.parse_args()

def cli(*words):
    subprocess.run([sys.executable,"-B",str(ROOT/"tray.py"),*map(str,words)],stdout=subprocess.DEVNULL,check=True)

def render(markup,out,profile):
    env=dict(os.environ, XDG_CONFIG_HOME=str(profile/"config"), XDG_CACHE_HOME=str(profile/"cache"))
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which("chromium"),env=env,
                                   args=["--disable-dev-shm-usage","--disable-crash-reporter"])
        page=browser.new_page()
        page.set_content(markup.read_text())
        page.evaluate("document.fonts.ready")
        page.pdf(path=str(out),format="A4",prefer_css_page_size=True,display_header_footer=False)
        browser.close()
    txt=subprocess.check_output(["pdftotext","-layout",str(out),"-"]).decode()
    return [x for x in txt.split("\f") if x.strip()]

with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    a="STAFF-A-"+"青"*80+"-END-A"
    b="STAFF-B-"+"橙"*80+"-END-B"
    cli("prepare",work/"db","--people","300","--a",a,"--b",b)
    cli("print",work/"db",work/"prints")
    staff=work/"prints/staff"
    with (staff/"preparation.csv").open() as f: rows=list(csv.DictReader(f))
    sid=rows[0]["card"].split("-")[0]
    pages=render(staff/"preparation.html",work/"prep.pdf",work/"profile")
    assert len(pages)>1
    for i,txt in enumerate(pages,1):
        dense="".join(txt.split())
        for term in ("仅工作人员",sid,"STAFF-A-","-END-A","STAFF-B-","-END-B"):
            assert term in dense,(i,term)
    ids=re.findall(re.escape(sid)+r"-\d{3}","".join(pages))
    assert ids==[r["card"] for r in rows]
    print(f"Chromium A4, 300 trays, {len(pages)} kitchen sheets. Every page has staff marking, session ID, both long sample keys and ordered rows. Each of 300 card IDs appears exactly once.")
    if args.labels:
        pages=render(staff/"cup-labels.html",work/"labels.pdf",work/"profile")
        assert len(pages)==34,len(pages)
        for i,txt in enumerate(pages):
            assert "STAFF-" not in txt and "END-" not in txt
            dense="".join(txt.split())
            for row in rows[i*9:(i+1)*9]:
                for pos,key in zip("左中右",("code1","code2","code3")):
                    assert pos+row[key] in dense,(row,txt)
                assert dense.count(row["card"])==3,(row,txt)
        print(f"900 detachable labels, {len(pages)} A4 sheets; each of 300 card IDs appears on its own three labels; all left/centre/right codes match the frozen serving key.")
        if args.preview:
            subprocess.run(["pdftoppm","-f","1","-l","1","-r","105","-png","-singlefile",str(work/"labels.pdf"),str(work/"preview")],check=True)
            shutil.copyfile(work/"preview.png",args.preview)

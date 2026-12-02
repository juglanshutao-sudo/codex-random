"""Offline Chromium interaction checks, including legacy and partial archives."""
import argparse
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright
from growth import grow
from history import read, write
from verify import ROOT, command, require


def open_page(page, path):
    page.set_content(path.read_text(encoding="utf-8"),wait_until="load")
    page.wait_for_function("document.querySelector('#edition').textContent.startsWith('EDITION')")


def position(page, n):
    page.locator("#timeline").fill(str(n))


def check_visit(page, r, mode, n):
    position(page,n)
    if mode == "deposit":
        row=r["events"][n-1]
        expected="Attached"
        point,parent=row[:2],row[2:]
    else:
        row=r["launches"][n-1]
        expected=("Attached","Escaped","Timed out")[row[0]]
        point=row[2:]
        deposits=sum(launch[0]==0 for launch in r["launches"][:n])
        parent=r["events"][deposits-1][2:] if row[0]==0 else None
        require(page.locator("#travel").inner_text()==f"{row[1]:,} steps","wrong walk length")
    require(page.locator("#outcome").inner_text()==expected,"wrong walker fate")
    require(page.locator("#terminal").inner_text()==", ".join(map(str,point)),"wrong terminal cell")
    require(page.locator("#parent").inner_text()==(", ".join(map(str,parent)) if parent else "—"),"wrong parent")
    # Check every occupied cell in the offscreen raster, independent of the film's textual labels.
    cells=page.evaluate("Array.from(ink).flatMap((v,i)=>v < 0 ? [] : [[i % 150, Math.floor(i / 150), v]])")
    count=n if mode=="deposit" else deposits
    expected_ink={(x,y,0) for x,y in r["seeds"]}
    expected_ink.update((x,y,min(3,4*i//r["target"])) for i,(x,y,*_) in enumerate(r["events"][:count]))
    require({tuple(c) for c in cells}==expected_ink,"wrong time prefix or pigment assignment")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--screenshots",type=Path,help="optional directory for desktop and mobile samples")
    args=parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(exist_ok=True,parents=True)
    edition=ROOT/"edition-0073"
    recs=[read(p) for p in sorted(edition.glob("*.gz"))]
    issues=[]
    with TemporaryDirectory() as d,sync_playwright() as engine:
        browser=engine.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
        desk=browser.new_context(viewport={"width":1280,"height":850},offline=True)
        page=desk.new_page()
        page.on("pageerror",lambda exc:issues.append(str(exc)))
        open_page(page,edition/"reader.html")
        require(page.get_by_role("button",name="Play",exact=True).is_visible(),"reader did not open paused")
        for i,r in enumerate(recs):
            page.locator("nav button").nth(i).click()
            page.locator("#mode").select_option("deposit")
            for n in (1,37,211,840):
                check_visit(page,r,"deposit",n)
            page.locator("#mode").select_option("launch")
            for fate in (0,1,2):
                launch=next(j for j,row in enumerate(r["launches"],1) if row[0]==fate)
                check_visit(page,r,"launch",launch)
            page.locator("#timeline").focus()
            page.keyboard.press("Home")
            require(page.locator("#outcome").inner_text()=="Seed mask","Home did not restore mask")
            page.keyboard.press("ArrowRight")
            require(page.locator("#timeline").input_value()=="1","keyboard step failed")
            page.keyboard.press("End")
            require(int(page.locator("#timeline").input_value())==len(r["launches"]),"End failed")
        page.locator("nav button").nth(1).click()
        page.locator("#mode").select_option("deposit")
        position(page,619)
        if args.screenshots: page.screenshot(path=str(args.screenshots/"reader-desktop.png"))
        page.get_by_role("button",name="Play",exact=True).click()
        page.wait_for_function("Number(document.querySelector('#timeline').value)>619")
        page.get_by_role("button",name="Pause",exact=True).click()
        mobile=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,offline=True)
        phone=mobile.new_page();phone.on("pageerror",lambda exc:issues.append(str(exc)))
        open_page(phone,edition/"reader.html")
        phone.locator("nav button").nth(2).tap()
        phone.locator("#prev").tap()
        require(phone.locator("#timeline").input_value()=="839","touch step failed")
        require(phone.evaluate("document.documentElement.scrollWidth===innerWidth"),"mobile horizontal overflow")
        if args.screenshots: phone.screenshot(path=str(args.screenshots/"reader-mobile.png"),full_page=True)
        tmp=Path(d)
        legacy=dict(recs[0]); del legacy["launches"]
        write(tmp/"old.gz",legacy)
        command("replay",tmp/"old.gz","--vector-only","--out",tmp/"legacy")
        page=desk.new_page()
        page.on("pageerror",lambda exc:issues.append(str(exc)))
        open_page(page,tmp/"legacy/reader.html")
        require(page.locator("option[value=launch]").evaluate("(option) => option.disabled"),
                "legacy archive invents launches: "+str(page.locator("#mode").evaluate("(node)=>node.outerHTML")))
        check_visit(page,legacy,"deposit",391)
        partial=grow(73,"fault",100,5,record_launches=True)
        write(tmp/"partial.gz",partial)
        command("replay",tmp/"partial.gz","--vector-only","--out",tmp/"partial")
        page=desk.new_page()
        page.on("pageerror",lambda exc:issues.append(str(exc)))
        open_page(page,tmp/"partial/reader.html")
        require("PARTIAL · 2/100 deposits" in page.locator("#runStatus").inner_text(),"partial target hidden")
        browser_version=browser.version
        browser.close()
    require(not issues,f"browser errors: {issues}")
    print(json.dumps({"browser":browser_version,"offline":True,"viewport_desktop":[1280,850],
                      "viewport_touch":[390,844],"complete_plate_deposit_prefixes":12,
                      "launch_prefixes_checked":9,"each_typed_fate_checked_on_every_plate":True,
                      "keyboard_home_end_arrows":True,"play_pause_and_touch_step":True,
                      "legacy_and_partial_archives":True,"page_errors":issues},indent=2))


if __name__=="__main__":
    main()

"""Browser acceptance: python tests/browser.py. Requires Playwright and Chromium."""
import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from playwright.sync_api import sync_playwright, expect

BASE = Path(__file__).resolve().parents[1]
EVIDENCE = BASE / "evidence"


def check(browser, url, mobile, stage):
    context = browser.new_context(viewport={"width":390 if mobile else 1280,"height":844 if mobile else 800},
                                  has_touch=mobile,is_mobile=mobile,reduced_motion="reduce",accept_downloads=True)
    page = context.new_page()
    errors = []
    page.on("pageerror",lambda err: errors.append(str(err)))
    page.goto(url)
    expect(page.locator("#verdict")).to_have_text("基元相消")
    page.evaluate("document.fonts.ready")
    page.screenshot(path=EVIDENCE / (stage + ("-mobile.png" if mobile else "-desktop.png")))
    width = page.evaluate("({viewport:innerWidth,document:document.documentElement.scrollWidth})")
    assert width["viewport"] == width["document"]
    target = page.locator('button[data-h="1"][data-k="1"]')
    if mobile:
        target.tap()
    else:
        page.locator('[aria-pressed="true"]').focus()
        page.keyboard.press("ArrowLeft")
        page.keyboard.press("ArrowUp")
        page.keyboard.press("Enter")
    expect(page.locator("#verdict")).to_have_text("双重消光")
    if mobile:
        expect(page.locator("#plot-readout")).to_be_visible()
        for h,k,label in [(2,0,"基元相消"),(2,2,"有反射"),(1,0,"中心化消光"),(1,1,"双重消光")]:
            page.locator(f'button[data-h="{h}"][data-k="{k}"]').tap()
            expect(page.locator("#quick-cause")).to_have_text(label)
            expect(page.locator("#quick-hkl")).to_have_text(f"({h} {k} 0)")
            assert page.locator("#quick-values").inner_text().startswith("C = ")
        page.screenshot(path=EVIDENCE / (stage + "-mobile-selection.png"))
    page.locator("#reset").click()
    expect(page.locator("#verdict")).to_have_text("基元相消")
    page.locator("#compare-run").click()
    expect(page.locator("#comparison")).to_be_visible()
    expect(page.locator("#compare-id")).to_contain_text("(2 0 0)")
    def check_pair(old,new,i,j):
        row = page.locator("#compare-data tr").last
        expect(row.locator("td").nth(0)).to_have_text(old)
        expect(row.locator("td").nth(1)).to_have_text(new)
        strengths = page.locator("#compare-data tr").nth(4).locator("td")
        expect(strengths.nth(0)).to_have_text(i)
        expect(strengths.nth(1)).to_have_text(j)
    check_pair("基元相消","有反射","0","4")
    page.locator('button[data-h="1"][data-k="0"]').click()
    check_pair("中心化消光","中心化消光","0","0")
    page.locator('button[data-h="1"][data-k="1"]').click()
    check_pair("双重消光","中心化消光","0","0")
    expect(page.locator("#compare-delta")).to_contain_text("ΔB = 1/2")
    page.locator("#compare").scroll_into_view_if_needed()
    page.locator("#compare").screenshot(path=EVIDENCE / (stage + ("-mobile" if mobile else "-desktop") + "-contrast.png"))
    page.locator("#reset").click()
    expect(page.locator("#verdict")).to_have_text("基元相消")
    expect(page.locator("#comparison")).to_be_hidden()
    weight = page.get_by_role("textbox",name="权重",exact=True).nth(1)
    weight.fill("1/0")
    page.get_by_role("button",name="应用晶胞并计算").click()
    expect(page.locator("#editStatus")).to_contain_text("分母")
    expect(page.locator("#export")).to_be_disabled()
    weight.fill("1/2")
    page.get_by_role("button",name="应用晶胞并计算").click()
    expect(page.locator("#intensity")).to_have_text("4")
    expect(page.locator("#B")).to_have_text("1/2")
    with page.expect_download() as downloaded:
        page.locator("#export").click()
    with tempfile.TemporaryDirectory() as tmp:
        file = Path(tmp) / downloaded.value.suggested_filename
        downloaded.value.save_as(file)
        rows = list(csv.DictReader(file.read_text().splitlines()))
    assert len(rows)==81
    assert next(r["I"] for r in rows if (r["h"],r["k"])==("2","0"))=="4"
    page.locator("#center").select_option("I")
    for name,value in zip("hkl",("-1","0","0")): page.locator("#"+name).fill(value)
    page.get_by_role("button",name="计算反射").click()
    expect(page.locator("#verdict")).to_have_text("中心化消光")
    expect(page.locator("#F")).to_have_text("0")
    weight.fill("-1")
    page.locator("#h").fill("0")
    page.get_by_role("button",name="计算反射").click()
    expect(page.locator("#verdict")).to_have_text("原点直射项 · 基元相消")
    expect(page.locator('[aria-pressed="true"]')).to_have_attribute("aria-label","(0, 0, 0) · 原点直射项 · 基元相消 · |F|² = 0")
    if mobile: expect(page.locator("#quick-cause")).to_have_text("原点直射项 · 基元相消")
    assert not errors, errors
    context.close()
    return {"viewport":width,"desktop_or_touch_grid":"110 both","invalid_denominator":"rejected",
            "changed_200_intensity":"4","csv_rows":len(rows),"contrast_200_100_110":["motif→present 0→4","centering→centering 0→0","both→centering 0→0"],"origin_zero":"origin + motif in certificate and map","signed_I_minus100":"centering","pageerrors":errors}


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage",default="v3")
    args = parser.parse_args()
    with subprocess.Popen([sys.executable,str(BASE/"serve.py"),"--port","0"],stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL,text=True,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"}) as server:
        try:
            url = server.stdout.readline().strip()
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=shutil.which("chromium"),args=["--disable-dev-shm-usage"])
                results = {name:check(browser,url,mobile,args.stage) for name,mobile in [("desktop",False),("mobile",True)]}
                print(json.dumps(results,ensure_ascii=False,indent=2))
                browser.close()
        finally:
            server.terminate()

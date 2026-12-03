"""Run from project root with Chromium, Python Playwright and PyMuPDF installed."""
from pathlib import Path
import json
import fitz
from playwright.sync_api import sync_playwright

from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
root = Path.cwd()
server = ThreadingHTTPServer(("127.0.0.1",0), SimpleHTTPRequestHandler)
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
    page = browser.new_page(viewport={"width":1280,"height":920}, locale="zh-CN")
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(f"http://127.0.0.1:{server.server_port}/index.html")
    page.evaluate("document.fonts.ready")
    page.screenshot(path="demo/v3/desktop.png",full_page=True)
    # A caller follows couple 2 from the old neighbor through both end positions.
    page.locator("#begin").click()
    stations=[]
    for i in range(6):
        stations.append([page.locator("#round").input_value(),page.locator("#beat").input_value(),page.locator("#task").inner_text()])
        assert page.locator('#board circle[stroke="#a84428"]').count()==2
        if i==3:
            page.screenshot(path="demo/v3/desktop-drill.png",full_page=True)
            page.set_viewport_size({"width":390,"height":844})
            page.screenshot(path="demo/v3/mobile-station.png",full_page=True)
            page.set_viewport_size({"width":1280,"height":920})
        if i<5: page.locator("#forestop").click()
    assert [[int(r),int(t)] for r,t,_ in stations]==[[0,60],[1,0],[1,48],[1,56],[1,60],[2,0]]
    assert "来邻编号 4" in stations[-1][2]
    page.evaluate("sheets()")
    page.pdf(path="demo/v3/head-return.pdf",print_background=True,prefer_css_page_size=True)
    guide=fitz.open("demo/v3/head-return.pdf")
    assert len(guide)==8
    lasttext=" ".join(guide[-1].get_text().split())
    assert all(v in lasttext for v in ["队端摆牌练习","迎 4","队首"])
    guide[-1].get_pixmap().save("demo/v3/drill-sheet.png")
    page.locator("#forestop").click()
    assert page.locator("#round").input_value()=="0"
    page.locator("#leave").click()
    assert not page.locator("#lesson").is_visible()
    Path("evidence/v3/browser-drill.json").write_text(json.dumps(stations,ensure_ascii=False,indent=2)+"\n")
    page.select_option("#round","0")
    # Read the caller display through every beat and the four-beat pre-call windows.
    trace = page.evaluate("""() => Array.from({length:64}, (_,beat)=>{
      const slider=document.querySelector('#beat');slider.value=beat;
      slider.dispatchEvent(new Event('input'));
      return [beat+1, document.querySelector('#cue').textContent,document.querySelector('#lead').textContent];
    })""")
    assert trace[4][2].startswith("现在预叫") and "右手" in trace[4][2]
    assert "邻居，绕背一周" in trace[-1][2]
    Path("evidence/v3/caller-64.tsv").write_text("beat\tfigure\tprecall\n"+"".join("\t".join(map(str,row))+"\n" for row in trace))

    page.get_by_role("button",name="B2",exact=True).click()
    page.get_by_role("button",name="下一个动作").click()
    page.get_by_role("button",name="下一个动作").click()
    assert "穿过" in page.locator("#cue").inner_text()
    page.get_by_role("button",name="下一个动作").click()
    assert page.locator("#round").input_value()=="1"
    assert all(n in page.locator("#ends").inner_text() for n in ["队首 2","队尾 3"])
    page.select_option("#speed","108")
    page.locator("#play").click()
    page.wait_for_function("Number(document.querySelector('#beat').value)>=1")
    page.locator("#play").click()
    assert "走拍" in page.locator("#play").inner_text()
    page.select_option("#round","1")
    page.set_viewport_size({"width":390,"height":844})
    page.screenshot(path="demo/v3/mobile-wait.png",full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    page.locator("#setup").click()
    page.locator("#n").fill("5")
    page.locator("#n").press("Tab")
    page.locator("#names").fill("春 夏 秋 冬 春")
    page.locator("#apply").click()
    assert page.locator("#validation").inner_text()
    page.locator("#names").fill("春 夏 秋 冬 雨")
    page.locator("#apply").click()
    assert "队尾 雨" in page.locator("#ends").inner_text()
    page.select_option("#round","1")
    assert "队首 夏" in page.locator("#ends").inner_text()
    # The initially unpaired odd couple starts waiting immediately.
    page.locator("#pair").select_option("4")
    page.locator("#edge").select_option("队尾")
    page.locator("#begin").click()
    assert "1 / 5" in page.locator("#stopname").inner_text()
    assert page.locator("#round").input_value()=="0"
    # The last wait can re-enter the opening round of a repeated dance.
    page.locator("#pair").select_option("0")
    page.locator("#edge").select_option("队首")
    page.locator("#begin").click()
    for _ in range(4): page.locator("#forestop").click()
    assert "绕背" in page.locator("#lead").inner_text()
    page.locator("#forestop").click()
    assert "续跳" in page.locator("#stopname").inner_text()
    assert "春 与 夏" in page.locator("#endguide").inner_text()
    page.locator("#leave").click()
    # Long identifiers and the maximum number of pairs.
    page.locator("#setup").click()
    page.locator("#n").fill("12")
    page.locator("#n").press("Tab")
    page.locator("#names").fill(" ".join(f"云舟{i:02d}" for i in range(1,13)))
    page.locator("#apply").click()
    assert page.locator("#round option").count()==24,(page.locator("#validation").inner_text(),page.locator("#names").input_value())
    page.select_option("#round","23")
    assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
    page.evaluate("sheets()")
    mx=page.pdf(print_background=True,prefer_css_page_size=True)
    maxdoc=fitz.open(stream=mx,filetype="pdf")
    assert len(maxdoc)==10,len(maxdoc)
    page.locator("#pair").select_option("11")
    page.locator("#edge").select_option("队尾")
    page.locator("#begin").click()
    extended=fitz.open(stream=page.pdf(print_background=True,prefer_css_page_size=True),filetype="pdf")
    assert len(extended)==11,len(extended)
    extended_text=" ".join(extended[-1].get_text().split())
    assert "云舟12" in extended_text and "续跳" in extended_text
    page.reload()
    # Exercise the user-facing command and also Chromium PDF output.
    page.evaluate("window.print=()=>{window.printRequested=true}")
    page.locator("#print").click()
    assert page.evaluate("window.printRequested")
    page.pdf(path="demo/v3/four-pairs.pdf",print_background=True,prefer_css_page_size=True)
    doc=fitz.open("demo/v3/four-pairs.pdf")
    assert len(doc)==7
    for i,p in enumerate(doc):
        assert len(p.get_text().strip())>65,(i,p.get_text())
    doc[0].get_pixmap(matrix=fitz.Matrix(1,1)).save("demo/v3/call-card.png")
    report={"browser":browser.version,"defaultPrintPages":len(doc),"maximumPrintPages":len(maxdoc),"withDrillFour":len(guide),"withDrillTwelve":len(extended),"roundTwoEnds":"队首 2、队尾 3","customLabels":"春 夏 秋 冬 雨","desktopViewport":[1280,920],"mobileViewport":[390,844],"pageErrors":errors}
    assert not errors,errors
    Path("evidence/v3/browser.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(report)
    browser.close()

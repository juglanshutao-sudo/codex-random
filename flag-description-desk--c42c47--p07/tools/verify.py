"""Replay through Chromium. Output must be a new directory."""
import argparse, json, shutil, copy
import xml.etree.ElementTree as ET
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
import fitz
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
ap=argparse.ArgumentParser()
ap.add_argument("output",type=Path)
ap.add_argument("--sample",type=Path,help="Purple Pen Sample Event.ppen at the pinned revision")
args=ap.parse_args()
out=args.output.resolve()
out.mkdir(parents=True,exist_ok=False)
results={}
class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass
server=ThreadingHTTPServer(("127.0.0.1",0),partial(QuietHandler,directory=ROOT))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as session:
    browser=session.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox","--disable-dev-shm-usage"])
    page=browser.new_page(viewport={"width":1366,"height":940},device_scale_factor=1)
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(f"http://127.0.0.1:{server.server_port}/index.html")
    page.locator("#box-D").wait_for()
    page.screenshot(path=str(out/"desktop.png"))
    def data():
        return page.evaluate("JSON.parse(JSON.stringify(project))")
    baseline=data()
    page.locator("#box-G").select_option("11.1S")
    for i in (0,1):
        page.locator(".rbtn").nth(i).click()
        page.locator("#txt").click()
        words=page.locator("#preview .words").all_text_contents()
        assert sum(w=="石群 · 南侧" for w in words)==2-i
    results["shared_edits"]="31: 山脊线 [1,5], 溪谷线 [3]; 3 printed visits updated"
    page.get_by_role("button",name="↶ 撤销").click()
    assert data()==baseline
    page.locator(".rbtn").first.click()
    page.locator("#preview tr[data-i='2']").focus()
    page.keyboard.press("Enter")
    assert page.locator(".pointhead b").inner_text()=="34"
    page.locator("#editRoute").click()
    page.get_by_role("button",name="上移访问 3",exact=True).click()
    page.locator("#done").click()
    assert data()["routes"][0]["visits"][:3]==["s","b","a"]
    page.locator("#box-D").select_option("2.1")
    changed=data()
    with page.expect_download() as dl:
        page.locator("#save").click()
    dl.value.save_as(str(out/"reopened.flag.json"))
    page.reload()
    page.locator("#file").set_input_files(out/"reopened.flag.json")
    page.wait_for_function("document.getElementById('status').textContent.includes('已打开')")
    assert data()==changed
    results["reopened"]="download -> reload -> open; exact project equality"
    page.locator("#file").set_input_files(ROOT/"demo"/"fork.ppen")
    page.wait_for_function("document.getElementById('status').textContent.includes('导入失败')")
    results["fork"]=page.locator("#status").inner_text()
    assert data()==changed
    if args.sample:
        page.locator(".rbtn").nth(1).click()
        page.locator("#preview tr[data-i='3']").click()
        previous=page.evaluate("JSON.stringify([project,rid,index,mode,stack])")
        variants={}
        for name,target in [("缺属性",None),("空串",""),("空白","   "),("未知访问","bad-id"),("自环","6")]:
            root=ET.parse(args.sample).getroot()
            link=root.find("course-control[@id='6']/next")
            link.attrib={} if target is None else {"course-control":target}
            page.evaluate("document.getElementById('status').textContent=''")
            page.locator("#file").set_input_files({"name":name+".ppen","mimeType":"application/xml","buffer":ET.tostring(root)})
            page.wait_for_function("document.getElementById('status').textContent.includes('导入失败')")
            msg=page.locator("#status").inner_text()
            assert "White" in msg and "访问 6" in msg and page.evaluate("JSON.stringify([project,rid,index,mode,stack])")==previous
            variants[name]=msg
        results["rejected_links"]=variants
        page.locator("#file").set_input_files(args.sample)
        page.wait_for_function("project.title==='Sample Event'")
        gold=json.loads((ROOT/"evidence/v0-sample.json").read_text())
        parsed=page.evaluate("Object.fromEntries(project.routes.map(r=>[r.name,sequence(project,r).map(v=>v.c.code||v.c.kind)]))")
        assert parsed==gold["routes"]
        assert next(c for c in data()["controls"] if c["code"]=="31")["box"]==gold["point31"]
        results["upstream_routes"]=parsed
    page.locator("#file").set_input_files(ROOT/"demo/northridge.flag.json")
    page.wait_for_function("project.title==='北岭森林定向日' && !project.log")
    page.locator("#sym").click()
    page.locator("#print").click()
    assert page.locator(".proofRoute").count()==2
    assert "草稿" not in page.locator(".proofRoute").all_inner_texts()[0]
    page.locator("#returnDesk").click()
    # Open a real incomplete route by removing its finish, then save and reopen the draft.
    page.locator("#editRoute").click()
    page.get_by_role("button",name="移除访问 8",exact=True).click()
    page.locator("#done").click()
    with page.expect_download() as download:
        page.locator("#save").click()
    download.value.save_as(str(out/"draft.flag.json"))
    page.reload()
    page.locator("#file").set_input_files(out/"draft.flag.json")
    page.wait_for_function("project.routes[0].visits.length===7")
    page.locator("#print").click()
    assert "末位缺少终点" in page.locator(".proofRoute").first.inner_text()
    assert "起点 › 31 › 34 › 38 › 42 › 31 › 47" in page.locator(".proofRoute").first.inner_text()
    page.screenshot(path=str(out/"draft-check.png"))
    page.locator("#returnDesk").click()
    draft=fitz.open(stream=page.pdf(prefer_css_page_size=True),filetype="pdf")
    draft.save(out/"草稿双卡.pdf")
    for sheet in (0,1):
        txt=draft[sheet].get_text()
        assert "末位缺少终点" in txt and "草稿" in txt
    assert "草稿" not in draft[2].get_text()
    page.locator("#editRoute").click()
    page.get_by_role("button",name="下移访问 1",exact=True).click()
    page.locator("#appendPoint").select_option("z")
    page.locator("#append").click()
    page.get_by_role("button",name="上移访问 8",exact=True).click()
    page.locator("#done").click()
    page.locator("#print").click()
    issues=page.locator(".proofRoute").first.inner_text()
    assert "访问 2 的起点应在首位" in issues and "访问 7 的终点应在末位" in issues
    results["draft_proof"]={"reopened":"missing finish, retained seven visits; first two PDF pages marked", "misplaced":issues}
    page.locator("#returnDesk").click()
    page.locator("#file").set_input_files(ROOT/"demo/northridge.flag.json")
    page.wait_for_function("!project.log")
    # Use the same beforeprint hook and print stylesheet as the user-visible action.
    page.pdf(path=str(out/"双卡印样.pdf"),prefer_css_page_size=True,print_background=True)
    doc=fitz.open(out/"双卡印样.pdf")
    assert len(doc)==4
    results["pdf"]=[{"width_mm":round(p.rect.width*25.4/72,2),"height_mm":round(p.rect.height*25.4/72,2),"words":p.get_text()[:110]} for p in doc]
    doc[0].get_pixmap(matrix=fitz.Matrix(2,2),clip=fitz.Rect(12,12,230,290)).save(str(out/"print-proof.png"))
    def pitch(p):
        chars={w[4]:(w[0]+w[2])/2 for w in p.get_text("words") if w[4] in list("ABCDEFGH")}
        return [round((chars[b]-chars[a])*25.4/72,4) for a,b in zip("ABCDEFG","BCDEFGH")]
    results["grid_pitch_mm"]={"6":pitch(doc[0])}
    for i,expected in [(0,["31","34","38","42","31","47"]),(2,["42","38","31"])]:
        for sheet in [i,i+1]:
            assert [w[4] for w in doc[sheet].get_text("words") if w[4] in expected]==expected
    doc[1].get_pixmap(matrix=fitz.Matrix(2,2),clip=fitz.Rect(12,12,350,290)).save(str(out/"text-proof.png"))

    page.set_viewport_size({"width":390,"height":844})
    page.screenshot(path=str(out/"mobile.png"),full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    page.locator("#txt").click()
    page.locator("#preview tr[data-i='3']").click()
    assert page.locator(".pointhead b").inner_text()=="38"
    page.locator("#dictionary").click()
    page.locator("#presetFile").set_input_files(ROOT/"demo/club.preset.json")
    page.wait_for_function("project.layout.paper==='A5'")
    assert data()["words"]["2.6"]=="碎石堆群"
    p5=fitz.open(stream=page.pdf(prefer_css_page_size=True),filetype="pdf")
    results["grid_pitch_mm"]["5"]=pitch(p5[0])
    page.locator("#newRoute").click()
    page.locator("#rname").fill("第三路线")
    page.locator("#createRoute").click()
    page.locator("#appendPoint").select_option("a")
    page.locator("#append").click()
    page.locator("#done").click()
    assert data()["routes"][-1]["visits"]==["a"]
    page.locator("#fresh").click();page.locator("#ename").fill("新赛事");page.locator("#createEvent").click()
    page.locator("#makePoint").click();page.locator("#newcode").fill("81");page.locator("#confirmPoint").click();page.locator("#done").click()
    assert data()["controls"][0]["code"]=="81"
    long=baseline
    long["routes"]=long["routes"][:1]
    long["routes"][0]["visits"]=["s"]+["a","b","c","d"]*14+["z"]
    long["layout"].update(paper="A5",mm=7,lang="en",bind="top")
    page.locator("#file").set_input_files({"name":"long.json","mimeType":"application/json","buffer":json.dumps(long).encode()})
    page.wait_for_function("project.routes[0].visits.length===58")
    page.pdf(path=str(out/"long.pdf"),prefer_css_page_size=True)
    chunks=page.evaluate("[...document.querySelectorAll('.page')].map(p=>[p.dataset.view,p.querySelectorAll('tbody tr').length])")
    assert all(sum(n for k,n in chunks if k==v)==58 for v in ("sym","txt"))
    assert len(fitz.open(out/"long.pdf"))==len(chunks) and len(chunks)>=6
    results["grid_pitch_mm"]["7"]=pitch(fitz.open(out/"long.pdf")[0])
    assert all(abs(width-float(target))<0.15 for target,values in results["grid_pitch_mm"].items() for width in values)
    # Stress the actual font and header layout using a club's longest permitted labels.
    stress=copy.deepcopy(long)
    stress["title"]="北岭山地定向俱乐部赛前技术核对"*4
    stress["routes"][0]["name"]="山脊线训练组长距离个人赛线路"*4
    stress["layout"].update(lang="zh",mm=5)
    stress["words"]={k:"碎石堆群旁靠近林道转弯位置的缓坡边缘"*1 for k in ("2.6","11.1NW","2.4","11.1S","3.7","11.1SE")}
    page.locator("#file").set_input_files({"name":"stress.json","mimeType":"application/json","buffer":json.dumps(stress).encode()})
    page.wait_for_function("project.title.startsWith('北岭山地')")
    stress_pdf=fitz.open(stream=page.pdf(prefer_css_page_size=True),filetype="pdf")
    layout=page.evaluate("""() => {
      const out=document.getElementById("printout");out.classList.add("measuring");
      try{return Array.from(out.children,p=>({view:p.dataset.view,rows:p.querySelectorAll("tbody tr").length,
         marginMm:(p.getBoundingClientRect().bottom-p.querySelector(".scaleprint").getBoundingClientRect().bottom)*50/p.querySelector(".ruler").getBoundingClientRect().width}))}
      finally{out.classList.remove("measuring")}
    }""")
    assert all(row["marginMm"]>=9 for row in layout)
    assert len(stress_pdf)==len(layout)
    for view in ("sym","txt"):
        assert sum(row["rows"] for row in layout if row["view"]==view)==58
    assert all("50 mm" in p.get_text() and "IOF 2018" in p.get_text() for p in stress_pdf)
    codes={c["code"] for c in stress["controls"] if c["code"]}
    expected=[next(c["code"] for c in stress["controls"] if c["id"]==ref) for ref in stress["routes"][0]["visits"][1:-1]]
    for view in ("sym","txt"):
        actual=[]
        for i,entry in enumerate(layout):
            if entry["view"]==view:
                words=stress_pdf[i].get_text("words")
                # A-row numbering can itself equal a checkpoint code. B is the second column.
                header=next(w for w in words if w[4]==("B" if view=="sym" else "点号"))
                center=(header[0]+header[2])/2
                actual.extend(w[4] for w in words if w[4] in codes and abs((w[0]+w[2])/2-center)<2)
                labels=[w for w in words if w[4]=="100%"]
                assert len(labels)==1
                entry["pdf_bottom_mm"]=round((stress_pdf[i].rect.height-labels[0][3])*25.4/72,2)
                assert entry["pdf_bottom_mm"]>=9
        assert actual==expected
    stress_pdf.save(out/"长词分页.pdf")
    results["long_labels"]=layout
    results.update(long_pages=chunks,keyboard_mobile="true",errors=errors)
    assert not errors
    browser.close()
(out/"results.json").write_text(json.dumps(results,indent=2,ensure_ascii=False))

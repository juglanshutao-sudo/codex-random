import base64,json,re,sys,tempfile,threading
from pathlib import Path
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer
sys.path.insert(0,str(Path.cwd()))
from server import Handler
from pigment import labels
class Quiet(Handler):
    def log_message(self,*args): pass
with ThreadingHTTPServer(("127.0.0.1",0), Quiet) as server, sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url=f"http://127.0.0.1:{server.server_port}"
    browser=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":390,"height":844},has_touch=True,is_mobile=True)
    page.on("dialog",lambda d:d.accept())
    page.goto(url)
    def ready(): page.wait_for_selector("#fit:enabled")
    ready()
    sample=page.request.get(url+"/api/sample").json()
    sample.pop("model")
    def api(kind,project,**kwargs):
        response=page.request.post(url+"/api/"+kind,data={"project":project,**kwargs})
        assert response.ok,response.text()
        return response.json()
    print("missing-key API validate",api("validate",sample))
    m=api("fit",sample,mode="texture")
    print("missing-key API fit revision",m["revision"],m["counts"])
    page.locator("#file-session").set_input_files({"name":"labels-only.json","mimeType":"application/json","buffer":json.dumps(sample).encode()})
    page.wait_for_function("document.querySelector('#message').textContent.includes('Restored')")
    print("restore",page.locator("#model-status").inner_text(),page.locator("#stroke-count").inner_text())
    page.locator("#fit").tap()
    page.wait_for_function("document.querySelector('#model-status').textContent==='Model v1 · fitted'")
    sample["model"]=m
    r=api("score",sample)
    sc=np.frombuffer(base64.b64decode(r["score"]),dtype="<f8").reshape(r["height"],r["width"])
    painted=labels((r["width"],r["height"]),sample["plates"][0]["strokes"])
    # Independent tile enumeration; distance to 0.5 replaces 1-abs(2s-1).
    ranks=[]
    for y in range(0,sc.shape[0],24):
        for x in range(0,sc.shape[1],24):
            d=np.abs(sc[y:y+24,x:x+24]-.5)
            if painted[y:y+24,x:x+24].any() or d.min()>.15: continue
            oy,ox=np.unravel_index(d.argmin(),d.shape)
            ranks.append((float(d.mean()),(x+int(ox),y+int(oy))))
    ranks.sort(key=lambda i:i[0])
    points=[]
    for _,expected in ranks[:3]:
        page.locator("#inspect").tap()
        ready()
        coord=page.locator("#patch-coordinate").inner_text()
        points.append(tuple(map(int,re.findall(r"\d+",coord))))
        assert points[-1]==expected
    print("eligible tiles, first three browser targets",len(ranks),points,page.locator("#patch-score").inner_text())
    page.locator("#mark-paper").tap()
    assert page.locator("#mark-paper").is_disabled()
    print("marked status",page.locator("#patch-summary").inner_text(),page.locator("#stroke-count").inner_text())
    page.locator("#fit").tap()
    page.wait_for_function("document.querySelector('#model-status').textContent==='Model v2 · fitted'")
    assert not page.locator("#patch-panel").is_visible()
    with page.expect_download() as d: page.locator("#save").tap()
    p=Path(tmp)/"s.json";d.value.save_as(p)
    revised=json.loads(p.read_text())
    mark=revised["plates"][0]["strokes"][-1]
    assert mark["label"]=="paper" and tuple(mark["points"][0])==points[-1]
    regions=api("patches",revised)["regions"]
    assert not any(a["bounds"][0]<=points[-1][0]<a["bounds"][2] and a["bounds"][1]<=points[-1][1]<a["bounds"][3] for a in regions)
    print("refit revision",revised["model"]["revision"],"marked tile excluded")
    page.locator("#inspect").tap();ready()
    page.screenshot(path="/tmp/reviewstudio-34ba124d/ui-inspector.png",full_page=True)
    with page.expect_download() as d: page.locator("#mask-export").tap()
    mask=Path(tmp)/"mask.png";d.value.save_as(mask)
    print("export",Image.open(mask).size,Image.open(mask).getextrema())
    assert Image.open(mask).getextrema()==(0,255)
    browser.close();server.shutdown()

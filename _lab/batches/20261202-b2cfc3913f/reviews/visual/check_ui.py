"""Replay frozen projects in Chromium and record observations through the public UI."""
import argparse
import io
import json
import math
import shutil
import subprocess
import tarfile
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import fitz
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
PROJECTS = {"P09": "pennant-vector--b2cf--p09", "P10": "veneer-pairs--b2cf--p10", "P11": "two-torn-shores--b2cf--p11", "P12": "sundown-porters--b2cf--p12"}
parser = argparse.ArgumentParser()
parser.add_argument("project", choices=PROJECTS)
parser.add_argument("ref")
parser.add_argument("--out", type=Path, required=True)
parser.add_argument("--final", action="store_true")
args = parser.parse_args()
args.out.mkdir(parents=True, exist_ok=True)
data = {"commit": subprocess.check_output(["git", "rev-parse", args.ref], cwd=ROOT, text=True).strip()}
errors = []

def snap(page, name):
    page.screenshot(path=args.out / (name + ".png"), animations="disabled")

def read(page, id):
    return page.locator("#" + id).inner_text()

def click(page, id):
    page.locator("#" + id).click()

def upload(page, payload, message_id, text):
    page.locator("#file").set_input_files({"name": "review.json", "mimeType": "application/json",
                                         "buffer": json.dumps(payload, ensure_ascii=False).encode()})
    page.wait_for_function("([k,v])=>document.getElementById(k).textContent.includes(v)", arg=[message_id, text])

def download(page, button, destination):
    with page.expect_download() as received:
        click(page, button)
    received.value.save_as(destination)
    return destination

def rally(browser, context, page, project, temp):
    def move(ax, ay):
        page.get_by_role("button", name=f"加速度 {ax},{ay}", exact=True).click()
        click(page, "drive")

    click(page, "guide")
    assert "先过终点" in read(page, "rules")
    page.keyboard.press("Escape")
    # Reach the hairpin on a run that takes one additional turn.
    page.locator("#courses button").nth(2).click()
    move(0, 0)
    actions = json.loads((project / "demo/hook.json").read_text())["actions"]
    for index, (x,y) in enumerate(actions):
        move(x, y)
        if index == 4:
            data["hairpin_two_gates"] = read(page, "message")
            data["velocity_at_two_gates"] = read(page, "velocity")
            data["disabled_after_two_gates"] = page.locator("#pad button:disabled").count()
    assert read(page,"clock") == "15" and read(page,"pb") == "15"
    data["played_finish"] = [read(page, name) for name in ("clock","velocity","pb","saved")]
    click(page, "watch")
    click(page, "drive")
    click(page, "drive")
    click(page, "restart")
    assert "1/15" in read(page, "condition")
    click(page, "watch")
    run = json.loads(download(page, "export", temp / "own-run.json").read_text())
    assert run["actions"] == [[0,0], *actions]
    click(page, "restart")
    move(0, 1)
    page.reload()
    assert read(page, "clock") == "01"
    # Restore malformed and out-of-order records while an active run exists.
    upload(page, {**run, "actions": [*run["actions"], [0,0]]}, "message", "读入失败")
    assert read(page, "clock") == "01"
    data["rejected_trailing_action"] = read(page, "message")
    data["before_guest"] = [read(page,name) for name in ("clock","pb","saved")]
    if page.locator("#restore").count():
        from review_rally_fix import review
        data.update(review(browser,page,project,temp,args.out))
        return
    page.locator("#file").set_input_files(project / "demo/hook.json")
    page.wait_for_function("document.querySelector('#message').textContent.includes('读入')")
    data["after_guest"] = [read(page,name) for name in ("clock","pb","saved","condition")]
    page.reload()
    data["after_reload"] = [read(page,name) for name in ("clock","pb","saved","condition")]
    snap(page, "guest")
    # A brand-new origin and a phone user who never played this course.
    phone = browser.new_context(viewport={"width":360,"height":740}, has_touch=True,is_mobile=True)
    mobile=phone.new_page()
    mobile.goto(page.url)
    data["phone_before_demo"] = read(mobile, "saved")
    mobile.locator("#file").set_input_files(project / "demo/larch.json")
    mobile.wait_for_function("document.querySelector('#message').textContent.includes('读入')")
    data["phone_after_demo"]=[read(mobile,k) for k in ("pb","saved","condition")]
    mobile.locator("#courses button").nth(2).tap()
    mobile.locator("#hint").tap()
    data["phone_hint"]=read(mobile,"message")
    data["phone_width"] = mobile.evaluate("[innerWidth,document.documentElement.scrollWidth]")
    # Crash preview must end at actual impact, rather than an unreachable grid endpoint.
    page.locator("#courses button").first.click()
    move(-1,0)
    page.get_by_role("button",name="加速度 -1,0",exact=True).click()
    before=read(page,"readout")
    click(page,"drive")
    data["collision"]=[before,read(page,"readout"),read(page,"condition")]
    assert "撞壁" in before and "(-0.5, 8)" in read(page,"readout")
    phone.close()

def veneer(browser, context, page, project, temp):
    click(page, "rename")
    page.locator("#newname").fill("折线实测")
    click(page,"apply")
    page.locator("#parts").select_option("F07")
    page.locator('[data-wood=cherry]').click()
    page.locator("#grain").fill("78")
    click(page, "mirror")
    assert read(page,"degrees") == "102°"
    click(page, "calTab")
    for k,v in (("inlayT","1.2"),("kerf",".26"),("angle","12.50"),("observation",".035")):
        page.locator("#"+k).fill(v); page.locator("#"+k).press("Tab")
    page.locator("#plane").select_option("normal")
    page.locator("#observation").fill(".035"); page.locator("#observation").press("Tab")
    gap=.26/math.cos(math.radians(12.5))-1.2*math.tan(math.radians(12.5))
    assert read(page,"gap")==f"{gap:+.3f} mm"
    project_data=json.loads(download(page,"save",temp/"own.veneer.json").read_text())
    assert project_data["back"] and project_data["regions"][6]["grain"]==78
    upload(page,{**project_data,"regions":project_data["regions"]*2},"status","打开失败")
    assert read(page,"title")=="折线实测" and read(page,"degrees")=="102°"
    page.reload()
    page.locator("#parts").select_option("F07")
    assert read(page,"degrees")=="102°" and read(page,"title")=="折线实测"
    upload(page,project_data,"status","已打开")
    click(page,"calTab")
    data["initial_coupon"] = read(page,"fitdetails")
    page.locator("#angle").fill("12");page.locator("#angle").press("Tab")
    data["after_angle_change"] = [page.locator("#observation").input_value(),read(page,"fitdetails")]
    click(page,"output")
    sheet=download(page,"exportHtml",temp/"sheet.html")
    preview=context.new_page()
    preview.set_content(sheet.read_text(), wait_until="load")
    assert preview.locator("section").count()==4
    same=preview.locator("section").nth(0).locator("[data-edge] polygon").evaluate_all("ps=>ps.map(p=>p.getAttribute('points'))")==preview.locator("section").nth(1).locator("[data-edge] polygon").evaluate_all("ps=>ps.map(p=>p.getAttribute('points'))")
    assert same
    pdf=fitz.open(stream=preview.pdf(path=args.out/"print.pdf", prefer_css_page_size=True),filetype="pdf")
    lengths=[abs(i[1].x-i[2].x)*25.4/72 for path in pdf[0].get_drawings() for i in path["items"] if i[0]=="l" and abs(i[1].y-i[2].y)<.01]
    data["print"]={"pages":len(pdf),"size_pt":list(pdf[0].rect),"shared_edges":preview.locator("section").nth(0).locator("[data-edge]").count(),"ruler_mm":min(lengths,key=lambda x:abs(x-50))}
    assert len(pdf)==4 and abs(data["print"]["ruler_mm"]-50)<.04
    pdf.close()
    preview.close()
    page.locator('dialog .close').click()
    # Nominal rectangles have 0.20 mm clear wood between them. A horizontal
    # 0.40 mm kerf consumes 0.20 mm on both sides at zero tilt.
    def rect(id,x):
        return {"id":id,"name":"测试片"+id,"wood":"maple","grain":0,"points":[[x,20],[x+12,20],[x+12,35],[x,35]]}
    narrow={**project_data,"back":False,"name":"双矩形余料试验","regions":[rect("F01",12),rect("F02",24.2)],
            "cal":{**project_data["cal"],"angle":0,"plane":"horizontal","kerf":.4,"observation":None}}
    upload(page,narrow,"status","已打开")
    data["kerf_collision"] = {"nominal_web_mm":.20,"kerf_mm":.40,"final_web_mm":round(.2-.4,2),"board_audit":read(page,"audit")}
    click(page,"output")
    data["kerf_collision"]["export_dialog"]=page.locator("#dialogBody").inner_text()
    snap(page,"adjacent")
    page.locator("dialog .close").click()
    wide={**narrow,"regions":[rect("F01",12),rect("F02",26)]}
    upload(page,wide,"status","已打开")
    data["wide_web_control"]=read(page,"audit")
    phone=browser.new_context(viewport={"width":360,"height":740},is_mobile=True,has_touch=True)
    m=phone.new_page();m.goto(page.url)
    m.locator("#parts").select_option("F03");m.locator("#rotate").tap()
    data["phone"]=[read(m,"degrees"),m.evaluate("[innerWidth, document.documentElement.scrollWidth]")]
    click(m,"blank");click(m,"apply");click(m,"draw")
    for p in [(10,10),(45,10),(30,30)]:
        x,y=m.locator("#stage").evaluate("(el,[x,y])=>{let p=new DOMPoint(x,y).matrixTransform(el.getScreenCTM());return[p.x,p.y]}",p)
        m.touchscreen.tap(x,y)
    click(m,"finish")
    assert read(m,"partcode")=="F01"
    data["phone"].append(read(m,"boardcaption"))
    phone.close()

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

with tempfile.TemporaryDirectory() as td:
    temp=Path(td)
    project=temp/PROJECTS[args.project]
    project.mkdir()
    archive=subprocess.check_output(["git","archive",args.ref+":"+PROJECTS[args.project]],cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(archive)) as tree:
        tree.extractall(project,filter="data")
    with ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(project))) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
            data["browser"]=browser.version
            context=browser.new_context(viewport={"width":1360,"height":900},accept_downloads=True)
            page=context.new_page()
            page.on("pageerror",lambda ex: errors.append(str(ex)))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            if args.final and args.project=="P10":
                from final_veneer import review
                data.update(review(browser,context,page,project,temp,args.out))
            elif args.project=="P11":
                from review_shores import review
                data.update(review(browser,context,page,project,temp,args.out))
            elif args.project=="P12":
                from review_porters import review
                data.update(review(browser,context,page,project,temp,args.out))
            else:
                (rally if args.project=="P09" else veneer)(browser,context,page,project,temp)
            if args.final and args.project=="P09":
                from verify_rally_layout import review as check_layout
                data.update(check_layout(browser,page,args.out))
            if args.final and args.project in ("P11","P12"):
                if args.project=="P11":
                    from final_shores import review as additional
                else:
                    from final_porters import review as additional
                data.update(additional(browser,context,page,project,temp,args.out))
            browser.close()
        server.shutdown()
data["page_errors"]=errors
assert not errors,errors
(args.out/"observations.json").write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n")
print(json.dumps(data,ensure_ascii=False,indent=2))

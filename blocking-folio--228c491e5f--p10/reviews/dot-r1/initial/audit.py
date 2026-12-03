"""Exercise same-origin drafts using the public controls and downloaded project files."""
import argparse
import json
import shutil
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument("project", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
out = args.output.resolve()
out.mkdir(exist_ok=True, parents=True)
class Assets(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Assets, directory=str(args.project.resolve())))
Thread(target=server.serve_forever, daemon=True).start()
origin = "http://127.0.0.1:" + str(server.server_port)
observed = {"baseline": "dc7b5d3aa60ad5e4c31f105674fb32fa4ceb7ad2", "origin": origin, "events": []}

def state(page, event):
    rows = page.locator("#cueList .cue").all_inner_texts()
    item = {"event": event, "status": page.locator("#status").inner_text(), "cues": rows}
    observed["events"].append(item)
    return item

def put(page, actor, mark, cue, wait=True):
    page.locator(f'#cueList [data-i="{actor}"][data-j="{mark}"]').click()
    page.locator("#cue").fill(cue)
    page.locator("#apply").click()
    if wait:
        expect(page.locator("#status")).to_contain_text("已存本机")

def save(page, filename):
    with page.expect_download() as download:
        page.locator("#save").click()
    download.value.save_as(out / filename)
    return json.loads((out / filename).read_text())

def reopen(page, file):
    with page.expect_file_chooser() as chooser:
        page.locator("#open").click()
    chooser.value.set_files(file)
    expect(page.locator("#status")).to_contain_text("已存本机")

first = "A排练定稿：铃响后守灯人先走。"
second = "B排练定稿：旅客听到第二声再移步。"
def start(ctx):
    p = ctx.new_page()
    p.goto(origin)
    expect(p.locator("#sceneTitle")).to_have_text("候船室")
    return p

try:
  with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
    observed["chromium"] = browser.version
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True)
    a = start(ctx)
    reopen(a, args.project / "examples/last-ferry.json")
    b = start(ctx)
    expect(b.locator("#status")).to_contain_text("已恢复本机草稿")
    put(a, 0, 1, first)
    state(a, "A edits first actor and sees saved")
    a.screenshot(path=out/"A-saved.png")
    put(b, 1, 1, second)
    state(b, "B edits second actor and sees saved")
    b.screenshot(path=out/"B-saved.png")
    state(a, "A still open after B wrote")
    save(a, "A-local.json")
    save(b, "B-local.json")
    a.close()
    b.close()
    resumed = start(ctx)
    expect(resumed.locator("#status")).to_contain_text("已恢复本机草稿")
    state(resumed, "Close both edited tabs and reopen from original URL")
    resumed.screenshot(path=out/"recovery.png")
    recovered = save(resumed, "recovered.json")
    actors = recovered["scenes"][0]["actors"]
    observed["two_tab_result"] = {
      "A_survived": actors[0]["marks"][1]["cue"] == first,
      "B_survived": actors[1]["marks"][1]["cue"] == second,
    }
    print(json.dumps(observed["two_tab_result"]), flush=True)
    (out/"audit.json").write_text(json.dumps(observed, indent=2, ensure_ascii=False))
    reopen(resumed, out/"A-local.json")
    expect(resumed.locator("#cueList")).to_contain_text(first)
    assert save(resumed, "A-roundtrip.json") == json.loads((out/"A-local.json").read_text())
    ctx.close()

    ctx = browser.new_context(viewport={"width":360,"height":740}, is_mobile=True, has_touch=True)
    mob = start(ctx)
    mob.locator(".warning").tap()
    svg = mob.locator("#board")
    svg.scroll_into_view_if_needed()
    # Actor body's ground point is the first circle, the name label is displaced.
    foot=svg.locator('[data-actor="0"] circle').first.bounding_box()
    pos=[round(foot["x"]+foot["width"]/2),round(foot["y"]+foot["height"]/2)]
    observations = []
    for name in ("守灯人", "旅客"):
        mob.touchscreen.tap(*pos)
        expect(mob.locator("#pickDialog")).to_be_visible()
        expect(mob.locator("#dialog")).not_to_be_visible()
        choices=mob.locator("#choices button")
        expect(choices).to_have_count(2)
        labels=choices.all_inner_texts()
        mob.screenshot(path=out/"mobile-picker.png")
        choices.filter(has_text=name).tap()
        expect(mob.locator("#fields")).to_contain_text(name)
        expect(mob.locator("#markTime")).to_have_value("4")
        observations.append({"name":name,"choices":labels,"point_px":pos})
        if name=="守灯人":mob.locator("#cancel").tap()
        else:
            mob.locator("#cue").fill("第二声再让半步。")
            mob.locator("#apply").tap()
            expect(mob.locator("#status")).to_contain_text("已存本机")
    draft=save(mob,"mobile-edited.json")
    mob.reload()
    expect(mob.locator("#status")).to_contain_text("已恢复本机草稿")
    assert save(mob,"mobile-reloaded.json")==draft
    observed["mobile"]={"selections":observations,"saved_reload_matches":True}
    ctx.close()

    # Seed a genuine legacy format, using its documented storage key.
    ctx = browser.new_context()
    tab = start(ctx)
    legacy=json.loads((out/"mobile-edited.json").read_text())
    legacy["title"]="旧排练本回迁"
    tab.evaluate("value=>localStorage.setItem('blocking-folio-draft-v1',value)", json.dumps(legacy,ensure_ascii=False))
    tab.reload()
    expect(tab.locator("#showName")).to_contain_text(legacy["title"])
    assert tab.evaluate("localStorage.getItem('blocking-folio-draft-v1')") is None
    assert save(tab,"legacy-migrated.json")==legacy
    for i in range(3):
        put(tab,0,1,"快改 "+str(i),wait=False)
    expect(tab.locator("#status")).to_contain_text("已存本机")
    tab.reload()
    expect(tab.locator("#cueList")).to_contain_text("快改 2")
    observed["legacy_and_quick_edits"]={"migrated_equal":True,"latest":state(tab,"Three successive edits then reload")["cues"]}
    ctx.close()
    browser.close()
finally:
    server.shutdown()
    server.server_close()
    (out/"audit.json").write_text(json.dumps(observed, indent=2, ensure_ascii=False)+"\n")

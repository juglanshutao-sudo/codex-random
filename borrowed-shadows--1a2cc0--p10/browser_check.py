"""Exercise the normal theatre, write actual screenshots and a downloaded still."""
import argparse
import json
from pathlib import Path
from PIL import Image
from playwright.sync_api import expect, sync_playwright
from optical_proof import serve

def wait_draw(page):
    page.evaluate("new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(ok)))")
def plane(page):
    wait_draw(page)
    return page.locator("#screen").evaluate("c=>c.toDataURL()")
def touch_drag(page,locator,dx,dy):
    box=locator.bounding_box()
    x=box["x"]+box["width"]*.55
    y=box["y"]+box["height"]*.46
    cdp=page.context.new_cdp_session(page)
    for kind,points in [("touchStart",[{"x":x,"y":y}]),("touchMove",[{"x":x+dx,"y":y+dy}]),("touchEnd",[])]:
        cdp.send("Input.dispatchTouchEvent",{"type":kind,"touchPoints":points})
    cdp.detach()
def main(root):
    server=serve()
    url=f"http://127.0.0.1:{server.server_port}/index.html"
    root.mkdir(exist_ok=True,parents=True)
    errors=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
        pg=browser.new_page(viewport={"width":1280,"height":850},device_scale_factor=1)
        pg.on("pageerror",lambda err:errors.append(str(err)))
        pg.goto(url)
        assert pg.locator("#sceneTitle").inner_text()=="开门"
        opening=plane(pg)
        pg.locator("#lamp0").focus();pg.keyboard.press("ArrowRight")
        assert pg.locator("#lamp0").input_value()=="-47" and plane(pg)!=opening
        pg.locator("#acts button").nth(1).click()
        second=plane(pg)
        pg.locator("#lamp1").focus();pg.keyboard.press("End")
        assert pg.locator("#lamp1").input_value()=="120" and plane(pg)!=second
        pg.keyboard.press("Home");assert pg.locator("#lamp1").input_value()=="-120"
        pg.locator("#reset").click();assert plane(pg)==second
        pg.locator("#lamp0").focus();pg.keyboard.press("ArrowLeft")
        pg.screenshot(path=root/"v1-desktop.png")
        pg.get_by_role("button",name="景片",exact=True).click()
        pg.locator("#layerChoices button").nth(1).click()
        canvas=pg.locator("#screen")
        box=canvas.bounding_box();x=box["x"]+box["width"]*.65;y=box["y"]+box["height"]*.5
        pg.mouse.move(x,y);pg.mouse.down();pg.mouse.move(x+20,y-9,steps=3);pg.mouse.up()
        assert int(pg.locator("#paper0").input_value())>0 and int(pg.locator("#paper1").input_value())<0
        before=plane(pg);canvas.focus();pg.keyboard.press("Shift+ArrowLeft")
        after=plane(pg);assert before!=after
        pg.get_by_role("button",name="取色",exact=True).click()
        canvas.click(position={"x":int(box["width"]*.49),"y":int(box["height"]*.42)})
        assert "sRGB" in pg.locator("#probeResult").inner_text()
        pg.locator("#capture").click()
        expect(pg.locator("#count")).to_have_text("1")
        pg.reload()
        expect(pg.locator("#count")).to_have_text("1")
        pg.locator("#album").click()
        with pg.expect_download() as dl:pg.get_by_role("button",name="下载 PNG",exact=True).click()
        dest=root/"example-act2.png";dl.value.save_as(dest)
        assert Image.open(dest).size==(880,556)
        pg.get_by_role("button",name="回到此幕").click()
        assert pg.locator("#sceneTitle").inner_text()=="递票" and plane(pg)==after
        pg.locator("#acts button").nth(2).click()
        assert plane(pg)!=after
        pg.locator("#help").click();assert pg.locator("#box").evaluate("d=>d.open")
        pg.keyboard.press("Escape")
        pg.locator("#album").click();pg.get_by_role("button",name="移除").click()
        expect(pg.locator("#count")).to_have_text("0")
        expect(pg.get_by_text("留影夹还是空的",exact=False)).to_be_visible()
        mob=browser.new_page(viewport={"width":390,"height":820},is_mobile=True,has_touch=True,device_scale_factor=1,reduced_motion="reduce")
        mob.on("pageerror",lambda err:errors.append(str(err)))
        mob.goto(url)
        mob.locator("#acts button").nth(2).tap()
        mob.get_by_role("button",name="景片",exact=True).tap()
        mob.locator("#layerChoices button").nth(1).tap()
        prev=plane(mob)
        touch_drag(mob,mob.locator("#screen"),-14,9)
        assert plane(mob)!=prev and int(mob.locator("#paper0").input_value())<0
        mob.get_by_role("button",name="取色",exact=True).tap()
        mob.locator("#probePanel").wait_for(state="visible",timeout=3000)
        mob.locator("#screen").tap(position={"x":248,"y":107})
        wait_draw(mob);assert "红灯 被挡" in mob.locator("#probeResult").inner_text()
        print("Touch probe:",mob.locator("#probeResult").inner_text().replace("\n"," | "))
        mob.evaluate("scrollTo(0,0)");mob.screenshot(path=root/"v1-mobile.png",full_page=True)
        for width in [320,375,690,768,850,1024]:
            mob.set_viewport_size({"width":width,"height":740})
            assert mob.evaluate("document.documentElement.scrollWidth===innerWidth"),width
        # A denied/quota-bound store must keep the memory count and current PNG available.
        pg.keyboard.press("Escape")
        pg.evaluate("() => { IDBDatabase.prototype.transaction=function(){throw new DOMException('quota','QuotaExceededError')} }")
        pg.locator("#capture").click()
        expect(pg.locator("#notice")).to_contain_text("未允许")
        expect(pg.locator("#count")).to_have_text("0")
        assert not errors,errors
        browser.close()
    server.shutdown()
    print("PASS  Three scenes; lamp limits and reset; desk and stage keyboard; mouse and touch scene dragging; pixel probe; saved album reopened after reload; identical restored pixels; downloaded 880×556 PNG; empty and unavailable storage; six additional widths; no page errors.")
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--out",type=Path,required=True);main(ap.parse_args().out)

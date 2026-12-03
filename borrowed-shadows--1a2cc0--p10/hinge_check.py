"""Exercise the moving cut and record three unlabelled poses from the actual stage."""
import argparse
import base64
import io
from pathlib import Path
from PIL import Image
from playwright.sync_api import expect, sync_playwright
from optical_proof import serve
from browser_check import plane, wait_draw

def main(out):
    out.mkdir(parents=True,exist_ok=True)
    server=serve()
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
        pg=browser.new_page(viewport={"width":1280,"height":920})
        pg.goto(f"http://127.0.0.1:{server.server_port}")
        dial=pg.locator("#angle")
        expect(dial).to_have_value("54")
        images=[]
        for key,angle in [("Home","0"),("End","72")]:
            dial.focus();pg.keyboard.press(key);expect(dial).to_have_value(angle)
            wait_draw(pg)
            images.append(Image.open(io.BytesIO(pg.locator("#screen").screenshot())).convert("RGB"))
        # Capture the intermediate switchback with exactly twelve native key presses.
        for _ in range(12):pg.keyboard.press("ArrowLeft")
        expect(dial).to_have_value("60")
        wait_draw(pg)
        images.insert(1,Image.open(io.BytesIO(pg.locator("#screen").screenshot())).convert("RGB"))
        assert images[0].tobytes()!=images[1].tobytes()!=images[2].tobytes()
        # The monochromatic and colour fringes are both genuine coverage, shown unretouched.
        sheet=Image.new("RGB",(660,3*323),"white")
        for i,im in enumerate(images):sheet.paste(im.resize((660,323),Image.Resampling.LANCZOS),(0,323*i))
        sheet.save(out/"v3-action.png")
        pg.screenshot(path=out/"v3-desktop.png")
        target=plane(pg)
        pg.locator("#capture").click();expect(pg.locator("#count")).to_have_text("1")
        pg.reload();expect(dial).to_have_value("54")
        pg.locator("#album").click();pg.get_by_role("button",name="回到此幕").click()
        expect(dial).to_have_value("60");assert plane(pg)==target
        pg.locator("#album").click()
        with pg.expect_download() as dl:pg.get_by_role("button",name="下载 PNG",exact=True).click()
        path=out/"v3-still.png";dl.value.save_as(path);shot=Image.open(path)
        # Strip PNG metadata outside the screen and compare all raw colour bytes.
        original=Image.open(io.BytesIO(base64.b64decode(target.split(",",1)[1]))).convert("RGBA")
        assert shot.convert("RGBA").crop((0,0,880,430)).tobytes()==original.tobytes()
        pg.keyboard.press("Escape")
        pg.locator("#acts button").nth(1).click();expect(pg.locator("#hinge")).to_be_hidden()
        pg.locator("#acts button").nth(0).click();expect(dial).to_have_value("60")
        pg.locator("#reset").click();expect(dial).to_have_value("54")
        mob=browser.new_page(viewport={"width":375,"height":667},has_touch=True,is_mobile=True)
        mob.goto(f"http://127.0.0.1:{server.server_port}");md=mob.locator("#angle");old=plane(mob)
        box=md.bounding_box();md.tap(position={"x":int(box["width"]*.27),"y":int(box["height"]/2)})
        n=md.input_value();assert n!="54" and plane(mob)!=old
        mob.evaluate("scrollTo(0,0)");mob.screenshot(path=out/"v3-mobile.png",full_page=True)
        legacy=browser.new_context()
        legacy.add_init_script("""localStorage.setItem('borrowed-shadows.album.v1', JSON.stringify([{
          id:'old-pose',act:0,rig:{lamps:[-48,0,46],shifts:[[0,0],[0,0],[0,0]]}
        }]))""")
        previous=legacy.new_page();previous.goto(f"http://127.0.0.1:{server.server_port}")
        expected=previous.evaluate("""() => {
          const c=document.createElement('canvas');Screen.make(c).paint(Scenery[0].layers,[-48,0,46],[]);
          return c.toDataURL();
        }""")
        previous.locator("#album").click();previous.get_by_role("button",name="回到此幕").click()
        expect(previous.locator("#angleValue")).to_have_text("旧版分镜")
        assert plane(previous)==expected
        print("Legacy V1 contact sheet restored the original cut, all 378400 pixels identical.")
        print("Three door poses 0°, 60°, 72° have distinct projected frames. Angle 60° persisted through scene changes and album reload. All 378400 restored and exported stage pixels matched. Reset 54°. Real 375×667 touch input changed opening to",n+"°.")
        browser.close()
    server.shutdown()
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--out",required=True,type=Path);main(ap.parse_args().out)

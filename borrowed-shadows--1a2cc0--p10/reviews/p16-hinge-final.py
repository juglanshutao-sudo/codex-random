"""Compare a real old saved frame with its imported pixels; probe the physical stage."""
import json
import runpy
import shutil
import tempfile
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread

import numpy as np
from PIL import Image
from playwright.sync_api import expect,sync_playwright

OUT=Path(__file__).resolve().parent
site=runpy.run_path(str(OUT/"p16-album-final.py"))["site"]
pixels=runpy.run_path(str(OUT/"p16-probe.py"))["canvas_image"]


def check():
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp)
        site(base/"old","4e7e4608")
        site(base/"new","48a2d0ec")
        with ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(base))) as server,sync_playwright() as p:
            Thread(target=server.serve_forever,daemon=True).start()
            browser=p.chromium.launch(executable_path=shutil.which("chromium"))
            context=browser.new_context(viewport={"width":1160,"height":810},accept_downloads=True)
            page=context.new_page()
            host=f"http://127.0.0.1:{server.server_port}"
            page.goto(host+"/old/")
            page.locator("#lamp0").focus();page.keyboard.press("Home")
            old=pixels(page)
            page.locator("#capture").click();expect(page.locator("#count")).to_have_text("1")
            page.goto(host+"/new/")
            expect(page.locator("#count")).to_have_text("1")
            page.locator("#album").click()
            page.get_by_role("button",name="回到此幕").click()
            assert page.locator("#angleValue").inner_text()=="旧版分镜" and pixels(page).tobytes()==old.tobytes()
            page.locator("#reset").click()
            page.locator("#angle").focus();page.keyboard.press("Home")
            a=np.array(pixels(page))
            page.locator("#angle").focus();page.keyboard.press("End")
            b=np.array(pixels(page))
            for i in range(2):
                page.locator("#acts button").nth(i+1).click()
                assert not page.locator("#hinge").is_visible()
                page.locator("[data-mode=paper]").click()
                page.locator("#screen").focus();prev=pixels(page)
                page.keyboard.press("Shift+ArrowRight")
                assert prev.tobytes()!=pixels(page).tobytes()
            page.locator("#acts button").nth(0).click()
            assert page.locator("#angle").input_value()=="72" and np.array_equal(np.array(pixels(page)),b)
            # Seek a flat pixel that acquires the no-red, green+blue light mixture when the door moves.
            paper=np.array([241,228,227]); cyan=np.array([108,219,221])
            hits=np.argwhere(np.all(a==paper,axis=2) & np.all(b==cyan,axis=2))
            y,x=next((int(y),int(x)) for y,x in hits if np.all(a[y-3:y+4,x-3:x+4]==paper) and np.all(b[y-3:y+4,x-3:x+4]==cyan))
            page.locator("[data-mode=probe]").click()
            canvas=page.locator("#screen")
            box=canvas.bounding_box()
            canvas.click(position={"x":x*box["width"]/880,"y":y*box["height"]/430})
            expect(page.locator("#probeResult")).to_contain_text("108 / 219 / 221")
            assert "红灯 被挡" in page.locator("#probeResult").inner_text()
            sample=[int(page.locator("#probe"+str(i)).input_value()) for i in range(2)]
            page.locator("#angle").focus();page.keyboard.press("Home")
            expect(page.locator("#probeResult")).to_contain_text("241 / 228 / 227")
            page.keyboard.press("End")
            page.locator("#capture").click();expect(page.locator("#notice")).to_contain_text("已留住")
            page.reload();page.locator("#album").click()
            row=page.locator(".shot").first
            with page.expect_download() as event: row.get_by_role("button",name="下载 PNG",exact=True).click()
            dest=Path(tmp)/"frame.png";event.value.save_as(dest)
            png=Image.open(dest).convert("RGB")
            assert np.array_equal(np.array(png)[:430],b)
            row.get_by_role("button",name="回到此幕").click()
            assert page.locator("#angle").input_value()=="72" and np.array_equal(np.array(pixels(page)),b)
            browser.close();server.shutdown()
            return dict(legacy_pixels_preserved=old.width*old.height,changed_pose_pixels=int(np.any(a!=b,axis=2).sum()),
                        probe_xy=sample,zero_degree=paper.tolist(),seventy_two_degrees=cyan.tolist(),red_obscured=True,
                        other_acts_moved=True,retained_angle=72,export_dimensions=png.size,saved_pixels_checked=880*430)


if __name__=="__main__":
    print(json.dumps(check(),ensure_ascii=False,indent=2))

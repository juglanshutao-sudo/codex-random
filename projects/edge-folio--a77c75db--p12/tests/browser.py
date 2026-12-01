"""Run the workbench in local Chromium, verify downloaded products and rasterized PDF."""
import base64
import io
import shutil
import json
import os
import sys
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from PIL import Image, ImageDraw, ImageChops
from playwright.sync_api import sync_playwright
import fitz

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
from read_print import reconstruct


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def fixture(side):
    image = Image.new("RGB", (992,80))
    draw = ImageDraw.Draw(image)
    for y in range(80):
        for x in range(0,992,16):
            k = 1 if side=="front" else 3
            draw.line((x,y,x+15,y),fill=((x//16*7+60*k)%251,(y//10*27+30*k)%155+y%10*8,(x//16*5+y//10*23+18*k)%175+y%10*7))
    return image


def save_file(page, button, path):
    with page.expect_download() as d:
        page.locator("#"+button).click()
    d.value.save_as(path)


def choose_file(page, button, path):
    with page.expect_file_chooser() as dialog:
        page.locator("#"+button).click()
    dialog.value.set_files(path)


def check_register(page, proof, leaf, count):
    """Compare both displayed strip pixels with an independent print-file reconstruction."""
    for side, selector in [("front","#bandA"),("back","#bandB")]:
        url=page.locator(selector).evaluate("c=>c.toDataURL()")
        img=Image.open(io.BytesIO(base64.b64decode(url.split(",")[1]))).convert("RGB")
        row=leaf if side=="front" else count-1-leaf
        band=proof[side].height//count
        expected=proof[side].crop((0,row*band,992,(row+1)*band))
        assert img.size==expected.size and ImageChops.difference(img,expected).getbbox() is None


def pdf_check(path, proof):
    checked, max_error = 0, 0
    with fitz.open(path) as pdf:
        assert len(pdf)==4
        for p, sheet in enumerate(pdf):
            box = sheet.rect
            assert abs(box.width*25.4/72 - 210)<.5
            assert abs(box.height*25.4/72 - 297)<.5
            # Rasterize the real print PDF, independent of its embedded PNG transforms.
            pix=sheet.get_pixmap(matrix=fitz.Matrix(4,4),alpha=False)
            pixels=Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
            for local in range(2):
                leaf = p*2+local
                for side in ["front","back"]:
                    for s in [152,456,744,888]:
                        for t in [2,6]:
                            # Physical PDF coordinates in CSS mm. A tiny half-pixel
                            # discrepancy in the page box is irrelevant at these samples.
                            row = leaf if side=="front" else 7-leaf
                            px=181-1.25+(t+.5)/8 if side=="front" else 29+1.25-(t+.5)/8
                            py=(18 if local==0 else 155)+(s+.5)/8
                            col=pixels.getpixel((round(px*72/25.4*4),round(py*72/25.4*4)))
                            expected=proof[side].getpixel((s,row*10+t))
                            error=max(abs(a-b) for a,b in zip(col,expected))
                            max_error=max(max_error,error)
                            checked+=1
    assert max_error<=16,(max_error,checked)
    return checked,max_error


def main():
    evidence=ROOT/"evidence"
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=ROOT))
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    url="http://127.0.0.1:"+str(server.server_port)
    result={}
    try:
        with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
            temp=Path(temp)
            browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),args=["--no-sandbox"])
            context=browser.new_context(viewport={"width":1400,"height":960},device_scale_factor=1)
            page=context.new_page()
            errors=[]
            page.on("pageerror",lambda err:errors.append(str(err)))
            page.goto(url)
            page.wait_for_function("document.getElementById('summary').textContent.includes('36')")
            page.locator("#leaf").select_option(index=12)
            page.screenshot(path=evidence/"desktop.png",full_page=True)
            if "--examples" in sys.argv:
                save_file(page,"save",ROOT/"examples"/"headland.edge.json")
                save_file(page,"export",ROOT/"examples"/"headland.print.html")
                sample=reconstruct((ROOT/"examples"/"headland.print.html").read_text())
                for name,img in sample.items():
                    img.save(ROOT/"examples"/(name+".png"), optimize=True)
            front=page.locator("#book").evaluate("c=>c.toDataURL()")
            page.get_by_role("button",name="反扇",exact=True).click()
            assert front!=page.locator("#book").evaluate("c=>c.toDataURL()")
            page.locator("#fan").focus();page.keyboard.press("Home")
            page.wait_for_function("document.getElementById('fanval').value==='0%'")
            assert "合拢" in page.locator("#plateName").inner_text()
            page.keyboard.press("End")
            page.locator("#fault").check();before=page.locator("#book").evaluate("c=>c.toDataURL()")
            page.locator("#slot").select_option(value="3")
            assert before!=page.locator("#book").evaluate("c=>c.toDataURL()")
            assert page.locator("#leaf").input_value()=="3"
            assert "装入第 5 叶 · 正扇第 5 带 / 反扇第 32 带" in page.locator("#register").inner_text()
            page.screenshot(path=evidence/"reverse.png",full_page=True)
            save_file(page,"save",temp/"demo.edge.json")
            save_file(page,"export",temp/"demo.print.html")
            demo_proof=reconstruct((temp/"demo.print.html").read_text())
            check_register(page,demo_proof,4,36)  # slot 4 holds leaf 5
            page.locator("#locate-second").click()
            check_register(page,demo_proof,3,36)  # slot 5 holds leaf 4
            page.locator("#leaf").select_option(index=12)
            check_register(page,demo_proof,12,36)  # still free to inspect unaffected leaves
            page.locator("#locate-first").click()
            assert page.locator("#leaf").input_value()=="3"
            choose_file(page,"verify",temp/"demo.print.html")
            page.wait_for_function("document.getElementById('status').textContent.includes('0 / 714240')")
            result["demo_roundtrip"]=page.locator("#status").inner_text()
            # Mobile reopens in a clean context, then operates the fan at a real touch viewport.
            mob=browser.new_context(viewport={"width":390,"height":844},is_mobile=True,has_touch=True,device_scale_factor=1)
            phone=mob.new_page();phone.goto(url);phone.wait_for_function("document.getElementById('summary').textContent")
            choose_file(phone,"open",temp/"demo.edge.json")
            phone.wait_for_function("document.getElementById('status').textContent.includes('重开')")
            assert phone.locator("#slot").input_value()=="3" and phone.locator("#leaf").input_value()=="3"
            assert phone.locator("[data-side=back]").get_attribute("aria-pressed")=="true" and phone.locator("#fault").is_checked()
            phone.locator("[data-side=front]").tap();phone.locator("#fan").tap(position={"x":95,"y":8})
            assert 0 < int(phone.locator("#fan").input_value()) < 100
            assert not phone.evaluate("document.documentElement.scrollWidth>innerWidth")
            phone.locator("#leaf").select_option(index=11)
            phone.locator("#locate-second").tap()
            assert phone.locator("#leaf").input_value()=="4"
            check_register(phone,demo_proof,3,36)
            assert "装入第 4 叶 · 正扇第 4 带 / 反扇第 33 带" in phone.locator("#register").inner_text()
            assert not phone.evaluate("document.documentElement.scrollWidth>innerWidth")
            phone.screenshot(path=evidence/"mobile.png",full_page=True)
            result["fault_register"]="both faces exact for slots 4, 5, and independent slot 13; mobile tap returns to swapped leaf"
            result["mobile"]={"viewport":"390x844","fan":phone.locator("#fan").input_value(),"overflow":False,"reopen":"pass"}
            # Paint asymmetric, native-size indexed fixtures on both sides.
            page.locator("#count").select_option(value="8");page.locator("#pitch").select_option(value="1.25")
            for side in ["front","back"]:
                fixture(side).save(temp/(side+".png"))
                choose_file(page,"upload-"+side,temp/(side+".png"))
                page.wait_for_function("(side)=>document.getElementById('name-'+side).textContent===side",arg=side)
            save_file(page,"export",temp/"indexed.print.html")
            choose_file(page,"verify",temp/"indexed.print.html")
            page.wait_for_function("document.getElementById('status').textContent.includes('0 / 158720')")
            raw=(temp/"indexed.print.html").read_text()
            proof=reconstruct(raw)
            for side in ["front","back"]:
                assert ImageChops.difference(proof[side],fixture(side)).getbbox() is None
            result["independent_readback"]={"tested_pixels":158720,"different_pixels":0,"bleed_px":6}
            # Print via Chromium's actual print pipeline, including CSS pagination.
            printed=context.new_page();printed.set_content(raw, wait_until="load")
            printed.pdf(path=temp/"printed.pdf",prefer_css_page_size=True,print_background=True)
            result["pdf_samples"],result["pdf_max_channel_error"]=pdf_check(temp/"printed.pdf",proof)
            if "--examples" in sys.argv:
                shutil.copyfile(temp/"printed.pdf",evidence/"indexed-8-leaves.pdf")
            # Move the ink without changing its image/x/y metadata. Confirm the
            # real physical layout changed, then reject the same file in both readers.
            normal=printed.locator('image[data-leaf="1"][data-side="front"]').bounding_box()
            shifted=raw.replace('<image data-leaf="1" data-side="front"', '<image transform="translate(8 0)" data-leaf="1" data-side="front"',1)
            shifted_page=context.new_page()
            shifted_page.set_content(shifted,wait_until="load")
            moved=shifted_page.locator('image[data-leaf="1"][data-side="front"]').bounding_box()
            delta=moved["x"]-normal["x"]
            assert abs(delta - 8*96/25.4)<.15,delta
            for kind, modified in {
                "translated strip":shifted,
                "print-only CSS":raw.replace("</style>",'@media print{.sheet svg{transform:translateX(8mm)}}</style>'),
                "trim mark":raw.replace('M28,18h-3','M20,18h-3',1),
            }.items():
                assert modified!=raw
                (temp/"moved.html").write_text(modified)
                choose_file(page,"verify",temp/"moved.html")
                page.wait_for_function("document.getElementById('status').textContent.includes('版式已更改')")
                assert page.locator("#status").get_attribute("data-error")=="true"
                try:
                    reconstruct(modified)
                except ValueError as exc:
                    assert "layout" in str(exc)
                else:
                    raise AssertionError(f"Python accepted {kind}")
            result["layout_tamper"]={"translated_mm":8,"observed_css_px":round(delta,3),"rejected":["strip transform","print-only CSS","crop mark"]}
            # A malformed second input must leave the current usable project untouched.
            bad=temp/"bad.json";bad.write_text('{"format":"edge-folio-project/99"}')
            choose_file(page,"open",bad)
            page.wait_for_function("document.getElementById('status').dataset.error==='true'")
            assert page.locator("#name-front").inner_text()=="front"
            wrong=temp/"bad.html";wrong.write_text(raw.replace('data-leaf="1"','data-leaf="2"',1))
            choose_file(page,"verify",wrong)
            page.wait_for_function("document.getElementById('status').textContent.includes('缺失')")
            # Valid but wrong image on a single leaf must be visible to the pixel check.
            import re
            imgs=re.findall('href="(data:image/png;base64,[^"]+)"',raw)
            wrong.write_text(raw.replace(imgs[0],imgs[2],1))
            choose_file(page,"verify",wrong)
            page.wait_for_function("document.getElementById('status').textContent.includes('像素有差异')")
            assert page.locator("#status").get_attribute("data-error")=="true"
            result["swapped_strips"]=page.locator("#status").inner_text()
            # A proof and a same-count but different pitch must not be compared.
            page.locator("#pitch").select_option(value="2.5")
            choose_file(page,"verify",temp/"indexed.print.html")
            page.wait_for_function("document.getElementById('status').textContent.includes('规格')")
            result["invalid_inputs"]="wrong version, duplicate leaf, different pitch rejected"
            # Double the physical target height. Contain must retain the whole input
            # and produce equal white mats at top and bottom.
            page.locator("#fit").select_option(value="contain")
            save_file(page,"export",temp/"matted.html")
            matte=reconstruct((temp/"matted.html").read_text())
            for side in ["front","back"]:
                assert matte[side].size==(992,160)
                assert matte[side].getpixel((0,0))==(255,255,255)
                assert matte[side].getpixel((0,159))==(255,255,255)
                assert ImageChops.difference(matte[side].crop((0,40,992,120)),fixture(side)).getbbox() is None
            save_file(page,"save",temp/"matted.json")
            choose_file(phone,"open",temp/"matted.json")
            phone.wait_for_function("document.getElementById('fit').value==='contain'")
            result["contain_reopen"]="all source pixels preserved, 40 px white mat on both sides, fit restored"
            page.locator("#count").select_option(value="96")
            assert "累计位移" in page.locator("#register").inner_text()
            result["browser"]=browser.version
            assert not errors,errors
            browser.close()
    finally:
        server.shutdown()
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()

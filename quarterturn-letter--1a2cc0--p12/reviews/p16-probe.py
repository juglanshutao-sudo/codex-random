"""Independent print check based on PDF content and stencil geometry only."""
import json
import shutil
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from pathlib import Path
import pymupdf
from playwright.sync_api import sync_playwright

OUT=Path(__file__).resolve().parent
ROOT=OUT.parent
MM=72/25.4


def read_print(path, sense):
    doc=pymupdf.open(path)
    assert len(doc)==2
    frames=[]
    for page in doc:
        frame,=[x["rect"] for x in page.get_drawings() if abs(x["rect"].width-140*MM)<0.5 and abs(x["rect"].height-140*MM)<0.5]
        frames.append(frame)
    assert max(abs(a-b) for a,b in zip(*frames))<.1
    holes=[x["rect"] for x in doc[1].get_drawings() if abs(x["rect"].width-16*MM)<.4 and abs(x["rect"].height-16*MM)<.4]
    assert len(holes)==9
    def center(r):
        return (round(((r.x0+r.x1)/2-frames[1].x0)/(20*MM)-1),
                round(((r.y0+r.y1)/2-frames[1].y0)/(20*MM)-1))
    aperture={center(h) for h in holes}
    texts=[]
    first_ink=[]
    visited=set()
    for _ in range(4):
        letters=[]
        for x,y in sorted(aperture,key=lambda p:(p[1],p[0])):
            cx,cy=frames[0].x0+(x+1)*20*MM,frames[0].y0+(y+1)*20*MM
            rect=pymupdf.Rect(cx-8*MM,cy-8*MM,cx+8*MM,cy+8*MM)
            letters.append(doc[0].get_textbox(rect).strip())
            if not texts:
                raster=doc[0].get_pixmap(clip=rect,colorspace=pymupdf.csGRAY)
                first_ink.append(sum(v<128 for v in raster.samples))
        texts.append("".join(letters))
        visited.update(aperture)
        aperture={(5-y,x) if sense==1 else (y,5-x) for x,y in aperture}
    return dict(pages=len(doc), page_mm=[round(v/MM,3) for v in (doc[0].rect.width,doc[0].rect.height)],
                side_mm=round(frames[0].width/MM,3), hole_mm=round(holes[0].width/MM,3),
                readings=texts, distinct_apertures=len(visited), first_turn_dark_pixels=first_ink)


def probe():
    texts=["舟","灯照着水","等你回信。","四向都可读"]
    with ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(ROOT))) as server, sync_playwright() as p:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=p.chromium.launch(executable_path=shutil.which("chromium"))
        page=browser.new_page(accept_downloads=True,viewport={"width":970,"height":740})
        page.goto(f"http://127.0.0.1:{server.server_port}/")
        page.locator("#title").fill("独立裁样 · 潮后")
        for i,s in enumerate(texts): page.locator("#verse"+str(i)).fill(s)
        page.locator("#direction").select_option("-1")
        page.locator("[data-mode=cut]").click()
        for index in (2,16,29):
            page.locator("#grid button").nth(index).focus()
            page.keyboard.press("Enter")
        page.locator("[data-mode=read]").click()
        seen=[]
        for _ in range(4):
            seen.append("".join(page.locator("#grid .open").all_text_contents()))
            page.locator("#next").click()
        assert seen==texts
        with page.expect_download() as downloaded: page.locator("#save").click()
        path=OUT/"p16-manuscript.json"
        downloaded.value.save_as(path)
        page.locator("#verse0").fill("替换")
        page.locator("#file").set_input_files(path)
        page.wait_for_function("document.querySelector('#verse0').value==='舟'")
        page.pdf(path=OUT/"p16-letter.pdf",prefer_css_page_size=True,print_background=True)
        physical=read_print(OUT/"p16-letter.pdf",-1)
        assert physical["readings"]==texts and physical["distinct_apertures"]==36
        page.locator("#verse0").fill("一\u200b二")
        invisible=dict(value=page.locator("#verse0").input_value(),
                       count=page.locator("#count0").inner_text(),allowed=page.locator("#print").is_enabled())
        if invisible["allowed"]:
            page.pdf(path=OUT/"p16-format-control.pdf",prefer_css_page_size=True,print_background=True)
            invisible.update(read_print(OUT/"p16-format-control.pdf",-1))
        browser.close()
        server.shutdown()
        return dict(read_screen=seen,print_reopened_json=physical,zero_width_space=invisible)


if __name__=="__main__":
    print(json.dumps(probe(),ensure_ascii=False,indent=2))

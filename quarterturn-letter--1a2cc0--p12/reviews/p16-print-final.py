"""Check physical apertures, drawn proof windows and coordinate strings for a new draft."""
import json
import runpy
import shutil
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread

import pymupdf
from playwright.sync_api import sync_playwright

OUT=Path(__file__).resolve().parent
ROOT=OUT.parent
parse_letter=runpy.run_path(str(OUT/"p16-probe.py"))["read_print"]


def inspect(letter,proof,direction,texts):
    # Normalize using the size and center of the actual cut square on page 2.
    with pymupdf.open(letter) as prod, pymupdf.open(proof) as doc:
        assert len(doc)==1 and len(prod)==2
        paths=[item["rect"] for item in prod[1].get_drawings()]
        frame,=[rect for rect in paths if 395<rect.width<399 and 395<rect.height<399]
        apertures=[rect for rect in paths if 44<rect.width<47 and 44<rect.height<47]
        def center(rect):
            return (rect.tl+rect.br)/2
        def coord(f,r):
            pt=center(r)
            return tuple(round((v-base)/f.width*7-1) for v,base in [(pt.x,f.x0),(pt.y,f.y0)])
        expected={coord(frame,h) for h in apertures}
        proof_page=doc[0]
        rects=[item["rect"] for item in proof_page.get_drawings() if abs(item["rect"].width-item["rect"].height)<0.05]
        outer=sorted([r for r in rects if 160<r.width<175],key=lambda r:(round(r.y0),r.x0))
        holes=[r for r in rects if 20<r.width<21.5]
        assert len(outer)==4 and len(holes)==36
        coverage=set()
        names=[]
        for i,panel in enumerate(outer):
            unit=panel.width/145
            inside=sorted([h for h in holes if panel.contains(center(h))], key=lambda h:(round(h.y0),h.x0))
            measured={(round(((center(h).x-panel.x0)/unit-22.5)/20),
                       round(((center(h).y-panel.y0)/unit-22.5)/20)) for h in inside}
            assert measured==expected
            sequence=" ".join(chr(65+y)+str(x+1) for x,y in sorted(measured,key=lambda xy:(xy[1],xy[0])))
            assert sequence in proof_page.get_text()
            # Large central letters and small index numerals have separate text origins.
            rows=[]
            for h in inside:
                glyphs=[]
                for block in proof_page.get_text("dict")["blocks"]:
                    for line in block.get("lines",[]):
                        for span in line["spans"]:
                            x,y=span["origin"]
                            if h.contains(pymupdf.Point(x,y)):
                                glyphs.append((span["size"],span["text"]))
                rows.append((min(glyphs)[1], "".join(s for z,s in glyphs if z>9)))
            assert [index for index,_ in rows]==list("123456789")
            assert "".join(text for _,text in rows)==texts[i]
            names.append(sequence)
            coverage.update(measured)
            expected={(5-y,x) if direction==1 else (y,5-x) for x,y in expected}
        assert len(coverage)==36
        return names


def test():
    texts=["雨停。","木窗还亮","我寄最后一封信","晨潮送来回声"]
    with ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(ROOT))) as server,sync_playwright() as p:
        Thread(target=server.serve_forever,daemon=True).start()
        browser=p.chromium.launch(executable_path=shutil.which("chromium"))
        page=browser.new_page(viewport={"width":412,"height":844})
        page.goto(f"http://127.0.0.1:{server.server_port}/")
        for i,s in enumerate(texts): page.locator(f"#verse{i}").fill(s)
        page.locator("#direction").select_option("-1")
        page.locator("[data-mode=cut]").click()
        for n in (2,13,35): page.locator("#grid button").nth(n).click()
        page.locator("[data-mode=proof]").click()
        assert page.locator("#proofcards .proofline").all_text_contents()==texts
        page.locator("[data-proof-turn='3']").focus()
        page.keyboard.press("Enter")
        assert "".join(page.locator("#grid .open").all_text_contents())==texts[3]
        page.locator("[data-mode=proof]").click()
        assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
        # Capture actual print-compositor documents after the UI selects each print mode.
        page.evaluate("window.print=()=>{document.body.dataset.invoked='yes'}")
        pf,letter=OUT/"p16-v3-proof.pdf",OUT/"p16-v3-letter.pdf"
        page.locator("#printproof").click()
        assert page.locator("body").get_attribute("data-invoked")=="yes"
        page.pdf(path=pf,prefer_css_page_size=True,print_background=True)
        page.locator("#print").click()
        page.pdf(path=letter,prefer_css_page_size=True,print_background=True)
        geom=parse_letter(letter,-1)
        assert geom["readings"]==texts
        names=inspect(letter,pf,-1,texts)
        page.locator("#verse0").fill("一\u200b二")
        page.locator("[data-mode=proof]").click()
        assert all(page.locator(s).is_disabled() for s in ("#svg","#print","#printproof"))
        browser.close()
        server.shutdown()
    return dict(proof_pages=1,physical=geom,addresses=names,invisible_blocks_all_outputs=True)


if __name__=="__main__":
    print(json.dumps(test(),ensure_ascii=False,indent=2))

"""Exercise packaged product bytes offline, inspect exported PDF and reconstruct all eight folds."""
import hashlib
from itertools import product
import itertools
import json
import os
from pathlib import Path
import shutil
import sys
from urllib.parse import urlsplit

import fitz
from PIL import Image,ImageDraw
from playwright.sync_api import expect,sync_playwright

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"src"))
from atlas import river,width

OUT=ROOT/"evidence"
VOICES=json.loads((ROOT/"src/voices.json").read_text())
TRUTH={r["state"]:r for r in json.loads((ROOT/"truth.json").read_text())}
STATES=list(map("".join,itertools.product("01",repeat=3)))
MM=72/25.4
POINTS=[["六码头","回声湾"],["榆板桥","柳影渡"],["白垩埠","晾网埠"]]


def test_browser():
    events=[]
    errors=[]
    requests=[]
    banks=[]
    origin="http://localhost"
    url=origin+"/index.html"
    served=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"),args=["--no-sandbox"])
        context=browser.new_context(viewport={"width":1366,"height":900},offline=True)
        def serve(route):
            target=urlsplit(route.request.url)
            assert target.netloc=="localhost"
            name=target.path.lstrip("/")
            assert name in {"index.html","readings.html","river-book.pdf"}
            served.append(name)
            mime="application/pdf" if name.endswith(".pdf") else "text/html; charset=utf-8"
            route.fulfill(status=200,content_type=mime,body=(ROOT/name).read_bytes())
        context.route("**/*",serve)
        page=context.new_page()
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.on("request",lambda q:requests.append(q.url.split(":")[0]))
        for state in STATES:
            for i in range(3):
                page.goto(url+"#"+state)
                button=page.locator(".gate").nth(i)
                before=page.locator(".gate strong").all_text_contents()
                button.click()
                bits=state[:i]+str(1-int(state[i]))+state[i+1:]
                expect(page.locator("#bits")).to_have_text(bits)
                names=page.locator(".gate strong").all_text_contents()
                assert names==[POINTS[j][int(b)] for j,b in enumerate(bits)]
                assert [j for j in range(3) if before[j]!=names[j]]==[i]
                assert page.locator("#route").inner_text()==TRUTH[bits]["route"]
                for j,b in enumerate(bits):
                    assert page.locator(f"#zone-{j}-{b}").is_visible()
                    assert not page.locator(f"#zone-{j}-{1-int(b)}").is_visible()
                events.append([state,i+1,bits,names])
        page.goto(url+"#000")
        expect(page.locator("#bits")).to_have_text("000")
        page.screenshot(path=str(OUT/"desktop-000.png"),animations="disabled",full_page=True)
        button=page.locator(".gate").nth(1)
        button.focus()
        page.keyboard.press("Space")
        expect(page.locator("#bits")).to_have_text("010")
        page.locator("summary").click()
        expect(page.locator("#voices")).to_contain_text("船底")
        page.screenshot(path=str(OUT/"desktop-010.png"),animations="disabled",full_page=True)
        page.reload()
        expect(page.locator("#bits")).to_have_text("010")
        page.goto(url+"#111")
        for i in range(3):
            for b in (0,1):
                pts=page.locator(f"#zone-{i}-{b} [data-route]").evaluate("(p)=>Array.from({length:241},(_,k)=>{let q=p.getPointAtLength(p.getTotalLength()*k/240);return [q.x,q.y]})")
                zones=[]
                for x,y in pts:
                    k="south" if y>river(x)+width(x) else "north" if y<river(x)-width(x) else "water"
                    if not zones or zones[-1]!=k:zones.append(k)
                assert zones==[["south"],["south","water","north"],["north"]][i],(i,b,zones)
                banks.append({"reach":i+1,"bit":b,"samples":len(pts),"bank_order":zones,"from":pts[0],"to":pts[-1]})
        page.goto(url+"#BAD")
        expect(page.locator("#bits")).to_have_text("000")
        page.get_by_text("八条路线对照").click()
        assert len(page.locator("li a").all())==8
        page.locator("li a").nth(6).click()
        expect(page.locator("#bits")).to_have_text("110")
        with page.expect_download() as d:
            page.get_by_text("下载双面纸样").click()
        assert d.value.suggested_filename=="river-book.pdf"
        page.set_viewport_size({"width":390,"height":844})
        page.emulate_media(reduced_motion="reduce")
        page.goto(url+"#101")
        expect(page.locator("#bits")).to_have_text("101")
        button=page.locator(".gate").nth(1)
        button.click()
        expect(page.locator("#bits")).to_have_text("111")
        assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
        page.screenshot(path=str(OUT/"mobile-111.png"),animations="disabled",full_page=True)
        assert set(requests)=={"http"} and not errors
        browser.close()
    return {"transitions":events,"geographic_samples":banks,"browser_errors":errors,"served_local_files":sorted(set(served)),"transport":"offline Playwright route fulfilling files in memory","also_exercised":["Space","reload","invalid hash","eight-reading catalogue","PDF download","390px reduced motion"]}


def mmrect(x0,y0,x1,y1):
    return fitz.Rect(x0*MM,y0*MM,x1*MM,y1*MM)


def test_pdf():
    assert sorted(TRUTH)==STATES
    book=ROOT/"river-book.pdf"
    rows=[]
    with fitz.open(book) as pdf:
        assert len(pdf)==2
        front,back=pdf[0],pdf[1]
        for p in pdf:
            assert abs(p.rect.width/MM-210)<.02 and abs(p.rect.height/MM-297)<.02
            p.get_pixmap().save(OUT/f"print-{p.number+1}.png")
        def picture(p):
            pix=p.get_pixmap(matrix=fitz.Matrix(4/MM,4/MM))
            return Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
        base,reverse=picture(front),picture(back)
        grid=Image.new("RGB",(850,4*174),"#e8e2ce")
        for n,s in enumerate(STATES):
            folded=base.crop((0,149*4,840,223*4))
            slots=[]
            for i,b in enumerate(s):
                x=i*70
                if b=="0":
                    # Long-edge duplex mirrors X, an upward fold reflects Y.
                    clipped=mmrect(210-x-70,223,210-x,297)
                    view=reverse.crop(((210-x-70)*4,223*4,(210-x)*4,297*4)).rotate(180)
                    folded.paste(view,(x*4,0))
                    page=back
                else:
                    clipped=mmrect(x,149,x+70,223)
                    page=front
                lines=[l for block in page.get_text("dict",clip=clipped)["blocks"] for l in block.get("lines",[])]
                assert all(l["dir"][0]==(1 if b=="1" else -1) for l in lines)
                output="".join(span["text"] for l in lines for span in l["spans"])
                assert POINTS[i][int(b)] in output and POINTS[i][1-int(b)] not in output
                assert VOICES[i]["choices"][int(b)]["line"] in output,output
                # Clearance measured on the actual text bounding boxes against the cut/fold edges.
                clearance=min(min(l["bbox"][0]-clipped.x0,clipped.x1-l["bbox"][2],l["bbox"][1]-clipped.y0,clipped.y1-l["bbox"][3]) for l in lines)/MM
                assert clearance>=3.9,(i,b,clearance)
                residual=[]
                for dx,dy,crease in product((-2,2),(-2,2),(-.5,.5)):
                    sx=dx*MM
                    sy=(dy+2*crease)*MM
                    residual.append(min(min(l["bbox"][0]+sx-clipped.x0,
                                    clipped.x1-l["bbox"][2]-sx,
                                    l["bbox"][1]+sy-clipped.y0,
                                    clipped.y1-l["bbox"][3]-sy) for l in lines)/MM)
                assert min(residual)>0
                slots.append({"place":POINTS[i][int(b)],"min_clearance_mm":round(clearance,3),
                              "clearance_after_offset_mm":round(min(residual),3)})
            grid.paste(folded.resize((420,148),Image.Resampling.LANCZOS),(n%2*425,n//2*174+23))
            ImageDraw.Draw(grid).text((n%2*425+6,n//2*174+5),s,fill="#243c34")
            rows.append({"state":s,"slots":slots,"pixel_hash":hashlib.sha256(folded.tobytes()).hexdigest()})
        assert len({r["pixel_hash"] for r in rows})==8
        grid.save(OUT/"folded-eight.png")
    return {"paper_mm":[210,297],"duplex":"long-edge","hinge_mm":223,"printed_rows":rows,"physical_prints":0,"human_participants":0}


if __name__=="__main__":
    OUT.mkdir(exist_ok=True)
    from seam_check import run as check_seams
    from gauge_check import run as read_gauges
    result={"pdf":test_pdf(),"screen":test_browser(),
            "seams":check_seams(ROOT/"river-book.pdf","v3",True),"gauges":read_gauges()}
    (OUT/"verification.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print("8 PDF folds, 24 browser transitions, 6 route geometries, offline asset navigation")

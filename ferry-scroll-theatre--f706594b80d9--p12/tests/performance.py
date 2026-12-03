"""Drive the theatre and compare its actual digital frames with rendered PDF sheets."""
import argparse
import json
import io
import math
import shutil
import sys
import tempfile
from pathlib import Path
from statistics import mean
import fitz
from PIL import Image, ImageChops, ImageStat, ImageDraw
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from local_server import serving
from registration import measure

def crop_mm(image, left, top, width, height):
    unit = 1/.24
    return image.crop(tuple(round(x*unit) for x in (left,top,left+width,top+height)))

def proof(pdf, frames, destination):
    doc = fitz.open(pdf)
    assert len(doc)==6 and all(abs(p.rect.width*25.4/72-297)<.3 for p in doc)
    # Read dimensions and content from the final PDF using MuPDF's rasterizer.
    scale = (25.4/.24)/72
    images = []
    for p in doc:
        px = p.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False)
        images.append(Image.frombytes("RGB",(px.width,px.height),px.samples))
    register=measure(doc,destination)
    widths=(1040,1020,1060,1040)
    edge=0
    assembled = Image.new("RGB",(4160,300),"white")
    prev = None
    seams = []
    for i,page in enumerate(images[1:5]):
        width=widths[i]
        strip = crop_mm(page,15,42,(width+(40 if i<3 else 0))*.24,72)
        if prev:
            # Remove outline edges when matching each repeated 9.6 mm join.
            a=prev.crop((widths[i-1]+3,4,widths[i-1]+37,296));b=strip.crop((3,4,37,296))
            seams.append(round(mean(ImageStat.Stat(ImageChops.difference(a,b)).mean),3))
        assembled.paste(strip.crop((0,0,width,300)),(edge,0));prev = strip
        edge+=width
    assert max(seams)<8, seams
    assert ImageStat.Stat(assembled.crop((4,4,150,296))).mean[0]>248
    assert ImageStat.Stat(assembled.crop((4005,4,4153,296))).mean[0]>248
    guide=crop_mm(images[0],15,50,192,72)
    # Recover the fixed opaque shadow from the actual cut/template (no SVG used here).
    mask=Image.new("L",(800,300),0)
    mask.paste(guide.crop((412,150,516,179)).convert("L").point(lambda p:255-p if p<160 else 0),(412,150))
    mask=mask.point(lambda p:255 if p>110 else 0)
    mae=[]
    strips=[]
    reveal_mae=[]
    for i,frame in enumerate(frames):
        start=round(register["trim_offsets_from_actual_ink_units"][i])
        work=assembled.crop((start,0,start+800,300))
        work.paste(guide,(0,0),mask)
        digital=frame.resize((800,300),Image.Resampling.LANCZOS)
        # Clip two pixels of digital aperture boundary and downsample as a print proof.
        a=work.crop((3,3,797,297)).resize((397,147),Image.Resampling.BOX)
        b=digital.crop((3,3,797,297)).resize((397,147),Image.Resampling.BOX)
        mae.append(round(mean(ImageStat.Stat(ImageChops.difference(a,b)).mean),3))
        if 1<=i<=3:
            # Tight zone around the actual seam between mask and each supporting object.
            d=digital.crop((411,149,513,189)).resize((51,20),Image.Resampling.BOX)
            q=work.crop((411,149,513,189)).resize((51,20),Image.Resampling.BOX)
            reveal_mae.append(round(mean(ImageStat.Stat(ImageChops.difference(d,q)).mean),3))
        strips.append((a,b))
    assert max(mae)<12, mae
    assert max(reveal_mae)<18, reveal_mae
    proof_sheet=Image.new("RGB",(824,5*169+56),"#f7f2e7")
    pen=ImageDraw.Draw(proof_sheet)
    pen.text((8,6),"DIGITAL STAGE / BROWSER",fill="#263832")
    pen.text((420,6),"REASSEMBLED A4 STRIPS + TEMPLATE",fill="#263832")
    for i,(physical,digital) in enumerate(strips):
        y=32+i*169
        proof_sheet.paste(digital,(8,y));proof_sheet.paste(physical,(420,y))
        pen.text((8,y+150),f"CUE {i+1:02d}",fill="#263832")
    proof_sheet.save(destination/"print-match.jpg", quality=89)
    contact=Image.new("RGB",(900,425),"#eae5d6")
    for i,img in enumerate(images):
        thumb=img.resize((299,211),Image.Resampling.LANCZOS)
        contact.paste(thumb,((i%3)*300,(i//3)*213))
    # Full page 1 and 6 can be inspected by opening the vector PDF.
    contact.save(destination/"kit-pages.jpg", quality=88)
    # Measure the printed calibration bracket using dark pixels on the PDF page.
    # Its isolated horizontal floor runs from x=15 mm to x=65 mm near page bottom.
    guide_page=images[0].convert("L")
    run=None
    for py in range(round(192/.24),round(202/.24)):
        for px in range(round(14/.24),round(18/.24)):
            if guide_page.getpixel((px,py)) < 130:
                end=px
                while end<round(70/.24) and guide_page.getpixel((end,py))<130: end+=1
                if 202 < end-px < 215:
                    run=end-px
                    break
        if run:break
    assert run is not None and abs(run*.24-50)<.5,run
    return {"A4_pages":len(doc),"join_MAE_RGB_0_255":seams,"five_composite_MAE_RGB_0_255":mae,"pier_canopy_lamp_local_MAE":reveal_mae,"leader_mm_each":38.4,"measured_calibration_mm":round(run*.24,2)}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,default=Path(tempfile.gettempdir())/"ferry-scroll-proof")
    args=parser.parse_args()
    out=args.output
    out.mkdir(exist_ok=True,parents=True)
    errors=[]
    frames=[]
    evidence={}
    with serving(ROOT) as origin, sync_playwright() as p:
        browser=p.chromium.launch(executable_path=shutil.which("chromium"))
        tab=browser.new_page(viewport={"width":1360,"height":1000},device_scale_factor=1)
        tab.on("pageerror",lambda error:errors.append(str(error)))
        tab.goto(origin+"/")
        tab.evaluate("document.fonts.ready")
        win=tab.locator("#window")
        pos=lambda: int(win.get_attribute("aria-valuenow"))
        assert tab.locator("#back").is_disabled() and pos()==0
        tab.screenshot(path=str(out/"desktop.png"), full_page=True)
        # Drive all stops and sample the actual visible window across the performance.
        for i,btn in enumerate(tab.locator("#stops button").all()):
            btn.click()
            assert pos()==760*i
            assert btn.get_attribute("aria-current")=="true"
            frames.append(Image.open(io.BytesIO(win.screenshot())).convert("RGB"))
        assert tab.locator("#forward").is_disabled()
        win.focus();tab.keyboard.press("ArrowLeft");assert pos()==3028
        tab.keyboard.press("Shift+ArrowLeft");assert pos()==2952
        tab.keyboard.press("Home");assert pos()==0
        forward=tab.locator("#forward").bounding_box()
        tab.mouse.move(forward["x"]+20,forward["y"]+12);tab.mouse.down()
        tab.wait_for_timeout(680);tab.mouse.up()
        held=pos()
        assert held>120
        tab.wait_for_timeout(260);assert pos()==held
        tab.locator("#stops button").nth(1).click()
        box=win.bounding_box();x=box["x"]+box["width"]*.6;y=box["y"]+box["height"]*.5
        tab.mouse.move(x,y);tab.mouse.down();tab.mouse.move(x+88,y,steps=8);tab.mouse.up()
        dragged=pos();assert 600<dragged<760
        # Traverse the ±pi discontinuity with a complete wheel turn and reverse.
        tab.locator("#stops button").nth(2).click()
        wheel=tab.locator("#wheel").bounding_box()
        cx=wheel["x"]+wheel["width"]/2;cy=wheel["y"]+wheel["height"]/2
        def turn(direction):
            tab.mouse.move(cx+23,cy);tab.mouse.down()
            for j in range(1,31):
                angle=direction*2*math.pi*j/30
                tab.mouse.move(cx+23*math.cos(angle),cy+23*math.sin(angle))
            tab.mouse.up()
        turn(1);assert abs(pos()-2280)<3
        turn(-1);assert abs(pos()-1520)<3
        # Record a continuous hand-cranked run. Browser screenshots include intermediate
        # compositions, reverse gestures and extended holds on each scripted delivery.
        tab.locator("#stops button").first.click()
        takes=[]
        timings=[]
        trace=[]
        def still(duration):
            raw=win.screenshot()
            image=Image.open(io.BytesIO(raw)).convert("RGB").resize((560,210),Image.Resampling.LANCZOS)
            takes.append(image);timings.append(duration);trace.append(pos())
        def rotary_fraction(delta, start_angle, end_hold=False):
            for j in range(1,7):
                a=start_angle+delta*j/6
                tab.mouse.move(cx+23*math.cos(a),cy+23*math.sin(a))
            still(700 if end_hold else 110)
            return start_angle+delta
        still(700)
        tab.mouse.move(cx+23,cy);tab.mouse.down()
        angle=0
        for act in range(1,5):
            for step in range(8):
                angle=rotary_fraction(math.pi/4,angle,step==7)
            assert abs(pos()-act*760)<3
            if act in (1,3):
                angle=rotary_fraction(-math.pi/5,angle)
                angle=rotary_fraction(math.pi/5,angle,True)
        tab.mouse.up()
        takes[0].save(out/"performance.webp",save_all=True,append_images=takes[1:],duration=timings,loop=0,quality=75,method=4)
        evidence["recorded_positions"]=trace
        # Reset-focus to a neutral control before taking defined art images.
        tab.locator("#stops button").nth(3).click()
        tab.screenshot(path=str(out/"lampshade.png"), full_page=True)
        with tab.expect_download() as downloaded:
            tab.locator(".print-link").click()
        assert downloaded.value.suggested_filename=="ferry-scroll.pdf"
        assert Path(downloaded.value.path()).read_bytes()==(ROOT/"kit/ferry-scroll.pdf").read_bytes()
        tab.set_viewport_size({"width":390,"height":844})
        tab.locator("#stops button").first.click()
        assert tab.evaluate("document.documentElement.scrollWidth <= innerWidth")
        tab.screenshot(path=str(out/"narrow.png"),full_page=True)
        # Real CDP touch events on a touch-enabled phone context.
        phone=browser.new_context(viewport={"width":320,"height":640},is_mobile=True,has_touch=True)
        mobile=phone.new_page();mobile.goto(origin+"/")
        mobwin=mobile.locator("#window")
        assert mobile.evaluate("document.documentElement.scrollWidth <= innerWidth")
        m=mobwin.bounding_box();tx=m["x"]+.8*m["width"];ty=m["y"]+.5*m["height"]
        cdp=phone.new_cdp_session(mobile)
        cdp.send("Input.dispatchTouchEvent",{"type":"touchStart","touchPoints":[{"x":tx,"y":ty}]})
        for step in range(1,11):
            cdp.send("Input.dispatchTouchEvent",{"type":"touchMove","touchPoints":[{"x":tx-step*8,"y":ty}]})
        cdp.send("Input.dispatchTouchEvent",{"type":"touchEnd","touchPoints":[]})
        touch=int(mobwin.get_attribute("aria-valuenow"))
        assert touch>150
        assert not errors,errors
        evidence["browser"]={"engine":browser.version,"desktop":"1360 × 1000","narrow":"390 × 844","smallest_touch":"320 × 640","five_stops":[0,760,1520,2280,3040],"held_forward_position":held,"reverse_drag_position":dragged,"touch_distance":touch,"download_matches_pdf":True,"page_errors":errors}
        browser.close()
    evidence["print"]=proof(ROOT/"kit/ferry-scroll.pdf",frames,out)
    result=json.dumps(evidence,indent=2,ensure_ascii=False)
    (out/"results.json").write_text(result+"\n")
    print(result)
if __name__=="__main__":main()

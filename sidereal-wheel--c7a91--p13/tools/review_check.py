"""Regression checks for the pinned independent V1 review."""
import argparse
from datetime import datetime, timezone
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
from tempfile import TemporaryDirectory
import json

from playwright.sync_api import sync_playwright
from pdf_measure import measure

root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument("--out", required=True, type=Path)
out=parser.parse_args().out.resolve()
out.mkdir(parents=True,exist_ok=True)
result={"invalid":[],"sites":[],"mobile":[]}
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

server=ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as pw, TemporaryDirectory() as tmp:
    browser=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
    page=browser.new_page(viewport={"width":390,"height":844},is_mobile=True,has_touch=True)
    page.goto(f"http://127.0.0.1:{server.server_port}/")
    for field,value in [("lat","0"),("lon","181"),("utc","")]:
        previous=page.locator("#"+field).input_value()
        page.fill("#"+field,value)
        assert page.locator("#target").is_disabled()
        assert page.locator("#empty").is_visible()
        assert page.locator("#skylabel").inner_text()=="PAUSED"
        assert page.locator("#wheel *").count()==0
        assert all(page.locator("#"+i).inner_text()=="" for i in ["hemi","count","vis","read-name","read-pos"])
        assert all(page.locator("#"+i).inner_text()=="—" for i in ["alt","lst"])
        assert all(page.locator("#"+i).is_disabled() for i in ["transit","fwd","back","save","print"])
        result["invalid"].append({"field":field,"message":page.locator("#error").inner_text()})
        page.fill("#"+field,previous)
        assert page.locator("#empty").is_hidden() and page.locator("#wheel circle").count()>0
        assert not page.locator("#target").is_disabled()
        assert "Betelgeuse" in page.locator("#read-name").inner_text()
    def set_utc(ms):
        iso=datetime.fromtimestamp(round(ms/1000),tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
        if iso.endswith(":00"): iso=iso[:-3]
        page.fill("#utc",iso)
    for tag,lat,lon,name in [("north",35.68,139.69,"Betelgeuse"),("south",-33.45,-70.67,"Sirius")]:
        page.fill("#lat",str(lat));page.fill("#lon",str(lon));page.select_option("#target",name)
        page.tap("#transit")
        alt=page.locator("#alt").inner_text()
        assert float(alt[:-1])>50
        result["mobile"].append({"site":tag,"case":"upper transit","name":page.locator("#read-name").inner_text(),"position":page.locator("#read-pos").inner_text()})
        # Find geometric rising hour angle analytically; the UI applies epoch correction again.
        ms=page.evaluate("""()=>{const s=state.stars.find(s=>s.name===state.target),r=Math.PI/180;
          const h=-Math.acos(-Math.tan(state.lat*r)*Math.tan(s.dec*r))/r/15;
          return state.ms+Sky.angleHours(s.ra+h-state.lst)*3600000/1.00273790935;}""")
        set_utc(ms)
        assert abs(float(page.locator("#alt").inner_text()[:-1].replace("−","-")))<.1
        assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
        assert page.locator("#read-name").evaluate("(e)=>parseFloat(getComputedStyle(e).fontSize)")>=13
        page.locator(".visual").scroll_into_view_if_needed()
        page.screenshot(path=out/(tag+"-horizon-mobile.png"))
        result["mobile"].append({"site":tag,"case":"rising","name":page.locator("#read-name").inner_text(),"position":page.locator("#read-pos").inner_text()})
        with page.expect_download() as download:page.click("#save")
        destination=Path(tmp)/(tag+".html")
        download.value.save_as(destination)
        export=browser.new_page()
        export.set_content(destination.read_text())
        header=f"{abs(lat):.3f} deg {'S' if lat<0 else 'N'} / {abs(lon):.3f} deg {'W' if lon<0 else 'E'}"
        assert all(header in x for x in export.locator("svg").all_text_contents())
        pdf_path=Path(tmp)/(tag+".pdf");export.pdf(path=pdf_path,prefer_css_page_size=True,print_background=True)
        result["sites"].append({"labelOnBothPages":header,**measure(pdf_path)})
        export.close()
    # Probe the supported limits through actual inputs and inspect the compact year table.
    edges=[]
    page.set_viewport_size({"width":320,"height":780})
    page.locator("#calendar summary").click()
    for lat,lon,stamp in [(-90,-180,"1900-01-01T00:00"),(-5,180,"2024-02-29T23:59:59"),(5,0,"2000-01-01T12:00"),(90,180,"2099-12-31T23:59:59")]:
        page.fill("#lat",str(lat));page.fill("#lon",str(lon));page.fill("#utc",stamp)
        assert page.locator("#error").is_hidden() and not page.locator("#save").is_disabled()
        assert page.locator("#months td").count()==12
        assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
        edges.append({"lat":lat,"lon":lon,"utc":stamp,"workedExample":page.locator("#worked").inner_text()})
    page.click("#fwd")
    assert page.locator("#error").is_visible() and page.locator("#utc").input_value()=="2099-12-31T23:59:59"
    result["limits320px"]=edges
    browser.close()
server.shutdown()
(out/"review-regressions.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
print(json.dumps(result,ensure_ascii=False))

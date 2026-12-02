"""Decode real browser downloads, check every sample against the Node Float32 model."""
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(tempfile.mkdtemp(prefix="crater-clock-"))
out.mkdir(parents=True,exist_ok=True)

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

def open_plate(page,plate):
    page.locator("#file").set_input_files({"name":"plate.json","mimeType":"application/json","buffer":json.dumps(plate).encode()})
    identity="-".join(map(str,[plate["seed"],plate["age"],plate["azimuth"],len(plate["impacts"])]))
    page.wait_for_function("v=>document.querySelector('#print').dataset.render===v",arg=identity)

def download(page,kind):
    page.locator("#exportType").select_option(kind)
    with page.expect_download() as result:
        page.locator("#export").click()
    return result.value.path().read_bytes()

def field(plate):
    script="""const t=require('./terrain.js'),p=JSON.parse(require('fs').readFileSync(0));
    const f=t.build(t.makeGround(680,p.seed),p);process.stdout.write(Buffer.from(f.h.buffer));"""
    run=subprocess.run(["node","-e",script],input=json.dumps(plate).encode(),cwd=root,capture_output=True,check=True)
    return np.frombuffer(run.stdout,dtype="=f4").reshape((680,680))

def audit(raw,preview,plate):
    image=Image.open(io.BytesIO(raw))
    assert raw[24:26]==bytes([16,0])
    assert image.size==(680,680) and image.info["transparency"]==0
    reference=field(plate)
    code=np.asarray(image)
    xy=np.arange(680)*2/679-1
    inside=xy[:,None]**2+xy[None,:]**2<=1
    assert np.array_equal(code!=0,inside)
    original=reference[inside].astype(np.float64)
    minimum=float(image.info["HeightMin"])
    maximum=float(image.info["HeightMax"])
    step=float(image.info["HeightStep"])
    assert minimum==float(original.min()) and maximum==float(original.max())
    assert image.info["HeightUnits"]=="disc diameter" and int(image.info["Seed"])==plate["seed"]
    restored=minimum+(code[inside].astype(float)-1)*step
    error16=np.abs(restored-original)
    assert float(error16.max())<=step/2+1e-13
    image8=np.asarray(Image.open(io.BytesIO(preview)).convert("RGBA"))
    assert np.array_equal(image8[:,:,3]!=0,inside)
    restored8=(image8[:,:,0][inside].astype(float)-128)/1800
    error8=np.abs(restored8-original)
    return {"insidePixels":int(inside.sum()),"outsideNoData":int((~inside).sum()),"fileBytes":len(raw),
      "bitDepth":16,"channels":1,"range":[minimum,maximum],"quantizationStep":step,
      "max16BitError":float(error16.max()),"max8BitError":float(error8.max()),
      "occupied16BitCodes":len(np.unique(code[inside])),"occupied8BitCodes":len(np.unique(image8[:,:,0][inside])),
      "sha256":hashlib.sha256(raw).hexdigest()}

with ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(root))) as server,sync_playwright() as pw:
    Thread(target=server.serve_forever,daemon=True).start()
    url="http://127.0.0.1:"+str(server.server_port)
    browser=pw.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),args=["--no-sandbox","--disable-dev-shm-usage"])
    page=browser.new_page(viewport={"width":1440,"height":1000})
    errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
    page.goto(url)
    actual=json.loads((root/"evidence/v1/composition.json").read_text())
    open_plate(page,actual)
    master=download(page,"master")
    preview=download(page,"height")
    main_result=audit(master,preview,actual)
    (out/"terrain-16.png").write_bytes(master)
    page.locator("#azimuth").focus();page.keyboard.press("Home")
    page.wait_for_function("document.getElementById('print').dataset.render.includes('-0-')")
    assert master==download(page,"master")
    stress=dict(actual,age=0,impacts=[dict(x=.51,y=.48,r=.118,age=0,key=k*9701) for k in range(24)])
    open_plate(page,stress)
    stress_result=audit(download(page,"master"),download(page,"height"),stress)
    assert stress_result["max8BitError"]>.1
    # Authored editions, each produced through the same final download action.
    gallery=Image.new("RGB",(1500,318),(245,243,236))
    hashes={}
    for i,title in enumerate(["Ferric Nocturne","Blue Recess","Verdigris Drift"]):
        if i==0:
            open_plate(page,actual)
        else:
            page.get_by_role("button",name=title).click()
            page.wait_for_function("v=>document.getElementById('print').dataset.render.startsWith(v)",arg=["","3821","9053"][i])
        raw=download(page,"print")
        hashes[title]=hashlib.sha256(raw).hexdigest()
        im=Image.open(io.BytesIO(raw)).convert("RGB").resize((490,306),Image.Resampling.LANCZOS)
        gallery.paste(im,(i*500+5,6))
    gallery.save(out/"series.jpg",quality=94,subsampling=0)
    page.get_by_role("button",name="Blue Recess").click()
    page.locator("#keyButton").click()
    page.locator("#exportType").select_option("master")
    page.locator("#export").click()
    page.locator("#status").filter(has_text="16-bit").wait_for()
    page.screenshot(path=out/"desktop-master.png",full_page=True)
    low=browser.new_page(viewport={"width":390,"height":844},has_touch=True,is_mobile=True)
    low.goto(url);open_plate(low,actual)
    low.locator("#keyButton").tap()
    low.locator("#exportType").select_option("master")
    assert low.evaluate("document.documentElement.scrollWidth") == 390
    low.screenshot(path=out/"mobile-master.png",full_page=True)
    assert not errors,errors
    result={"engine":browser.version,"input":"evidence/v1/composition.json","normal":main_result,"overlapping24":stress_result,
      "azimuthIndependentBytes":True,"independentDecoder":"Pillow","floatReference":"Node; all interior samples",
      "threePrintSHA256":hashes,"pageErrors":errors}
    (out/"precision.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))
    print("Evidence",out)
    browser.close();server.shutdown()

"""Independent hand tear, side ownership and composite checks."""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

def review(browser, context, page, project, temp, out):
    def click(name): page.locator("#"+name).click()
    def at(x, y, box):
        return {"x":box["x"]+(76+x)*box["width"]/1152,"y":box["y"]+(32+y)*box["height"]/664}
    def grab(id, path):
        with page.expect_download() as pending: click(id)
        pending.value.save_as(path)
        return path
    def loaded(text): page.wait_for_function("t=>document.querySelector('#status').textContent.includes(t)", arg=text)
    def open_recipe(rec):
        page.locator("#file").set_input_files({"name":"owned.json","mimeType":"application/json","buffer":json.dumps(rec).encode()})
        loaded("读入")
    page.emulate_media(reduced_motion="reduce")
    page.locator("#straight").wait_for(state="visible")
    page.locator("[data-scene=missed]").click()
    page.wait_for_function("!document.querySelector('#straight').disabled")
    box=page.locator("#stage").bounding_box()
    for gesture in [[(280,0),(340,240),(470,260)],[(280,0),(260,120),(310,230),(340,440),(360,599)]]:
        for n,(x,y) in enumerate(gesture):
            p=at(x,y,box);page.mouse.move(p["x"],p["y"],steps=5 if n else 1)
            if n==0: page.mouse.down()
        page.mouse.up()
        if gesture[-1][1]<599: assert page.locator("#west").is_disabled()
    recipe=json.loads(grab("recipe",temp/"manual.json").read_text())
    assert recipe["scene"]=="missed" and len(recipe["anchors"])>=5
    page.reload()
    loaded("上次")
    page.locator("#gap").fill("0")
    assert "完整" in page.locator("#status").inner_text()
    click("replay")
    assert page.locator("#gap").input_value()=="65"
    page.locator("#file").set_input_files({"name":"invalid.json","mimeType":"application/json","buffer":b'{}'})
    loaded("格式有误")
    assert json.loads(grab("recipe",temp/"still.json").read_text())==recipe
    # Import a turn whose lower part cuts the vessel while the single reference row misses it.
    fixture={"format":"two-shores/1","scene":"departure","seed":19461,"gap":75,
             "anchors":[[.33,0],[.33,370/599],[.58,400/599],[.58,430/599],[.62,1]]}
    open_recipe(fixture)
    page.locator("#gap").fill("76")
    message=page.locator("#status").inner_text()
    page.evaluate("window.scrollTo(0,0)")
    page.screenshot(path=out/"cutship.png")
    first=grab("poster",temp/"poster.png")
    west=np.asarray(Image.open(grab("west",temp/"west.png")).convert("RGBA"))
    east=np.asarray(Image.open(grab("east",temp/"east.png")).convert("RGBA"))
    source=np.asarray(Image.open(project/"plates/departure.png").convert("RGBA"))
    total=west.astype("uint16")+east.astype("uint16")
    assert np.array_equal(total,source)
    assert not np.any((west[:,:,3]>0)&(east[:,:,3]>0))
    assert np.all(np.max([west[:,:,3],east[:,:,3]],axis=0)==255)
    samples={f"{x},{y}":{"source_rgba":source[y,x].tolist(),"west_alpha":int(west[y,x,3]),"east_alpha":int(east[y,x,3])} for x,y in [(505,400),(642,400)]}
    assert samples["505,400"]["west_alpha"]==255 and samples["642,400"]["east_alpha"]==255
    finalrec=json.loads(grab("recipe",temp/"problem.json").read_text())
    (out/"ship-crossing.json").write_text(json.dumps(finalrec,indent=2)+"\n")
    page.locator("[data-scene=home]").click()
    open_recipe(finalrec)
    second=grab("poster",temp/"poster2.png")
    assert hashlib.sha256(first.read_bytes()).digest()==hashlib.sha256(second.read_bytes()).digest()
    # A true touch drag on an independent mobile page, without selecting a preset.
    mobile=browser.new_context(viewport={"width":360,"height":740},has_touch=True,is_mobile=True,reduced_motion="reduce")
    m=mobile.new_page();m.goto(page.url)
    m.locator("[data-scene=home]").tap()
    m.wait_for_function("!document.querySelector('#straight').disabled")
    b=m.locator("#stage").bounding_box();cdp=mobile.new_cdp_session(m)
    for i,(x,y) in enumerate([(800,0),(790,85),(745,205),(760,310),(800,525),(820,599)]):
        cdp.send("Input.dispatchTouchEvent",{"type":"touchStart" if i==0 else "touchMove","touchPoints":[at(x,y,b)]})
    cdp.send("Input.dispatchTouchEvent",{"type":"touchEnd","touchPoints":[]})
    m.wait_for_function("!document.querySelector('#east').disabled")
    mobile_result=[m.locator("#status").inner_text(),m.evaluate("[innerWidth,document.documentElement.scrollWidth]")]
    mobile.close()
    return {"manual_gesture_anchors":len(recipe["anchors"]),"partial_stroke_preserved":True,"invalid_recipe_preserved":True,
            "narrative":message,"archive_ship_observations":samples,"whole_source_pixels_recovered":source.shape[0]*source.shape[1],
            "poster_sha256":hashlib.sha256(first.read_bytes()).hexdigest(),"mobile_touch":mobile_result}

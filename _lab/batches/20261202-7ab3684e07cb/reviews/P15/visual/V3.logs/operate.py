from hosting import session
from pathlib import Path
from itertools import groupby
import sys,json,csv,io,base64
out=Path(__file__).resolve().parent
root=Path(sys.argv[1])
name="长针色谱甲乙丙丁戊己"*5
assert len(name)==50
pattern=dict(name=name,width=4,height=13,span=3,origin=-3,steps=[-3,1,2],
             colors=["#%02x%02x%02x"%(15+j*17,38+j*13,195-j*11) for j in range(12)])
def reference():
    rows=[]
    for col in range(4):
        origin=-3+sum(pattern["steps"][i%3] for i in range(col))
        for band, ys in groupby(range(13),key=lambda y:(y-origin)//3):
            points=list(ys)
            rows.append((col,points[0],points[-1]+1,band%12+1))
    return rows
with session(root) as (browser,url):
    p=browser.new_page(viewport=dict(width=320,height=725),has_touch=True)
    errs=[];p.on("pageerror",lambda e:errs.append(str(e)))
    p.goto(url)
    def openfile(j):
        p.locator("#file").set_input_files(dict(name="proof.json",mimeType="application/json",buffer=json.dumps(j).encode()))
    def download(key):
        with p.expect_download() as d:p.locator("#"+key).click()
        return Path(d.value.path()).read_bytes()
    openfile(dict(format="flame-stitch/1",pattern=pattern))
    p.wait_for_function("document.querySelector('#title').textContent.length===50")
    p.locator("#zoom").click();p.locator("#symbol").click()
    assert p.locator("#chart").evaluate("e=>e.scrollWidth>e.clientWidth")
    chartrows=p.locator("#chart g[data-id]")
    expected=reference()
    assert chartrows.count()==len(expected)
    for index in (len(expected),1,2):
        chartrows.nth(index-1).locator("text").click()
        assert p.locator("#needle").input_value()==str(index)
        p.locator("#mark").click()
    p.locator("#unfinished").click();assert p.locator("#needle").input_value()=="3"
    p.locator("#zoom").click()
    p.locator("#readout").scroll_into_view_if_needed();p.screenshot(path=str(out/"narrow-progress.png"))
    doc=json.loads(download("json"));assert doc["progress"]==dict(needle=3,runs=[[1,2],[len(expected),len(expected)]])
    table=download("csv");rows=list(csv.DictReader(io.StringIO(table.decode("utf-8-sig"))))
    assert [tuple(int(r[k]) for k in ["column","start_hole","end_hole","thread"]) for r in rows]==expected
    p.locator("#preset").select_option("1");openfile(doc)
    p.wait_for_function("document.querySelector('#title').textContent.length===50")
    assert p.locator("#needle").input_value()=="3" and download("csv")==table
    broken=dict(doc,progress=dict(needle=3,runs=[[1,3],[2,5]]))
    openfile(broken);p.wait_for_function("document.querySelector('#message').textContent.includes('打开失败')")
    assert json.loads(download("json"))==doc
    raw=download("svg");(out/"narrow-print.svg").write_bytes(raw)
    native=browser.new_page(viewport=dict(width=450,height=585))
    native.route("**/review-print.svg",lambda r:r.fulfill(content_type="image/svg+xml; charset=utf-8",body=raw))
    native.goto(url+"/review-print.svg")
    info=native.evaluate("""()=>{const s=document.documentElement,b=s.viewBox.baseVal; const tx=[...s.querySelectorAll('text')];
       const outside=tx.filter(t=>{const a=t.getBBox();return a.x<0||a.y<0||a.x+a.width>b.width||a.y+a.height>b.height});
       return {width:b.width,height:b.height,texts:tx.length,outside:outside.map(x=>x.textContent),legends:tx.filter(t=>/^T\\d+ /.test(t.textContent)).map(t=>t.textContent)}}""")
    assert not info["outside"] and len(info["legends"])==12
    native.screenshot(path=str(out/"actual-print.png"))
    assert not errs and p.evaluate("document.documentElement.scrollWidth<=innerWidth")
    print(dict(legacy_input=True,viewport=320,stitches=len(expected),last_stitch=expected[-1],
               progress=doc["progress"],restored=True,svg=info,browser=browser.version,errors=errs))

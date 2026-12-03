"""Two independent compilations hosted in one browser origin. Exercise old/new saves."""
import json, os, shutil, subprocess, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
from browser_check import serve, ROOT
OUT=ROOT/"evidence/v2"
def assert_title(page,title): assert page.locator("#title").inner_text()==title
def change(page,original,new,word):
    p=json.loads(page.locator("#initial").text_content());p["title"]=new
    for state in p['states']:
        state['lines']=[[word if x==original else x for x in row] for row in state['lines']]
    page.locator("#recipeTab").click();page.locator("#editing").fill(json.dumps(p,ensure_ascii=False));page.locator("#apply").click()
    assert_title(page,new);page.locator("#lineTab").click()
    return p
def export(page,folder,label,expected):
    page.locator("#exportBtn").click()
    for kind in ["json","front","print","book"]:
        with page.expect_download() as e:page.locator("[data-out="+kind+"]").click()
        path=folder/(label+"."+kind);e.value.save_as(path)
        if kind=="json":assert json.loads(path.read_text())==expected
        else:assert expected['title'] in path.read_text()
    page.locator("#close").click()
def main():
    with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
        d=Path(tmp);a=json.loads((ROOT/"examples/tidebook.json").read_text())
        b={"format":"turnleaf/1","title":"河岸另一册","author":"试印","rows":1,"cols":2,"windows":{"L":[],"R":[]},"states":[{"name":"摊","folds":[],"lines":[["沙","岸"]]},{"name":"覆","folds":["L"],"lines":[["暮","钟"]]}]}
        (d/'b.json').write_text(json.dumps(b,ensure_ascii=False))
        for fn,name in [(ROOT/'examples/tidebook.json','a'),(d/'b.json','b')]:
            subprocess.run(['node',ROOT/'tools/build.cjs',fn,d/name],check=True,capture_output=True)
        with serve(d) as url,sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=shutil.which("chromium"),args=["--no-sandbox"])
            page=browser.new_page(viewport={"width":1050,"height":750})
            page.goto(url+'a/index.html');ea=change(page,"盐","雪","霜");page.locator('.st').nth(4).click()
            page.locator('#editing').fill("甲的未应用草稿")
            page.goto(url+'b/index.html');assert_title(page,b['title']);eb=change(page,"岸","堤","沙洲")
            page.locator('.st').nth(1).click();page.locator('#editing').fill("乙的未应用草稿")
            for name,book,idx,draft in [('a',ea,4,'甲'),('b',eb,1,'乙')]:
                page.goto(url+name+'/');assert_title(page,book['title'])
                assert page.locator('.st').nth(idx).get_attribute("aria-pressed")=="true"
                assert page.locator('#editing').input_value()==draft+"的未应用草稿"
                export(page,d,name,book)
                page.screenshot(path=OUT/(name+".png"))
                page.locator("#file").set_input_files(d/(name+".json"))
                assert_title(page,book['title']);page.reload();assert_title(page,book['title'])
            def old(snap):
                pg=browser.new_page()
                pg.goto(url+'a/');pg.evaluate("(s)=>localStorage.setItem('turnleaf-folio-project-v1', JSON.stringify(s))",snap)
                return pg
            same=old({'project':a,'index':1});same.reload()
            assert same.locator('.st').nth(1).get_attribute("aria-pressed")=="true"
            same.goto(url+'b/');assert_title(same,b["title"]);assert same.locator("#legacy").is_visible()
            amended=old({'project':ea,'index':2});amended.reload();assert_title(amended,a['title'])
            amended.locator('#restoreLegacy').click();assert_title(amended,ea['title'])
            assert amended.locator('.st').nth(2).get_attribute("aria-pressed")=="true"
            amended.goto(url+'b/');assert_title(amended,b['title'])
            amended.goto(url+'a/');assert_title(amended,ea['title'])
            assert amended.evaluate("localStorage.getItem('turnleaf-folio-project-v1')") is not None
            print(json.dumps({"same_origin_first_open_B":b["title"],"two_distinct_edits":[ea['title'],eb['title']],"selected_states_restored":[4,1],"pending_buffers_restored":2,"downloads_reopened":2,"inspected_exports_per_book":["json","front.svg","print.html","readings.html"],"legacy_exact":"automatic","legacy_edited":"explicitly recovered with index","legacy_foreign":"embedded B shown","old_record_preserved":True},ensure_ascii=False,indent=2))
            browser.close()
if __name__=='__main__': main()

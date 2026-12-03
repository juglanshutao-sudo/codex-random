"""Run the shipped game, replay six refutations, and verify newly printed PDFs."""
import argparse
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from shutil import which
from subprocess import check_output
from threading import Thread
from playwright.sync_api import sync_playwright, expect

parser = argparse.ArgumentParser()
parser.add_argument("output", type=Path)
out = parser.parse_args().output.resolve()
out.mkdir(parents=True, exist_ok=True)
root = Path(__file__).resolve().parents[1]

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(root)))
Thread(target=server.serve_forever, daemon=True).start()
origin = "http://127.0.0.1:%d" % server.server_port
results=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=which("chromium"),args=["--no-sandbox"])
    for name,width,height,touch in [("desktop",1200,860,False),("mobile",320,720,True)]:
        ctx=browser.new_context(viewport={"width":width,"height":height},is_mobile=touch,has_touch=touch,reduced_motion="reduce")
        page=ctx.new_page()
        errors=[]
        page.on("pageerror",lambda err:errors.append(str(err)))
        def act(loc):
            if touch: loc.tap()
            else: loc.click()
        page.goto(origin)
        act(page.locator("#hint"));expect(page.locator("#apply")).to_be_visible()
        act(page.locator('[data-i="0"]'));expect(page.locator("#apply")).to_be_hidden()
        assert page.locator("#chart .mark").count()==0
        checked=[]
        for number,expected in [(0,5),(1,6),(2,11),(3,10)]:
            page.select_option("#level",str(number))
            for step in range(1,expected+1):
                act(page.locator("#hint"))
                progress=page.locator("#progress").inner_text()
                details=page.locator("#proofs details")
                for q in range(details.count()):
                    section=details.nth(q)
                    act(section.locator("summary"))
                    core=section.locator("summary").inner_text()[-1]
                    assert section.locator(".chart .mark").count()==2
                    assert section.locator(".chart .island,.chart .impossible").count()>0
                    conclusion=section.locator(".conclusion").inner_text()
                    if number==1 and step==3 and q==0:
                        page.screenshot(path=out/(name+".png"),full_page=True)
                    proof_url=section.locator(".proof-link").get_attribute("href")
                    proof=ctx.new_page()
                    proof.goto(origin+'/'+proof_url)
                    expect(proof.locator(".conclusion")).to_have_text(conclusion)
                    assert proof.locator(".witness .cell").count()==[16,25,30,36][number]
                    assert proof.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    if not touch:
                        path=out/("proof-%d-%d-%s.pdf"%(number+1,step,core))
                        proof.pdf(path=path,prefer_css_page_size=True,print_background=True)
                        info=check_output(["pdfinfo",path],text=True)
                        assert "A4" in info and int(next(l for l in info.splitlines() if l.startswith("Pages:")).split()[1])==1
                        txt=check_output(["pdftotext","-layout",path,"-"],text=True)
                        assert "反证题纸" in txt and "假设" in txt
                    proof.close()
                    expect(page.locator("#progress")).to_have_text(progress)
                    checked.append([number+1,step,core])
                    act(section.locator("summary"))
                act(page.locator("#apply"))
            act(page.locator("#submit"));expect(page.locator("#tag")).to_have_text("核验通过")
            page.reload();expect(page.locator("#tag")).to_have_text("已核验")
        assert checked==[[2,3,"D"],[2,3,"E"],[2,5,"D"],[3,6,"A"],[3,9,"F"],[4,8,"H"]]
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        act(page.locator("#paper"));page.wait_for_url("**/paper.html?*")
        expect(page.locator("#solved .cell")).to_have_count(36)
        if not touch:
            path=out/"occultation.pdf"
            page.pdf(path=path,prefer_css_page_size=True,print_background=True)
            assert "Pages:           2" in check_output(["pdfinfo",path],text=True)
        page.goto(origin+"/proof.html?id=tidal-lock&marks=Z&core=A")
        expect(page.locator("#caption")).to_contain_text("无效")
        assert not errors,errors
        results.append({"device":name,"size":[width,height],"cleared_stale_hint":True,"solved_games":4,"proofs_replayed":checked,"proof_pdf_pages":None if touch else [1]*6})
        ctx.close()
    browser.close()
server.shutdown()
print(json.dumps(results,indent=2))

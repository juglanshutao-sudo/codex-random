"""Exercise the same DOM cases before V2 and after V2. Write a labelled trace."""
from pathlib import Path
import sys, json
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright

def beat(page,b):
    page.locator("#beat").evaluate("(s,v)=>{s.value=v;s.dispatchEvent(new Event('input'))}", b-1)

if __name__ == "__main__":
    server=ThreadingHTTPServer(("127.0.0.1",0), SimpleHTTPRequestHandler)
    Thread(target=server.serve_forever,daemon=True).start()
    trace=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
        page=browser.new_page(viewport={"width":390,"height":844})
        page.goto(f"http://127.0.0.1:{server.server_port}/")
        for n,rr,b,expected in [(4,2,1,['留在端排','队首 2','迎 4','队尾 3','迎 1']),
                (4,2,49,['交换左右','队首 2','朝队尾','迎 4','队尾 3','朝队首','迎 1']),
                (4,2,57,['换边已到位','迎 4','迎 1']),(4,2,61,['看同列来人','迎 4','迎 1']),
                (4,3,1,['从队首回场','2 与 4','从队尾回场','3 与 1']),
                (3,1,61,['队尾 3','迎 1','看同列来人']),(3,2,1,['3 与 1','从队尾回场','队首 2','迎 3'])]:
            if page.locator("#round option").count()!=n*2:
                page.locator("#setup").click();page.locator("#n").fill(str(n))
                page.locator("#n").press("Tab");page.locator("#apply").click()
            page.select_option("#round",str(rr-1));beat(page,b)
            text=page.locator("#ends").inner_text()+" "+page.locator("#how").inner_text()
            if page.locator("#endguide").count():text=page.locator("#endguide").inner_text()
            trace.append(dict(n=n,round=rr,beat=b,text=text,missing=[v for v in expected if v not in text]))
        browser.close()
    server.shutdown()
    label=sys.argv[1] if len(sys.argv)>1 else "after"
    Path("evidence/v2/"+label+".json").write_text(json.dumps(trace,ensure_ascii=False,indent=2)+"\n")
    assert not any(row["missing"] for row in trace),[(r['round'],r['beat'],r['missing']) for r in trace if r['missing']]

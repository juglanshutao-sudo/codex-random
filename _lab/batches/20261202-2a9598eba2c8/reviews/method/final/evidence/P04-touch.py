"""Mobile workflow serving the frozen standalone site through an ephemeral loopback port."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread

server=ThreadingHTTPServer(("127.0.0.1",0),SimpleHTTPRequestHandler)
Thread(target=server.serve_forever,daemon=True).start()
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path="/usr/bin/chromium",args=["--no-sandbox"])
    for w,h in [(320,640),(390,844)]:
        page=browser.new_page(viewport={"width":w,"height":h},is_mobile=True,has_touch=True)
        page.goto(f"http://127.0.0.1:{server.server_port}/index.html")
        select=page.locator("#baseline");select.select_option("column")
        cv=page.locator("#measured");box=cv.bounding_box()
        cv.tap(position={"x":box["width"]*.35,"y":box["height"]*.5})
        label=page.locator("#quick")
        assert "(28, 20)" in label.inner_text()
        scroll=page.evaluate("scrollY")
        for name,coord in [("右移一格","(29, 20)"),("下移一格","(29, 21)"),("左移一格","(28, 21)"),("上移一格","(28, 20)")]:
            b=page.get_by_role("button",name=name)
            assert min(b.bounding_box()["width"],b.bounding_box()["height"])>=44
            b.tap()
            assert coord in label.inner_text() and page.evaluate("scrollY")==scroll
        l=label.bounding_box()
        assert 0<=l["y"]<=h-l["height"]
        print(w,h,"column",page.locator("#scanRate").inner_text(),"quick",label.inner_text().replace("\n"," "),"rect",l,"scroll",scroll)
        page.close()
    browser.close()

server.shutdown()

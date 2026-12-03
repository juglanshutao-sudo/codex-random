"""Re-run from any directory with Poppler, Chromium and Python Playwright installed."""
import argparse
import functools
import hashlib
import http.server
import json
import re
import subprocess
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright


def compact(text):
    return re.sub(r"\s", "", text)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def download(page, button):
    with page.expect_download() as event:
        button.click()
    return event.value.path().read_bytes()


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def paper(project):
    books = {}
    for role in ("editor", "mechanic", "listener"):
        data = subprocess.check_output(["pdftotext", "-layout", str(project / "books" / f"{role}.pdf"), "-"])
        books[role] = [compact(p) for p in data.decode().split("\f") if p.strip()]
    return books


def rehearse(page, route, books, *, begin=0):
    titles = []
    witnesses = []
    for index, (actor, pn, tail) in enumerate(route):
        if index < begin:
            continue
        title = page.locator("#scene h2").inner_text()
        titles.append(title)
        leaf = books[actor][pn - 1]
        assert title in leaf, (actor, pn, title)
        if index and index != begin:
            cue = route[index-1][2]
            assert cue in books[actor][0] and cue in leaf
        if index >= 3:
            line = page.locator("#scene .memory p").inner_text()
            assert compact(line) in leaf, (title, line)
            marker = page.locator("#scene .memory small").inner_text()
            assert route[0][2] in marker
            witnesses.append(line)
        if tail:
            button = page.locator("button.choice").filter(has_text=tail+"。")
            assert compact(button.inner_text()) in leaf
            button.click()
        else:
            page.get_by_role("button", name="收播并看节目单").click()
    assert page.locator(".program li").count() == 5
    data = download(page, page.get_by_role("button", name="下载本场节目单"))
    assert all(fragment in data.decode() for fragment in titles+witnesses)
    return dict(titles=titles, witness=witnesses, export_sha256=sha(data))


def main(project):
    books = paper(project)
    routes = [
        [("editor",2,"桃核"),("listener",2,"长竹竿"),("mechanic",3,"灯芯"),("editor",4,"旧围巾"),("mechanic",6,None)],
        [("editor",2,"搪瓷碗"),("mechanic",2,"扳手"),("listener",3,"礼拜天"),("editor",4,"旧围巾"),("mechanic",6,None)],
        [("editor",2,"桃核"),("listener",2,"热豆浆"),("mechanic",4,"铜扣"),("editor",3,"渡船"),("listener",5,None)],
        [("editor",2,"搪瓷碗"),("mechanic",2,"煤渣"),("listener",4,"蒲扇"),("editor",3,"渡船"),("listener",5,None)],
    ]
    handler = functools.partial(QuietHandler, directory=project)
    with http.server.ThreadingHTTPServer(("127.0.0.1",0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}"
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
            context=browser.new_context(viewport={"width":390, "height":844})
            a,b=(context.new_page() for _ in range(2))
            a.goto(url); b.goto(url)
            reports=[rehearse(a,routes[0],books)]
            a.reload()
            b.locator("button.choice").first.click()
            b.reload(); a.reload()
            assert a.locator("#scene h2").inner_text()=="本场节目单"
            assert b.locator("#scene h2").inner_text()=="瓷沿的缺口"
            b.locator("#archive summary").click()
            archived=download(b, b.locator("#archive .saved button"))
            assert sha(archived)==reports[0]["export_sha256"]
            b.get_by_role("button",name="退回上一次交麦").click()
            reports.append(rehearse(b,routes[1],books))
            for route in routes[2:]:
                a.get_by_role("button",name="再演一场").click()
                reports.append(rehearse(a,route,books))
            assert len({report["witness"][-1] for report in reports})==4
            a.reload()
            count=a.locator("#archive .saved button").count()
            assert count==4
            # Import the V1 closing and compare the actual file to our V1 capture.
            legacy=browser.new_context()
            l=legacy.new_page(); l.goto(url)
            l.evaluate("""() => { sessionStorage.clear(); localStorage.setItem('dijiao-late-broadcast-route-v1',
                        JSON.stringify({choices:[1,0,1,0],finished:true})); }""")
            l.reload()
            old=download(l,l.get_by_role("button",name="下载本场节目单")).decode()
            previous=json.loads((Path(__file__).parent / "independent-browser-v1.json").read_text())["export"]
            assert old==previous
            l.get_by_role("button",name="再演一场").click()
            upgraded=rehearse(l,routes[0],books)
            assert upgraded["export_sha256"]==reports[0]["export_sha256"]
            l.locator("#archive summary").click()
            early=l.locator("#archive .saved").filter(has_text="早期场次")
            assert download(l,early.get_by_role("button")).decode()==previous
            assert l.locator("#archive .saved").count()==2
            print(json.dumps(dict(chromium=browser.version, routes=reports, stale_tab_progress="瓷沿的缺口",
                  stale_tab_first_archive_sha256=sha(archived), four_archives=count,
                  same_route_both_editions=True, v1_download_unchanged=True),ensure_ascii=False,indent=2))
            browser.close()
        server.shutdown()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("project",type=Path)
    main(parser.parse_args().project.resolve())

"""Copy this batch to a new temporary directory, then exercise its documented entry points."""
import argparse
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from urllib.parse import unquote, urlsplit

BATCH = "20261202-2ead8e54c8"
COMMANDS = {
    1: ["python3 -B ledger.py examples/nested.json --output result.json", "python3 -B ledger.py examples/one-hole.json --nonnegative"],
    2: ["python3 -B hinge.py examples/leaf.json --brace C E"],
    3: ["python3 -B ring.py count 110 0011 --repeat 2 --witness", "python3 -B ring.py count 90 000000 --index 2"],
    4: ["python3 -B repair.py solve examples/cycle4.json > my-repair.json", "python3 -B repair.py verify examples/cycle4.json my-repair.json --optimal", "python3 -B bounds.py examples/two-cycles.json"],
    5: ["python3 -B tone.py examples/baseline.csv --target examples/target.csv --reprint examples/reprint.csv --out build/proof", "python3 -B verify_lut.py build/proof", "python3 -B examples/gracol/extract.py", "python3 -B tone.py examples/gracol/reference.csv --out build/gracol-reference", "python3 -B verify_lut.py build/gracol-reference"],
    9: ["python3 -B notebook.py examples/bell.circuit", "python3 -B notebook.py examples/bell.circuit --choose 1"],
    10: ["python3 -B crossing.py solve examples/infinitely-often.json --text", "python3 -B crossing.py solve examples/infinitely-often.json > result.json", "python3 -B crossing.py replay examples/infinitely-often.json result.json --cycles 2"],
    11: ["python3 -B crystal.py contrast 1 1 0 --site 2 --weight 1/2"],
    12: ['python3 -B bags.py solve examples/bridges.gr --order "1 2 3 4" --td bridges.td', "python3 -B bags.py check examples/bridges.gr bridges.td"],
    16: ["python3 -B studio.py compile examples/recorded/model.json > session.cert.json", "python3 -B check.py examples/recorded/model.json session.cert.json", "python3 -B studio.py query examples/recorded/model.json 监测窗口 解析模型"],
}
UI = {
    6: ("#next", "#selected"), 7: ("#edit", "dialog[open]"), 8: ("#new-supply", "dialog[open]"),
    11: ("#compare-run", "#compare-stop"), 13: ("#rulesOpen", "dialog[open]"),
    14: ("#about", "dialog[open]"), 15: ("#next", "#plate"),
}
FILE_DIRECT = (6, 7, 14, 15)
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc")

def linkcheck(root, projects, batch):
    docs = [f for p in projects.values() for f in p.rglob("README.md")]
    docs.extend([batch / "gallery.md", batch / "report.md"])
    result = {"documents":len(docs), "checked":0, "missing":[], "external":0}
    for doc in docs:
        for line, text in enumerate(doc.read_text().splitlines(), 1):
            for href in re.findall(r"\]\((?:<([^>]+)>|([^ )]+))(?: [^)]*)?\)", text):
                url = urlsplit("".join(href))
                if url.scheme or url.netloc:
                    result["external"] += 1
                elif url.path:
                    result["checked"] += 1
                    if not (doc.parent / unquote(url.path)).exists():
                        result["missing"].append([str(doc.relative_to(root)), line, url.path])
    return result

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

def browsers(results, projects):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=shutil.which("chromium"),
                                            args=["--disable-dev-shm-usage"])
        for slot, (click, check) in UI.items():
            project = projects[slot]
            if slot == 11:
                proc = subprocess.Popen([sys.executable, "-B", "serve.py", "--port", "0"], cwd=project,
                                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
                urls = [proc.stdout.readline().strip()]
            else:
                server = ThreadingHTTPServer(("127.0.0.1",0), partial(Quiet, directory=str(project)))
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                urls = [f"http://127.0.0.1:{server.server_port}"]
                if slot in FILE_DIRECT: urls.append((project/"index.html").as_uri())
            try:
                for url in urls:
                    page = browser.new_page()
                    page.set_default_timeout(4500)
                    blocked, errors, fails = [], [], []
                    def route(request):
                        u = urlsplit(request.request.url)
                        if u.scheme in ("http","https") and u.hostname not in ("127.0.0.1","localhost"):
                            blocked.append(request.request.url)
                            request.abort()
                        else: request.continue_()
                    page.route("**/*",route)
                    page.on("pageerror",lambda e: errors.append(str(e)))
                    page.on("response",lambda r: fails.append((r.status,r.url)) if r.status >= 400 else None)
                    row = {"slot":slot, "transport":urlsplit(url).scheme, "selector":click}
                    try:
                        page.goto(url,wait_until="networkidle")
                        before = page.locator("body").inner_text()
                        page.locator(click).click()
                        page.wait_for_timeout(180)
                        after = page.locator("body").inner_text()
                        if not page.locator(check).first.is_visible():
                            raise ValueError(f"post-action element hidden: {check}")
                        if slot == 15 and not page.locator("#progress").inner_text().startswith("02"):
                            raise ValueError("book did not turn to the second frame")
                        if before == after and slot != 11:
                            raise ValueError("visible text unchanged")
                        if errors or fails or blocked: raise ValueError("resource or script errors")
                        row.update({"ok":True,"title":page.title(),"visible_text_chars":len(after),
                                    "changed_text":before!=after})
                    except Exception as e:
                        row.update({"ok":False,"error":str(e)[:850]})
                        if url.startswith("file:") and "ERR_BLOCKED_BY_ADMINISTRATOR" in str(e):
                            row.update({"host_policy_blocked":True})
                    finally:
                        row.update({"script_errors":errors,"failed_resources":fails,"external_calls":blocked})
                        results["browser"].append(row)
                        page.close()
            finally:
                if slot == 11: proc.terminate(); proc.wait(timeout=3)
                else: server.shutdown(); server.server_close()
        browser.close()

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("repo",type=Path); cli.add_argument("output",type=Path)
    cli.add_argument("--no-browser",action="store_true")
    args=cli.parse_args()
    repo,output=args.repo.resolve(),args.output.resolve()
    report={"batch":BATCH,"cli":[],"browser":[]}
    with tempfile.TemporaryDirectory(prefix="delivery-audit-") as tmp:
        tree=Path(tmp)
        source_projects=sorted(repo.glob("*--2ead--p[0-9][0-9]"))
        assert len(source_projects)==16
        projects={}
        batch_path=Path("_lab/batches")/BATCH
        shutil.copytree(repo/batch_path,tree/batch_path,ignore=IGNORE)
        for project in source_projects:
            folder=tree/project.name
            shutil.copytree(project,folder,ignore=IGNORE)
            projects[int(project.name[-2:])]=folder
        report["readmes"]={p.name:sha256((p/"README.md").read_bytes()).hexdigest() for p in projects.values()}
        report["links"]=linkcheck(tree,projects,tree/batch_path)
        for slot,commands in COMMANDS.items():
            for command in commands:
                result=subprocess.run(command,shell=True,check=False,cwd=projects[slot],capture_output=True,timeout=45,
                                      env={**os.environ,"PYTHONNOUSERSITE":"1","PYTHONPATH":"","PYTHONDONTWRITEBYTECODE":"1"})
                report["cli"].append({"slot":slot,"command":command,"returncode":result.returncode,
                                      "stdout_bytes":len(result.stdout),"stderr":result.stderr[:400].decode(errors="replace"),
                                      "stdout_sha256":sha256(result.stdout).hexdigest(),
                                      "sample":result.stdout[:150].decode(errors="replace")})
        if not args.no_browser: browsers(report,projects)
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"links":report["links"],"commands":len(report["cli"]),"browser":len(report["browser"]),
                      "failures":[r for r in report["cli"] if r["returncode"]]+[r for r in report["browser"] if not r["ok"] and not r.get("host_policy_blocked")],
                      "host_policy_blocks":sum(r.get("host_policy_blocked",False) for r in report["browser"])},ensure_ascii=False))

if __name__=="__main__": main()

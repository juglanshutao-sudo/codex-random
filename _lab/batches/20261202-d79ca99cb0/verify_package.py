#!/usr/bin/env python3
"""Build a clean batch ZIP from a Git object, then smoke-test published entry points."""
import argparse
from io import BytesIO
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from hashlib import sha256
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from importlib.metadata import version, PackageNotFoundError
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from threading import Thread
from urllib.parse import quote, unquote, urljoin, urlsplit
from urllib.request import urlopen
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

BATCH = "20261202-d79ca99cb0"
SUFFIX = "--d79ca99cb0--p"


def run(args, **kwargs):
    return subprocess.run(args, check=True, capture_output=True, **kwargs)


def hashfile(path):
    with path.open("rb") as f:
        import hashlib
        return hashlib.file_digest(f, "sha256").hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def pack_git_blobs(repo, ref, paths, archive):
    # A partial clone can lack unrelated attributes objects needed by git archive.
    # Stream precisely the listed blobs, without checking out or contacting a remote.
    listing = run(["git", "-C", str(repo), "ls-tree", "-r", "-z", ref, "--", *paths]).stdout
    cmd = ["git", "-C", str(repo), "cat-file", "--batch"]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc, ZipFile(archive, "w") as z:
        for entry in listing.rstrip(b"\0").split(b"\0"):
            meta, name = entry.split(b"\t", 1)
            mode, kind, oid = meta.split()
            if kind != b"blob" or mode not in (b"100644", b"100755"):
                raise ValueError(f"unsupported file type: {name!r}")
            proc.stdin.write(oid+b"\n")
            proc.stdin.flush()
            header = proc.stdout.readline().split()
            if len(header) != 3 or header[:2] != [oid,b"blob"]:
                raise ValueError(f"frozen blob unavailable locally: {name.decode()} {oid.decode()}")
            data = proc.stdout.read(int(header[2]))
            if len(data) != int(header[2]) or proc.stdout.read(1) != b"\n":
                raise ValueError(f"short Git blob: {name!r}")
            info = ZipInfo(name.decode(), date_time=(1980,1,1,0,0,0))
            info.create_system = 3
            info.external_attr = int(mode, 8) << 16
            z.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=6)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("git cat-file failed")


def command_plan(p, dest):
    py = sys.executable
    return {
        1: [["node","verify-budget.cjs"]],
        2: [[py,"-B","band_area.py","--out",str(dest/"fit")]],
        3: [["node","inspect.cjs","0.32","45","120","13","0"],["node","tests/paired.cjs"]],
        4: [[py,"-B","phase.py","examples/ambiguous.json"]],
        5: [["node","cli.cjs","resolve","1325","julian","ascension","after","mon"]],
        6: [[py,"-B","clock_fold.py","examples/night-desk.org","--tz","America/New_York","--format","json"]],
        7: [[py,"-B","gage.py","inspect","examples/chattooga.rdb"],
            [py,"-B","gage.py","export","examples/revision-before.rdb",str(dest/"before.zip")],
            [py,"-B","gage.py","export","examples/revision-after.rdb",str(dest/"after.zip")],
            [py,"-B","gage.py","compare",str(dest/"before.zip"),str(dest/"after.zip")]],
        8: [[py,"-B","stencil.py","probe","examples/edition","14","10"],
            [py,"-B","stencil.py","compile","examples/field-revised.reg","--width","28","--height","20","--output",str(dest/"revised")],
            [py,"-B","stencil.py","compare","examples/edition",str(dest/"revised")]],
        9: [["node","tests/deduction.cjs"]],
        10: [["node","tests/workbench.js"]],
        11: [["ffprobe","-v","error","-show_entries","stream=codec_name,channels,sample_rate:format=duration","-of","json","listen/01-comb.mp3"],
             ["ffmpeg","-v","error","-i","listen/01-comb.mp3","-f","null","-"],
             [py,"-B","audition.py","score/02-missing-teeth.json","1","16",str(dest/"pair")]],
        12: [["node","export.js","examples/moth-chase.json",str(dest/"disc")]],
        13: [[py,"-B","fork_normal.py","analyze","examples/closed-cycles.trs","--depth","1","--states","2","--proof",str(dest/"certificate.json")],
             [py,"-B","fork_normal.py","verify","examples/closed-cycles.trs",str(dest/"certificate.json")]],
        14: [[py,"-B","court.py","core","examples/audit-disagreement.json","--reduce-budget","36","-o",str(dest/"core.json")],
             [py,"-B","court.py","check-core","examples/audit-disagreement.json",str(dest/"core.json")]],
        15: [["node","render.cjs","examples/folded-heron.quill.json"],["node","render.cjs","examples/reed-bank.quill.json","--plates","--marks"],["node","tests/ink-order.cjs"]],
        16: [["node","checks/spike.cjs"],["node","checks/placement.cjs"]],
    }[p]


def cli_check(project, out, env):
    slot = int(project.name[-2:])
    dest = out / "commands" / f"P{slot:02}"
    dest.mkdir(parents=True)
    commands = []
    for i, args in enumerate(command_plan(slot, dest), 1):
        short = [("python" if x == sys.executable else x.replace(str(dest) + os.sep, "@out/")) for x in args]
        try:
            proc = subprocess.run(args, cwd=project, env=env, capture_output=True, timeout=180)
            (dest / f"{i}.stdout").write_bytes(proc.stdout)
            (dest / f"{i}.stderr").write_bytes(proc.stderr)
            expected = 1 if slot == 14 and args[3] == "core" else 0
            ok = proc.returncode == expected
            if slot == 14 and args[3] == "core" and ok:
                ok = json.loads((dest/"core.json").read_text())["status"] == "unsat"
            if slot == 14 and args[3] == "check-core" and ok:
                ok = json.loads(proc.stdout)["valid"] is True
            excerpt = proc.stdout if ok else proc.stderr
            if excerpt.startswith(b"PK"):
                with ZipFile(BytesIO(excerpt)) as bundle:
                    ok = ok and bundle.testzip() is None and "manifest.json" in bundle.namelist()
                    excerpt = f"ZIP with {len(bundle.infolist())} entries".encode()
            commands.append({"argv":short,"exit":proc.returncode,"expected_exit":expected,"ok":ok,
                             "stdout_bytes":len(proc.stdout),"output_excerpt":excerpt.decode(errors="replace").replace(str(dest), "@out")[:240].strip()})
            if not ok:
                break
        except (OSError, subprocess.TimeoutExpired) as exc:
            commands.append({"argv":short,"exit":None,"ok":False,"error":str(exc)})
            break
    return commands


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs = []
        self.cards = {}
        self.in_article = False
        self.slot = None
        self.in_slot = False
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "article":
            self.in_article = True
        if self.in_article and tag == "span" and "slot" in a.get("class","").split():
            self.in_slot = True
        for k in ("src", "href", "poster"):
            if a.get(k):
                self.refs.append((tag, a[k]))
                if tag == "a" and self.in_article and self.slot:
                    self.cards.setdefault(self.slot, []).append(a[k])
    def handle_endtag(self, tag):
        if tag == "article":
            self.in_article, self.slot = False, None
        if tag == "span":
            self.in_slot = False
    def handle_data(self, text):
        if self.in_slot and re.fullmatch(r"P\d{2}", text.strip()):
            self.slot = text.strip()
            self.cards.setdefault(self.slot, [])


def validate_asset(disk, body):
    ext = disk.suffix.lower()
    if ext == ".json":
        json.loads(body)
    elif ext == ".svg":
        if ET.fromstring(body).tag.split("}")[-1] != "svg":
            raise ValueError("invalid SVG root")
    elif ext == ".zip":
        with ZipFile(BytesIO(body)) as bundle:
            if bundle.testzip() or not bundle.infolist():
                raise ValueError("invalid ZIP payload")
    elif ext == ".fits" and (not body.startswith(b"SIMPLE  =") or len(body) % 2880):
        raise ValueError("invalid FITS header or block size")
    elif ext == ".pdf" and (not body.startswith(b"%PDF-") or b"%%EOF" not in body[-1024:]):
        raise ValueError("invalid PDF envelope")
    elif ext == ".png" and not body.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("invalid PNG")
    elif ext == ".gif" and body[:6] not in (b"GIF87a",b"GIF89a"):
        raise ValueError("invalid GIF")
    return ext


def scan(root, prefix, pages, readmes):
    checked = {}
    bad = []
    externals = set()
    cards = {}
    queue = list(pages) + list(readmes)
    processed = set()
    while queue:
        path = queue.pop()
        if path in processed:
            continue
        processed.add(path)
        if path.suffix == ".html":
            parser = Links()
            parser.feed(path.read_text(encoding="utf-8"))
            refs = parser.refs
            if path.as_posix().endswith(f"/{BATCH}/index.html"):
                cards = parser.cards
        elif path.suffix == ".md":
            refs = [("md",m) for m in re.findall(r'\[[^\]]*\]\(([^)\s]+)\)', path.read_text(encoding="utf-8"))]
        elif path.suffix == ".css":
            refs = [("css", x.strip(' \'"')) for x in re.findall(r"url\(([^)]+)\)", path.read_text(encoding="utf-8"))]
        else:
            continue
        owner = path.relative_to(root).as_posix()
        for tag, raw in ([("entry", path.name)] + refs):
            if raw.startswith(("data:","blob:","mailto:","tel:","javascript:","#")):
                continue
            base = prefix + quote(owner)
            parsed = urlsplit(urljoin(base, raw))
            if parsed.netloc != urlsplit(prefix).netloc:
                externals.add(raw)
                continue
            target = unquote(parsed.path.lstrip("/"))
            disk = (root / target).resolve()
            if target not in checked:
                try:
                    with urlopen(prefix + quote(target), timeout=10) as resp:
                        body = resp.read()
                        if not disk.is_relative_to(root):
                            raise ValueError("outside packed tree")
                        if disk.is_file() and sha256(body).hexdigest() != hashfile(disk):
                            raise ValueError("served bytes differ from extracted file")
                        checked[target] = {"http":resp.status,"bytes":len(body),"format":validate_asset(disk,body)}
                except Exception as exc:
                    checked[target] = {"error":str(exc)}
            if "error" in checked[target]:
                bad.append({"from":owner,"target":target,"error":checked[target]["error"]})
            elif disk.is_file() and disk.suffix in (".html",".css"):
                queue.append(disk)
    demos = {}
    gallery_url = prefix + f"_lab/batches/{BATCH}/index.html"
    for project in sorted(root.glob("*"+SUFFIX+"??")):
        slot = project.name[-3:].upper()
        meta = json.loads((project/"project.json").read_text(encoding="utf-8"))
        demo = meta.get("demo")
        target = (project/demo).relative_to(root).as_posix() if demo else None
        published = {unquote(urlsplit(urljoin(gallery_url, u)).path.lstrip("/")) for u in cards.get(slot, [])}
        demos[slot] = {"declared": target, "linked_from_gallery": bool(target and target in published),
                       "http_ok": bool(target and checked.get(target, {}).get("http") == 200)}
    return {"local_targets": checked, "broken":bad, "external_links_not_fetched":sorted(externals),
            "gallery_projects_without_links":[k for k,v in cards.items() if not v],
            "gallery_cards":len(cards),"gallery_demos":demos}


def web_check(root, prefix, pages, chromium, env):
    from playwright.sync_api import sync_playwright
    results = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chromium or shutil.which("chromium"),headless=True,
                                     env=env,args=["--no-sandbox","--disable-dev-shm-usage"])
        try:
            for path in pages:
                name = path.relative_to(root).as_posix()
                ctx = browser.new_context()
                page = ctx.new_page()
                errors, requests = [], set()
                page.on("pageerror", lambda err: errors.append(str(err)))
                page.on("requestfailed", lambda req: errors.append(f"{req.url}: {req.failure}"))
                def response(r):
                    requests.add(unquote(urlsplit(r.url).path))
                    if r.status >= 400:
                        errors.append(f"HTTP {r.status} {r.url}")
                page.on("response",response)
                try:
                    page.goto(prefix + quote(name), wait_until="networkidle", timeout=15000)
                    title = page.title()
                    body = page.locator("body").inner_text().strip()
                    if not title or not body:
                        errors.append("missing title or rendered body")
                    if path.parent.name == BATCH:
                        # Exercise the actual gallery filter and restore full selection.
                        selector = page.locator("#query")
                        selector.fill("P08")
                        filtered = page.locator("article:visible").count()
                        selector.fill("")
                        total = page.locator("article:visible").count()
                        if (filtered,total) != (1,16):
                            errors.append(f"gallery filter returned {filtered}/{total}")
                    results.append({"page":name,"title":title,"text_characters":len(body),"requests":sorted(requests),"errors":errors})
                except Exception as exc:
                    results.append({"page":name,"errors":errors+[str(exc)]})
                finally:
                    ctx.close()
        finally:
            browser.close()
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,default=Path("."))
    p.add_argument("--ref",required=True,help="frozen commit or a local ref resolved once")
    p.add_argument("--out",type=Path,required=True,help="new output directory outside repository")
    p.add_argument("--slots",default="1-16",help="comma-separated ranges, e.g. 1-14 or 15,16")
    p.add_argument("--chromium",default=os.environ.get("CHROMIUM"))
    args = p.parse_args()
    repo,out = args.repo.resolve(), args.out.resolve()
    if out.is_relative_to(repo):
        p.error("choose an output directory outside the source repo")
    out.mkdir(parents=True,exist_ok=False)
    env = os.environ.copy()
    private = out/"runtime"
    private.mkdir()
    env.update(TMPDIR=str(private),XDG_CACHE_HOME=str(private/"cache"),XDG_CONFIG_HOME=str(private/"config"),
               PYTHONDONTWRITEBYTECODE="1",MPLCONFIGDIR=str(private/"matplotlib"),OPENBLAS_NUM_THREADS="1")
    # The Playwright driver uses the parent's temp directory before Chrome launch.
    os.environ.update({k:env[k] for k in ["TMPDIR","XDG_CACHE_HOME","XDG_CONFIG_HOME","PYTHONDONTWRITEBYTECODE","MPLCONFIGDIR"]})
    os.environ["GIT_NO_LAZY_FETCH"] = "1"
    ref = run(["git","-C",str(repo),"rev-parse","--verify",args.ref+"^{commit}"],text=True).stdout.strip()
    names = run(["git","-C",str(repo),"ls-tree","-d","--name-only",ref],text=True).stdout.splitlines()
    projects = sorted(n for n in names if re.fullmatch(r".+"+re.escape(SUFFIX)+r"\d\d",n))
    if len(projects) != 16:
        raise RuntimeError("expected exactly 16 registered project directories")
    batchdir = f"_lab/batches/{BATCH}"
    archive = out/"batch.zip"
    pack_git_blobs(repo, ref, [*projects, batchdir], archive)
    root = out/"tree"
    with ZipFile(archive) as z:
        if z.testzip() or any(Path(n).is_absolute() or ".." in Path(n).parts for n in z.namelist()):
            raise ValueError("invalid ZIP")
        z.extractall(root)
        for member in z.infolist():
            if member.external_attr >> 16 & 0o111:
                (root/member.filename).chmod(0o755)
    initial = {x.relative_to(root).as_posix(): hashfile(x) for x in root.rglob("*") if x.is_file()}
    selected = set()
    for part in args.slots.split(","):
        bounds = list(map(int,part.split("-")))
        selected.update(range(bounds[0], bounds[-1]+1))
    targets = sorted((root/n for n in projects if int(n[-2:]) in selected),key=lambda x:x.name[-2:])
    with ThreadPoolExecutor(max_workers=4) as pool:
        outputs = list(pool.map(lambda item:cli_check(item,out,env),targets))
    result = {"commit":ref,"archive_sha256":hashfile(archive),"archive_bytes":archive.stat().st_size,
              "archived_files":len(initial),"slots":sorted(selected),
              "cli":{p.name[-3:].upper():v for p,v in zip(targets,outputs)}}
    pages = [root/batchdir/"index.html"] + [p/f for p in targets for f in ("index.html","paired.html") if (p/f).is_file()]
    readmes = [p/"README.md" for p in targets] + [root/batchdir/"README.md"]
    server = ThreadingHTTPServer(("127.0.0.1",0),partial(Quiet,directory=str(root)))
    thread = Thread(target=server.serve_forever,daemon=True)
    thread.start()
    prefix = f"http://127.0.0.1:{server.server_port}/"
    try:
        result["links"] = scan(root,prefix,pages,readmes)
        try:
            result["browser"] = web_check(root,prefix,pages,args.chromium,env)
        except Exception as exc:
            result["browser"] = [{"page":"runtime","errors":[str(exc)]}]
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
    final = {x.relative_to(root).as_posix(): hashfile(x) for x in root.rglob("*") if x.is_file()}
    result["extracted_files_changed_by_smoke"] = sorted(k for k in initial.keys()|final.keys() if initial.get(k)!=final.get(k))
    versions = {"python":sys.version.split()[0]}
    for dep in ("numpy","scipy","playwright"):
        try:
            versions[dep] = version(dep)
        except PackageNotFoundError:
            versions[dep] = None
    for dep,flag in (("git","--version"),("node","--version"),("ffmpeg","-version"),("chromium","--version")):
        try:
            versions[dep] = run([args.chromium if dep=="chromium" and args.chromium else dep,flag],text=True).stdout.splitlines()[0]
        except OSError:
            versions[dep] = None
    result["versions"] = versions
    write_json(out/"smoke.json",result)
    command_errors = [slot for slot,cmds in result["cli"].items() if any(not x["ok"] for x in cmds)]
    page_errors = [item["page"] for item in result["browser"] if item["errors"]]
    summary = {"commit":ref,"slot_count":len(targets),"commands":sum(map(len,outputs)),
               "cli_failures":command_errors,"browser_pages":len(result["browser"]),"browser_failures":page_errors,
               "local_targets":len(result["links"]["local_targets"]),"broken_links":result["links"]["broken"],
               "gallery_slots_missing_links":result["links"]["gallery_projects_without_links"],
               "gallery_demo_failures":[slot for slot,demo in result["links"]["gallery_demos"].items()
                                        if not (demo["linked_from_gallery"] and demo["http_ok"])],
               "extracted_files_changed_by_smoke":result["extracted_files_changed_by_smoke"],
               "archive_bytes":result["archive_bytes"],"archive_sha256":result["archive_sha256"]}
    write_json(out/"summary.json",summary)
    print(json.dumps(summary,ensure_ascii=False,indent=2))
    return int(bool(command_errors or page_errors or summary["broken_links"] or summary["gallery_slots_missing_links"] or summary["gallery_demo_failures"] or summary["extracted_files_changed_by_smoke"]))


if __name__ == "__main__":
    raise SystemExit(main())

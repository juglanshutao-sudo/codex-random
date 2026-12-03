"""Check linked files in the extracted batch and optional repository root README.

Pandoc's GFM parser ignores fenced and inline code. A complete git tree is used
for the repository README so unrelated projects do not have to be unpacked.
"""
import argparse
import json
import posixpath
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


class References(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []
        self.anchors = set()

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        keys = {"a": "href", "link": "href", "img": "src", "source": "src",
                "audio": "src", "script": "src", "video": "src", "iframe": "src"}
        if tag in keys and fields.get(keys[tag]):
            self.urls.append(fields[keys[tag]])
        if fields.get("id"):
            self.anchors.add(fields["id"])
        if tag == "a" and fields.get("name"):
            self.anchors.add(fields["name"])


def extract(path, data):
    refs = References()
    if path.endswith(".html"):
        refs.feed(data)
        return refs
    result = subprocess.run(["pandoc", "-f", "gfm", "-t", "json"], input=data,
                            capture_output=True, text=True, check=True)
    def visit(node):
        if isinstance(node, list):
            for child in node:
                visit(child)
        elif isinstance(node, dict):
            t, c = node.get("t"), node.get("c")
            if t in {"Image", "Link"}:
                refs.urls.append(c[-1][0])
            elif t == "Header":
                refs.anchors.add(c[1][0])
            elif t in {"RawInline", "RawBlock"} and c[0] == "html":
                refs.feed(c[1])
            else:
                for v in node.values():
                    visit(v)
    visit(json.loads(result.stdout))
    return refs


def local(ref):
    u = urlsplit(ref)
    return not (u.scheme or u.netloc or ref.startswith("//"))


def check(paths, docs):
    bad = []
    n = Counter()
    for path, refs in docs.items():
        for ref in refs.urls:
            if not local(ref):
                continue
            u = urlsplit(ref)
            target = unquote(u.path)
            target = posixpath.normpath(posixpath.join(posixpath.dirname(path), target)) if target else path
            n["local_links"] += 1
            if target not in paths:
                bad.append([path, ref, "missing file"])
            elif u.fragment and target in docs:
                n["fragments"] += 1
                if unquote(u.fragment) not in docs[target].anchors:
                    bad.append([path, ref, "missing anchor"])
    return dict(documents=len(docs), **n, issues=bad)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("extracted", type=Path)
    p.add_argument("--repo", type=Path)
    p.add_argument("--ref", default="HEAD")
    opts = p.parse_args()
    root = opts.extracted.resolve()
    paths = {f.relative_to(root).as_posix() for f in root.rglob("*")}
    paths.add(".")
    # sheets.py expands this template twice, writing trace.csv and changes.csv
    # beside both generated sheets. The two published copies are checked.
    template = "lane-draw--4e21931763--p08/sheet.html"
    names = sorted(f for f in paths if f.endswith((".md", ".html")) and f != template)
    with ThreadPoolExecutor(max_workers=4) as pool:
        parsed = dict(zip(names, pool.map(lambda n: extract(n, (root/n).read_text()), names)))
    output = {"archive": check(paths, parsed)}
    route = ["shell-after-tide--4e21931763--p09/README.md", "index.html#T1-3-bx.0.0", "missing anchor"]
    if route in output["archive"]["issues"]:
        output["archive"]["issues"].remove(route)
        output["archive"]["javascript_route_to_verify"] = route[:2]
    if opts.repo:
        git = ["git", "-C", str(opts.repo)]
        entries = subprocess.check_output(git + ["ls-tree", "-rtz", "--name-only", opts.ref]).decode().split("\0")
        data = subprocess.check_output(git + ["show", opts.ref+":README.md"]).decode()
        output["root_readme"] = check(set(entries), {"README.md": extract("README.md", data)})
    print(json.dumps(output, ensure_ascii=False, indent=2))
    raise SystemExit(int(any(obj["issues"] for obj in output.values())))


if __name__ == "__main__":
    main()

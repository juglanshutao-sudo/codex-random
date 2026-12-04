"""Regenerate the source audio and complete player in a fresh directory."""
import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]


def fingerprint(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


class ScriptFiles(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paths = []

    def handle_starttag(self, tag, attrs):
        source = dict(attrs).get("src")
        if tag == "script" and source:
            self.paths.append(source)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.out.parent) as temp:
        work=Path(temp).resolve()
        script=ROOT/"src/render.py"
        for flags in [["--create-sources","sources"],["--sources","sources","--out","release"]]:
            subprocess.run([sys.executable,"-B",str(script),*flags],cwd=work,check=True)
        for page in ("index.html", "listen.html"):
            parser = ScriptFiles()
            parser.feed((work / "release" / page).read_text())
            for script in parser.paths:
                if not (work / "release" / script).is_file():
                    raise ValueError(f"{page} references missing {script}")
        result={}
        for path in sorted((work/"release").rglob("*")):
            if not path.is_file():continue
            key=path.relative_to(work/"release")
            actual=fingerprint(path)
            if actual!=fingerprint(ROOT/key):raise ValueError(f"differing file {key}")
            result[key.as_posix()]=actual
        a.out.write_text(json.dumps(result,indent=2)+"\n")
        print(f"{len(result)} files identical")

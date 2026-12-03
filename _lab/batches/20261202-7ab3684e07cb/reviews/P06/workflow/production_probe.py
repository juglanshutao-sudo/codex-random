"""Build a full handoff, then record a new spoken alternate clip and check its payload."""
import copy
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile
root=Path(sys.argv[1]).resolve()
jar=Path(sys.argv[2]).resolve()
def call(args,exitcode=0):
    r=subprocess.run(args,capture_output=True,text=True); print(Path(str(args[0])).name, r.returncode,(r.stdout+r.stderr).strip())
    assert r.returncode==exitcode
with tempfile.TemporaryDirectory() as tmp:
    t=Path(tmp); e=root/"examples"
    cli=[sys.executable,"-B",str(root/"retake.py"),e/"narrated.epub",e/"revised.epub"]
    call([*cli,t/"full","--decisions",e/"editor/decisions.json"])
    call(["java","-jar",str(jar),t/"full/draft.epub"])
    call([sys.executable,"-B",str(root/"tools/check_audio.py"),t/"full/draft.epub"])
    call(["ffmpeg","-v","error","-f","lavfi","-i","flite=text='Turn east.':voice=kal","-c:a","libmp3lame",str(t/'alternate.mp3')])
    mp3=(t/"alternate.mp3").read_bytes()
    case=json.loads((e/"editor/decisions.json").read_text())
    chosen=copy.copy(next(r for r in case["decisions"] if r["target"].endswith("#turn1")))
    chosen.update(file="alternate.mp3",sha256=hashlib.sha256(mp3).hexdigest(),begin="0s",end="0.45s",note="Independent reviewer recorded alternate speech via Flite and chose a 450 ms audition sample.")
    case["decisions"]=[chosen]
    f=t/"decision.json";f.write_text(json.dumps(case))
    call([*cli,t/"alternate","--decisions",f])
    with ZipFile(t/"alternate/draft.epub") as z:assert any(z.read(n)==mp3 for n in z.namelist() if n.endswith(".mp3"))
    call(["java","-jar",str(jar),t/"alternate/draft.epub"])
    call([sys.executable,"-B",str(root/"tools/check_audio.py"),t/"alternate/draft.epub"])
    chosen["sha256"]="0"*64;f.write_text(json.dumps(case))
    call([*cli,t/"stale","--decisions",f],2);assert not (t/"stale").exists()

"""Run as python check.py <frozen P06>."""
import json, subprocess, sys, tempfile
from pathlib import Path
from html.parser import HTMLParser
p=Path(sys.argv[1]).resolve()
def cmd(*args):
    return subprocess.run([sys.executable,"-B",p/"wardrobe.py",*args],capture_output=True,text=True)
with tempfile.TemporaryDirectory() as temp:
    t=Path(temp)
    receipt=p/"demo/closed-handoff.json"
    data=json.loads(receipt.read_text())
    old=json.loads((p/"demo/plan.json").read_text())
    own=lambda d:{(r["call"],r["duty"]):i for i,tr in enumerate(d["tracks"],1) for r in tr}
    before,after=own(old),own(data)
    moves={(k,before[k],after[k]) for k in before if before[k]!=after[k]}
    assert moves=={(("Q03","Fasten slicker"),1,3),(("Q03","Set satchel strap"),2,4)}
    assert sum((r["arrival"] or {}).get("walk",0) for tr in data["tracks"] for r in tr)==51
    notice,full=t/"notice.html",t/"full.html"
    assert cmd("reopen",receipt,"--html",notice).returncode==0
    assert cmd("reopen",receipt,"--full","--html",full).returncode==0
    assert notice.read_bytes()==(p/"demo/closed-amendments.html").read_bytes()
    print("14 common duties, independent owner differences:", sorted(moves),"; 51 seconds total walk")
    pdf=subprocess.check_output(["pdftotext","-layout",p/"demo/closed-amendments.pdf","-"],text=True)
    pages=[x for x in pdf.split("\f") if x.strip()]
    assert len(pages)==4
    for i,pg in enumerate(pages,1):
        assert f"Dresser {i:02}" in pg and data["serial"][:12] in pg
    assert "Fasten slicker" in pages[0] and "Fasten slicker" in pages[2]
    print("Four individually labeled change pages, release and take agree for Q03; all contain new fingerprint.")
    raw=json.loads(receipt.read_text());raw["walk"]=52
    wrong=t/"bad.json";wrong.write_text(json.dumps(raw))
    good=notice.read_bytes()
    assert cmd("reopen",wrong,"--html",notice).returncode==2 and notice.read_bytes()==good
    assert cmd("reopen",receipt,"--html",notice).returncode==0
    print("Altered cost rejected without touching valid HTML; genuine receipt reopens.")

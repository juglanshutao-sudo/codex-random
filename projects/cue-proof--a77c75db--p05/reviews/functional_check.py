"""Run from anywhere with the candidate project directory as argv[1]."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from playwright.sync_api import sync_playwright

project = Path(sys.argv[1]).resolve()

def run(*argv):
    return subprocess.run(argv, capture_output=True, text=True,
                          env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))

def app(*args):
    return run(sys.executable, "-B", str(project / "cueproof.py"), *map(str, args))

def digest(data):
    return hashlib.sha256(data).hexdigest()

def browser_read(vtt):
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which("chromium"), args=["--no-sandbox"])
        page = browser.new_page()
        result = page.evaluate("""text => new Promise((resolve, reject) => {
          const v = document.createElement("video"), t = document.createElement("track");
          t.kind = "subtitles"; t.track.mode = "hidden";
          t.onload = () => resolve(Array.from(t.track.cues, c => [c.id, c.startTime, c.endTime]));
          t.onerror = () => reject("track load error");
          t.src = URL.createObjectURL(new Blob([text], {type: "text/vtt"}));
          document.body.append(v); v.append(t);
        })""", vtt)
        browser.close()
        return result

with tempfile.TemporaryDirectory() as work:
    w = Path(work)
    original = project / "examples" / "edit-export.vtt"
    clean = project / "examples" / "two-speakers.vtt"
    src = w / "original.vtt"
    src.write_bytes(original.read_bytes())
    before = src.read_bytes()
    plan, out = w / "plan.json", w / "approved.vtt"
    findings = app("check", src, "--json")
    assert findings.returncode == 1
    js = json.loads(findings.stdout)
    print("reported", [(row["line"], row["code"]) for row in js["issues"]])
    assert app("plan", src, "-o", plan).returncode == 0
    assert json.loads(plan.read_bytes())["source_sha256"] == digest(before)
    assert app("apply", src, plan, "-o", out).returncode == 0
    assert out.read_bytes() == clean.read_bytes()
    new_report = app("check", out)
    assert new_report.returncode == 0
    parsed = browser_read(out.read_text(encoding="utf-8-sig"))
    print("reopened", len(out.read_bytes()), digest(out.read_bytes()), parsed, new_report.stdout.strip())
    assert parsed == [["id-A",1,4],["id-B",3,4.5]]
    occupied = app("apply", src, plan, "-o", out)
    assert occupied.returncode == 2 and out.read_bytes() == clean.read_bytes()
    src.write_bytes(before + b"\r\n")
    stale = app("apply", src, plan, "-o", w / "stale.vtt")
    assert stale.returncode == 2 and not (w / "stale.vtt").exists()
    src.write_bytes(before)
    assert app("apply", src, plan, "-o", w / "stale.vtt").returncode == 0
    print("occupied/stale/retry", occupied.returncode, stale.returncode, 0)
    edge = w / "edge.vtt"
    vtt = "WEBVTT\n\nfirst-cue\n00:00.000 --> 00:01.000\nfirst\n\nSTYLE\n00:01.000 --> 00:02.000\nstyle id\n\nREGION\n00:02.000 --> 00:03.000\nregion id\n"
    edge.write_text(vtt)
    reference = browser_read(vtt)
    assert reference == [["first-cue",0,1],["STYLE",1,2],["REGION",2,3]]
    observed = app("check", edge, "--json")
    edge.write_text(vtt.replace("00:02.000 --> 00:03.000", "00:02,000-->00:03.000"))
    damaged = app("check", edge, "--json")
    edge_report = json.loads(damaged.stdout)
    print("STYLE/REGION browser",reference,"check",json.loads(observed.stdout)["cues"],
          "damaged",damaged.returncode,edge_report["cues"],edge_report["repairable_lines"])
    if damaged.returncode == 1:
        assert app("plan", edge, "-o", w / "edge.json").returncode == 0
        assert app("apply", edge, w / "edge.json", "-o", w / "edge-repaired.vtt").returncode == 0
        assert (w / "edge-repaired.vtt").read_text() == vtt
    note = vtt.replace("STYLE","NOTE").replace("REGION","NOTE words")
    edge.write_text(note)
    nr = app("check",edge,"--json")
    nj = json.loads(nr.stdout)
    nref = browser_read(note)
    assert nref == [["first-cue",0,1],["NOTE",1,2],["NOTE words",2,3]]
    print("NOTE browser",nref,"check",nr.returncode,nj["cues"],"findings",len(nj["issues"]))
    assert (json.loads(observed.stdout)["cues"],damaged.returncode,edge_report["cues"],edge_report["repairable_lines"]) == (3,1,3,1), "STYLE/REGION recognition"
    assert nj["cues"] == 3 or (nr.returncode == 1 and nj["issues"]), "NOTE ID silently omitted"
    edge.write_text(note.replace("00:02.000 --> 00:03.000","00:02,000-->00:03.000"))
    ambiguous = app("check",edge,"--json")
    ambiguity = json.loads(ambiguous.stdout)
    assert ambiguous.returncode == 1 and ambiguity["repairable_lines"] == 0
    assert any(item["code"] == "note-timing" and item["line"] == 12 for item in ambiguity["issues"])
    assert app("plan",edge,"-o",w/"ambiguous.json").returncode == 0
    assert json.loads((w/"ambiguous.json").read_bytes())["edits"] == []
    assert app("apply",edge,w/"ambiguous.json","-o",w/"ambiguous-copy.vtt").returncode == 0
    assert (w/"ambiguous-copy.vtt").read_bytes() == edge.read_bytes()
    print("ambiguous NOTE line 12",ambiguous.returncode,"zero edits; all bytes preserved")

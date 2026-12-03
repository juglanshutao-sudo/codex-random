"""Exercise the CLI. Pass OpenAAC's pinned spec/samples/simple.obf for upstream replay."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
EX = ROOT/"examples"


def cli(board,log,a,b):
    return subprocess.run([sys.executable,str(ROOT/"replay.py"),*map(str,[board,log,a,b]),"--json"],
                          capture_output=True,text=True)


def write(path,data):
    path.write_text(json.dumps(data))
    return path


with tempfile.TemporaryDirectory() as temp:
    work = Path(temp)
    result = cli(EX/"pause.obf",EX/"log.json",EX/"600.json",EX/"850.json")
    assert result.returncode == 0
    report = json.loads(result.stdout)
    runs = report["simulated_runs"]
    for run,button in zip(runs,["help","again"]):
        edge = run["trials"][0]
        assert edge["selection"]["button"] == button
        assert [e["action"] for e in edge["events"]] == ["lock_row","debounced","select"]
        print("boundary+bounce",run["config"]["name"],edge["selection"],"t",edge["terminal_ms"],"ms")
    assert (runs[0]["trials"][2]["outcome"], runs[1]["trials"][2]["outcome"]) == ("timeout","wrong")
    assert runs[0]["trials"][3]["matches_logged_output"] is None
    print("late press",runs[0]["trials"][2]["outcome"],runs[1]["trials"][2]["outcome"])

    source = Path(sys.argv[1]) if len(sys.argv)>1 else None
    if source:
        assert hashlib.sha256(source.read_bytes()).hexdigest() == "e54d3bf78a59074a66da9a863b4875e22fd51cec5f4790aaa32d396af945a455"
        board = json.loads(source.read_text())
        print("upstream byte-identical OBF",source.stat().st_size,"bytes")
    else:
        board = {"format":"open-board-0.1","id":"inline_images","grid":{"rows":2,"columns":2,"order":[[1,None],[None,2]]},
                 "buttons":[{"id":1,"label":"kids","vocalization":"children"},{"id":2,"label":"cat","vocalization":"feline"}]}
        source = write(work/"equivalent.obf",board)
        print("offline equivalent timing fixture, original images/metadata omitted")
    cfg = json.loads((EX/"600.json").read_text())
    a = write(work/"a.json",dict(cfg,name="A",period_ms=100,debounce_ms=20))
    b = write(work/"b.json",dict(cfg,name="B",period_ms=120,debounce_ms=20))
    t = dict(id="switch",target=2,observed=2,presses_ms=[100,130],end_ms=150)
    log = {"board_id":board["id"],"source":"fabricated timings for review","trials":[t]}
    path = write(work/"log.json",log)
    result = cli(source,path,a,b)
    assert result.returncode == 0
    report = json.loads(result.stdout)
    for run,expected in zip(report["simulated_runs"],["2","1"]):
        trial = run["trials"][0]
        assert trial["selection"]["button"] == expected
        print("OBF numeric IDs",run["config"]["name"],"physical",trial["selection"],"outcome",trial["outcome"])
    print("upstream button 2", {k:board["buttons"][1][k] for k in ["id","label","vocalization"]},
          "labels in report", report["labels"])
    # Keep grid and logs fixed. Convert selected position into an OBF link.
    # 'observed: null' is the tool's documented observation of no emitted word.
    board["buttons"][1]["load_board"] = {"id":"topics","url":"https://example.org/topics.obf"}
    board["buttons"][1]["label"] = "More topics"
    del board["buttons"][1]["vocalization"]
    altered = write(work/"link.obf",board)
    t["observed"]=None
    write(path,log)
    result = cli(altered,path,a,b)
    print("linked cell exit",result.returncode)
    if result.returncode == 0:
        trial = json.loads(result.stdout)["simulated_runs"][0]["trials"][0]
        print("linked cell physical",trial["selection"],"target outcome",trial["outcome"],
              "matches observed no-word",trial["matches_logged_output"])
    else:
        print(result.stderr.strip())

with tempfile.TemporaryDirectory() as tmp:
    log = json.loads((EX/"log.json").read_text())
    for key,pp in (("base",[600,620,1200]),("row -1 ms",[599,620,1200]),("cell -1 ms",[600,620,1199])):
        log["trials"] = [dict(log["trials"][0],presses_ms=pp)]
        path = write(Path(tmp)/"edge.json",log)
        result = cli(EX/"pause.obf", path, EX/"600.json", EX/"850.json")
        assert result.returncode == 0
        trial = json.loads(result.stdout)["simulated_runs"][0]["trials"][0]
        print("independent replay",key,pp,trial["selection"]["button"])

from pathlib import Path
import sys,subprocess,json,tempfile
score_path=Path(sys.argv[1]).resolve()
score=json.loads((score_path/"examples/slipway.json").read_text())
score["division"]=5
score["voices"]=[score["voices"][0]]
with tempfile.TemporaryDirectory() as tmp:
    src=Path(tmp)/"s.json"
    src.write_text(json.dumps(score))
    show=lambda *args:subprocess.run([sys.executable,"-B",str(score_path/"phase.py"),"show",str(src),*args],capture_output=True,text=True)
    second=show("--count","44").stdout.split("Steps 32–43")[-1].splitlines()[-1]
    groups=second.split("r +0")[-1].split()
    print("page starting at 32:",groups)
    assert [len(g) for g in groups]==[3,5,4]
    score["title"]=" "*100+"a"
    src.write_text(json.dumps(score))
    err=show()
    assert err.returncode==2 and "Traceback" not in err.stderr
    print(err.stderr.strip())

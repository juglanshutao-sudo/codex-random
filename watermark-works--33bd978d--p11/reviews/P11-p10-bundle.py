from pathlib import Path
import subprocess,json,tempfile,sys
here=Path(__file__).parent
project=next(here.glob("watermark-works*"))
def run(name,*args):
    return subprocess.run([sys.executable,"-B",str(project/name),*map(str,args)],capture_output=True)
with tempfile.TemporaryDirectory() as td:
    td=Path(td); log=td/"log"; bundle=td/"bundle"; snap=td/"start"
    for raw in ['{"op":"event","key":"x","time":0,"value":true}', '{"op":"event","key":"x","time":0,"value":2,"junk":1}', '{"op":"event","key":"x","time":0,"value":1,"value":2}']:
        log.write_text(raw+'\n{"op":"watermark","time":10}\n')
        assert [run(name,log).returncode for name in ["works.py","oracle.py"]]==[2,2]
    prefix='{"op":"event","key":"x","time":0,"value":3}\n{"op":"watermark","time":10}\n'
    log.write_text(prefix+'{"op":"watermark","time":9}\n')
    assert run("works.py",log,"--through",0,"--bundle",snap).returncode==0
    original=(snap/"state.json").read_bytes()
    failed=run("works.py",log,"--resume",snap/"state.json","--bundle",bundle)
    assert failed.returncode==2 and failed.stdout==b"" and not bundle.exists()
    assert original==(snap/"state.json").read_bytes() and sorted(p.name for p in td.iterdir())==["log","start"]
    log.write_text(prefix+'{"op":"watermark","time":11}\n')
    good=run("works.py",log,"--resume",snap/"state.json","--bundle",bundle)
    assert good.returncode==0 and good.stdout==b""
    assert json.loads((bundle/"output.jsonl").read_bytes())["total"]==3
    assert json.loads((bundle/"state.json").read_text())["state"]["offset"]==3
    again=run("works.py",log,"--resume",snap/"state.json","--bundle",bundle)
    assert again.returncode==2
print("three malformed grammars rejected by both; failed bundle leaves zero stdout/files; corrected retry publishes one pane + offset 3; repeat refuses overwrite")

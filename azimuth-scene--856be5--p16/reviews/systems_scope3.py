"""V3 bundle replay and tampering checks, /root/systems_panel."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

root=Path(__file__).resolve().parents[1]
cmd=[sys.executable,"-B"]
with tempfile.TemporaryDirectory() as dd:
    d=Path(dd)
    project=d/"made";project.mkdir()
    for name in ["dry.wav","bank.json","travel.json"]:
        shutil.copy(root/"demo"/name,project/name)
    shutil.copytree(root/"demo/ir",project/"ir")
    def replay():
        r=subprocess.run([*cmd,str(root/"replay.py"),str(project/"travel.json"),str(project/"out")],capture_output=True)
        print("replay",r.returncode,(r.stdout or r.stderr).decode().strip().replace(chr(10)," "))
        return r.returncode
    build=subprocess.run([*cmd,str(root/"azimuth.py"),str(project/"travel.json"),str(project/"out"),"--block","1337"],capture_output=True)
    assert build.returncode==0,build.stderr
    project=project.rename(d/"relocated")
    assert replay()==0
    out=project/"out";wav=out/"stereo.wav";report=out/"report.json"
    original=wav.read_bytes();changed=bytearray(original);changed[-1]^=1;wav.write_bytes(changed)
    assert replay()==2;wav.write_bytes(original)
    raw=report.read_text();data=json.loads(raw);data["output_frames"]+=1;report.write_text(json.dumps(data))
    assert replay()==2;report.write_text(raw)
    source=project/"dry.wav";source.write_bytes(source.read_bytes()+b"revision")
    assert replay()==2
    # Optional null is still an extra report field. README promises fieldwise verification.
    source.write_bytes((root/"demo/dry.wav").read_bytes())
    data=json.loads(raw);data["unrecorded"]=None;report.write_text(json.dumps(data))
    print("extra null report field:")
    replay()

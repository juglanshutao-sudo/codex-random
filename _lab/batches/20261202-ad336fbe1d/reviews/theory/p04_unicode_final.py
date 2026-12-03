"""Recheck raw certificate, stats, verifier success/error bytes under two stdio codecs."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

project = Path(sys.argv[1]).resolve()
checks = []
with tempfile.TemporaryDirectory() as temp:
    graph, cert = [Path(temp)/name for name in ("graph.json","cert.json")]
    for point in (0xd800,0xdcff,0x1f642):
        edge = chr(point)
        graph.write_text(json.dumps({"n":1,"edges":[dict(id=edge,u=0,v=0,w=0)]}),encoding="ascii")
        for codec in (None,"utf-16"):
            env = os.environ.copy()
            env.pop("PYTHONIOENCODING",None)
            if codec:
                env["PYTHONIOENCODING"] = codec
            def invoke(*args):
                return subprocess.run([sys.executable,"-B",*args],cwd=project,env=env,capture_output=True)
            solved = invoke("solve.py",str(graph),"--stats")
            assert solved.returncode==0
            record = json.loads(solved.stdout.decode("utf8"))
            stats = json.loads(solved.stderr.decode("utf8"))
            assert record["cycle"]==[edge] and record["slack"]=={edge:0}
            assert stats["cyclic_scc_count"]==1
            cert.write_bytes(solved.stdout)
            verified = invoke("verify.py",str(graph),str(cert))
            assert verified.returncode==0 and json.loads(verified.stdout.decode("utf8"))["valid"]
            # Force an error containing a non-scalar code point in the exception.
            quoted = json.dumps(edge)
            cert.write_bytes(("{"+quoted+":0,"+quoted+":1}").encode("ascii"))
            refused = invoke("verify.py",str(graph),str(cert))
            error = json.loads(refused.stderr.decode("utf8"))
            assert refused.returncode==1 and error["valid"] is False and edge in error["error"]
            checks.append(dict(codepoint=hex(point),stdio=codec or "environment_default",
                               cycle_and_slack_ids_restored=True,stats_utf8=True,
                               solve_exit=solved.returncode,verify_exit=verified.returncode,
                               invalid_exit=refused.returncode, error_id_restored=True))
print(json.dumps(checks,indent=2))

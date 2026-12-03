"""Check every handoff group, including mixed status, missing releases, punctuated IDs."""
import csv
import json
import subprocess
import sys
import tempfile
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
root=Path(sys.argv[1]).resolve()
def rows(path):
    with path.open(encoding="utf-8-sig",newline='') as f:return list(csv.DictReader(f))
with tempfile.TemporaryDirectory() as tmp:
    t=Path(tmp)
    inp=rows(root/"examples/readings.csv")
    extra={**inp[4],"observation":"O05,补签|复测","release":"","source":"special field notebook"}
    inp.append(extra)
    with (t/"readings.csv").open("w",newline='') as f:
        writer=csv.DictWriter(f,fieldnames=inp[0].keys());writer.writeheader();writer.writerows(inp)
    for provided in [True,False]:
        out=t/str(provided); e=root/"examples"
        cmd=[sys.executable,"-B",str(root/"well_datum.py"),"--readings",t/"readings.csv","--published",e/"published.csv","--revised",e/"revised.csv","--out",out]
        if provided:cmd+=["--transforms",e/"transforms.csv"]
        p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
        groups=defaultdict(list)
        for line in rows(out/"audit.csv"):groups[(line["release"],line["well"],line["new_datum"])].append(line)
        report=rows(out/"releases.csv")
        assert len(groups)==len(report) and sum(int(g['observations']) for g in report)==len(inp)
        for g in report:
            same=groups[(g["release"],g["well"],g["target_datum"])]
            for status in ['affected','review','unchanged']:
                ids=sorted(r['observation'] for r in same if r['status']==status)
                assert int(g[status])==len(ids)
                if status!='unchanged':assert json.loads(g[status+'_ids_json'])==ids
            amts=[abs(Decimal(r['delta_m'])) for r in same if r['delta_m']]
            assert (Decimal(g['max_abs_delta_m']) if g['max_abs_delta_m'] else None)==(max(amts) if amts else None)
        group=next(g for g in report if g['release']=='')
        print("with tie" if provided else "without tie","groups",len(groups),"total",len(inp),"unassigned batch", group)

"""Reopen real outputs and cross-check against exhaustive coverage and optional xarray."""
import argparse
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
from unittest.mock import patch

import cftime
from netCDF4 import Dataset
import netCDF4
import numpy as np
from cf_seams import audit, read_shard
from specimens import write_slice


def run_cli(args, code):
    proc=subprocess.run([sys.executable,"cf_seams.py",*args],capture_output=True,text=True)
    if proc.returncode!=code:
        raise AssertionError(proc.stderr+proc.stdout)
    print(proc.stdout.rstrip())


def read_trace(path):
    trace=[]
    class WrappedVar:
        def __init__(self,var):
            self.var=var
        def __getitem__(self,key):
            trace.append(self.var.name)
            assert self.var.name in {"time","edges"}, "unexpected payload read"
            return self.var[key]
        def __len__(self):
            return len(self.var)
        def __getattr__(self,k):
            return getattr(self.var,k)
    class Reader:
        def __init__(self,*args):
            self.ds=Dataset(*args)
        def __enter__(self):
            return self
        def __exit__(self,*args):
            self.ds.close()
        @property
        def variables(self):
            return {k:WrappedVar(v) for k,v in self.ds.variables.items()}
        def __getattr__(self,k):
            return getattr(self.ds,k)
    with patch("cf_seams.Dataset",Reader):
        read_shard(path,"time")
    print("Observed variable-array reads",dict(Counter(trace)))


def compare_integer_cells():
    rng=random.Random(907)
    compared=0
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        for case in range(100):
            expected={}
            paths=[]
            for i in range(rng.randint(2,7)):
                path=folder/f"{i}.nc"
                left=rng.randrange(12)
                right=rng.randrange(left+1,16)
                write_slice(path,[(left+right)/2],[[left,right]])
                expected[(str(path),0)]=(left,right)
                paths.append(path)
            spans=audit(paths)["groups"][0]["coverage"]
            decoded={}
            for entry in spans:
                lo=int(entry["start"].split("T")[1][:2])
                hi=int(entry["end"].split("T")[1][:2])
                for hour in range(lo,hi):
                    assert hour not in decoded
                    decoded[hour]=set(entry["sources"])
            low=min(a for a,b in expected.values())
            high=max(b for a,b in expected.values())
            for hour in range(low,high):
                oracle={s for s,(a,b) in expected.items() if a<=hour+.5<b}
                assert decoded[hour]==oracle,(case,hour,oracle,decoded[hour])
                compared+=1
    print(f"Independent midpoint oracle: 100 serialized multi-file cases, {compared} hourly cells matched")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--xarray",action="store_true")
    parser.add_argument("--full-air",type=Path)
    args=parser.parse_args()
    print(f"Python {sys.version.split()[0]}, netCDF4 {netCDF4.__version__}, cftime {cftime.__version__}, NumPy {np.__version__}")
    files=["examples/air-south.nc","examples/air-north.nc"]
    run_cli(["--step-seconds","21600","--json","evidence/air-order.json",*files],0)
    air=json.loads(Path("evidence/air-order.json").read_text())
    sorted_times=[r["time"] for r in air["groups"][0]["rows"]]
    assert len(sorted_times)==8 and sorted_times[0]=="2013-01-01T00:00:00"
    assert sorted_times[-1]=="2013-01-02T18:00:00"
    with ExitStack() as stack:
        inputs={f:stack.enter_context(Dataset(f)) for f in files}
        actual=[round(float(inputs[f]["air"][i]),2) for f,i in air["safe_order"]]
    assert actual==[241.2,242.1,242.3,241.89,243.2,244.1,243.3,243.8]
    print("Reopened evidence; ordered NOAA temperatures (K):",actual)
    run_cli(["--json","evidence/nested.json","examples/blue.nc","examples/red.nc","examples/inset.nc"],1)
    nested=json.loads(Path("evidence/nested.json").read_text())
    conflicts=[i for i in nested["groups"][0]["coverage"] if i["kind"]=="overlap"]
    assert len(conflicts)==1 and conflicts[0]["sources"]==[["examples/inset.nc",0],["examples/red.nc",1]]
    read_trace(Path("examples/blue.nc"))
    compare_integer_cells()
    if args.xarray:
        import xarray as xr
        with ExitStack() as stack:
            datasets=[stack.enter_context(xr.open_dataset(p)) for p in files]
            ds=xr.combine_by_coords(datasets,combine_attrs="drop_conflicts")
            independent=[np.datetime_as_string(t,unit="s") for t in ds.time.values]
            assert independent==sorted_times
            assert list(np.around(ds.air.values,2))==actual
        print(f"xarray {xr.__version__}: 8/8 physical times and temperatures match; conflicting global history dropped for this comparison")
    if args.full_air:
        report=audit([args.full_air],step=21600*1000000)
        assert report["status"]=="ordered"
        rows=report["groups"][0]["rows"]
        assert len(rows)==2920 and report["files"][0]["variables_read"]==["time"]
        print(f"Complete upstream file: {len(rows)} ordered timestamps, {rows[0]['time']} to {rows[-1]['time']}; read time only.")
if __name__=="__main__":
    main()

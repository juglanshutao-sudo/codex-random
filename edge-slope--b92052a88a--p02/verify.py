"""Acceptance entry point. Re-run the CLI and the frozen study in scratch space."""
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np

from slope import curve, design_curve, local, risk, secant
from tools.review_scales import collect

HERE = Path(__file__).resolve().parent


def command(*args, ok=True):
    r = subprocess.run([sys.executable,"-B","edge_slope.py",*map(str,args)],cwd=HERE,
                       capture_output=True,text=True)
    assert (r.returncode==0)==ok, (r.returncode,r.stderr)
    return r.stdout if ok else r.stderr


def compare_rows(a, b):
    with a.open() as fa, b.open() as fb:
        first, second = list(csv.DictReader(fa)), list(csv.DictReader(fb))
    assert len(first)==len(second)
    for row1,row2 in zip(first,second):
        assert row1.keys()==row2.keys()
        for key,val in row1.items():
            other = row2[key]
            if val==other:
                continue
            np.testing.assert_allclose(float(val),float(other),rtol=1e-10,atol=1e-12)


def main():
    for a in (1.,.55):
        x = design_curve(a)
        for target in (0.,.5,1.):
            for p in (1,2):
                fit = local(x,target,p,k=9)
                d = x-target
                for order in range(p+1):
                    np.testing.assert_allclose(fit.weights @ d**order, float(order==1),atol=2e-13)
                y = 3 + 2*d + (4*d**2 if p==2 else 0.)
                np.testing.assert_allclose(fit.estimate(y),2.,atol=1e-13)
                # For Gaussian observations, subtracting the analytically computed
                # bias at the chosen target must recover its known derivative.
                actual = .24+2.8*(target-1)+1.05*(target-1)**2
                metrics = risk(fit,curve(x),actual,.08)
                np.testing.assert_allclose(fit.estimate(curve(x))-metrics["bias"],actual)
    print("PASS  polynomial identities and both endpoints")
    assert abs(secant([0,0,1,1],0).estimate([0,2,2,4])-2.)<1e-14

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        output = tmp/"fit.json"
        command("fit","examples/crc-latency.csv","--target",1024,"--radius",600,"--noise-from-replicates","--out",output)
        r = json.loads(output.read_text())
        saved = json.loads((HERE/"evidence/measured-fit.json").read_text())
        assert r["sample_count"]==165
        for new,old in zip(r["methods"],saved["methods"]):
            assert new["status"]=="ok" and new["nominal_sd"] is None
            np.testing.assert_allclose(new["slope"],old["slope"],rtol=1e-10,atol=1e-13)
            assert new["replicate_uncertainty"]["status"]=="ok"
            np.testing.assert_allclose(new["replicate_uncertainty"]["estimated_sd"],
                                       old["replicate_uncertainty"]["estimated_sd"])
        sample = tmp/"pairs.csv"
        sample.write_text("x,y\n0,1\n1,3\n2,5\n3,7\n")
        report = json.loads(command("fit",sample,"--target",3,"--k",3,"--sigma",.15))
        assert [r["status"] for r in report["methods"]]==["ok","unavailable","ok"]
        assert abs(report["methods"][0]["slope"]-2.)<1e-12
        assert "domain" in command("fit",sample,"--target",4,"--k",3,ok=False)
        missing = json.loads(command("fit",sample,"--target",3,"--k",3,"--noise-from-replicates"))
        assert missing["methods"][0]["replicate_uncertainty"]["status"]=="unavailable"
        sample.write_text("x,y\n0,-1\n0,1\n2,0\n2,4\n")
        ref = json.loads(command("fit",sample,"--target",2,"--radius",3,"--noise-from-replicates"))
        # secant using two replicate means, Var = (2/2 + 8/2) / 2²
        sd = ref["methods"][2]["replicate_uncertainty"]["estimated_sd"]
        np.testing.assert_allclose(sd,np.sqrt(1.25))
        sample.write_text("x,y\n0,1\n1,nan\n")
        assert "row 3" in command("fit",sample,"--target",1,"--k",2,ok=False)
        print("PASS  measured CSV, replicate sites, partial-rank report and malformed input")

        scale_rows = collect(HERE)
        assert len(scale_rows)==18 and all(r["replay_pass"] for r in scale_rows)
        print("PASS  18 scale/replicate cases and independent replicate variance identity")
        summary=json.loads(command("study","--out",tmp/"study"))
        assert summary["cells"]==summary["sign_checks_passed"]==360
        assert summary["draws"]==8192
        # Verify the registered test's result, including a possible negative result.
        with (tmp/"study/results.csv").open() as f:
            rows=list(csv.DictReader(f))
        primary={(r["method"],float(r["sigma"])):float(r["mse"]) for r in rows
                 if r["band"]=="k9" and float(r["a"])==.55 and float(r["target"])==1}
        assert summary["quadratic_better_low"]==(primary["local-2",.005]<primary["local-1",.005])
        assert summary["linear_better_high"]==(primary["local-1",.25]<primary["local-2",.25])
        for r in rows:
            sd, b = float(r["sd"]),float(r["bias"])
            assert abs(float(r["mc_oracle_bias"])) <= 5*sd/np.sqrt(8192)+1e-12
            # Heterogeneous noncentral-normal squared errors have this MC mean SE.
            se=np.sqrt((2*sd**4+4*b*b*sd*sd)/8192)
            assert abs(float(r["mc_mse"])-float(r["mse"])) <= 5*se+1e-11
        cross=summary["post_review_sparse_endpoint_iid_crossover_sigma"]
        assert abs(cross-.03806119189256828)<1e-12
        with (tmp/"study/common-shift.csv").open() as f:
            alternative=list(csv.DictReader(f))
        assert len(alternative)==3
        for row in alternative:
            np.testing.assert_allclose(float(row["common_shift_mc_mse"]),float(row["common_shift_analytic_mse"]),atol=1e-14)
        print("PASS  fixed-design MSE crossover and shared-offset counterexample")
        for name in ("observations.csv","results.csv","weights.csv","failure-cases.csv","common-shift.csv"):
            compare_rows(HERE/"evidence/study"/name,tmp/"study"/name)
        probe=subprocess.run([sys.executable,"-B","probe.py"],cwd=HERE,check=True,capture_output=True)
        (tmp/"probe.csv").write_bytes(probe.stdout)
        compare_rows(HERE/"evidence/v0-probe.csv",tmp/"probe.csv")
        assert (HERE/"evidence/edge-risk.png").read_bytes().startswith(b"\x89PNG")
        print("PASS  360 analytic / direct-refit sign and MSE checks; oracle bias; archived samples and weights")


if __name__ == "__main__":
    main()

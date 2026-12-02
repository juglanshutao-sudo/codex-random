"""Run deterministic offline checks from any working directory."""
from fractions import Fraction
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
def run(script, *args, status=0):
    proc = subprocess.run([sys.executable, script, *args], cwd=HERE, capture_output=True, text=True)
    assert proc.returncode == status, (proc.returncode, proc.stderr)
    assert "PRIVATE" not in proc.stdout + proc.stderr
    assert "Traceback" not in proc.stderr
    return proc.stdout if status == 0 else proc.stderr

def verify():
    print(run("v0_probe.py").strip())
    files = ("examples/sequential.har", "examples/parallel.har")
    report = run("clockhar.py", "compare", *files)
    raw = run("clockhar.py", "compare", *files, "--json")
    assert report == (HERE/"evidence/browser.txt").read_text()
    assert json.loads(raw) == json.loads((HERE/"evidence/browser.json").read_text())
    observed = json.loads(raw)
    for side in ("baseline", "candidate"):
        d = observed[side]
        assert d["used"] == 4 and d["excluded"] == 0
        assert sum(d["histogram"].values()) == d["metrics"]["span"]
        assert sum(int(k)*v for k,v in d["histogram"].items()) == d["metrics"]["cumulative_request"]
        assert d["metrics"]["busy"] + d["metrics"]["idle"] == d["metrics"]["span"]
    delta = observed["candidate_minus_baseline"]
    assert sum(delta["span_components"].values()) == delta["metrics"]["span"]
    assert delta["phase_coverage"]["wait"]["complete_delta"] == -3954000
    assert delta["phase_coverage"]["blocked"]["complete_delta"] is None
    assert observed["candidate"]["peak"] > observed["baseline"]["peak"]
    print("PASS frozen browser HAR text/JSON, four requests per run, conservation and observed peak increase")
    with TemporaryDirectory() as td:
        path = Path(td)/"PRIVATE.har"
        def save(entries, pages=None):
            log = {"version":"1.2", "entries":entries}
            if pages is not None:
                log["pages"] = pages
            path.write_text(json.dumps({"log":log}))
        def check(*args, status=0):
            return run("clockhar.py","compare",str(path),str(path),*args,status=status)
        cases = ["0.0000004999999999999999999999999999999", "0.0000005",
                 "0.000000500000000000000000000000000001", "0.00000149999999999999999999999999",
                 "0.0000015", "0.00000150000000000000000000000001", "0.0000025",
                 "999999999999999999.99999850000000000000000001", "1e-2000"]
        for token in cases:
            path.write_text('{"log":{"version":"1.2","entries":[{"startedDateTime":"2026-01-01T00:00:00Z",'
                            '"time":' + token + ',"timings":{"wait":' + token + '}}]}}')
            out = json.loads(check("--strict","--json"))["baseline"]
            expected = round(Fraction(token) * 1000000)
            assert out["metrics"]["span"] == out["phases"]["wait"]["sum"] == expected
        print("PASS 9 exact Fraction boundary comparisons through CLI interval and phase paths")
        common = {"startedDateTime":"2021-01-05T00:00:00.000000001Z","time":10,
                  "request":{"url":"PRIVATE"},"timings":{"connect":5,"ssl":3,"send":0,"receive":-1,"wait":"PRIVATE"}}
        starts = [common, {**common,"startedDateTime":"2021-01-05T01:00:00.005000001+01:00"}]
        save(starts)
        d = json.loads(check("--json"))["baseline"]
        assert d["metrics"]["busy"] == 15000000 and d["histogram"] == {"1":10000000,"2":5000000}
        assert d["phases"]["connect"]["sum"] == 10000000 and d["phases"]["ssl"]["sum"] == 6000000
        assert d["phases"]["receive"]["unavailable"] == 2 and d["phases"]["wait"]["invalid"] == 2
        print("PASS timezone equivalence, overlap, nested SSL and missing/invalid phase coverage")
        save([{**common, "time":0}, {**common, "time":True}, {"time":5}])
        d = json.loads(check("--json"))["baseline"]
        assert d["excluded"] == 2 and d["zero_duration"] == 1 and d["peak"] == 0
        assert d["metrics"]["span"] == 0 and len(d["interval_issues"]) == 2
        assert "strict" in check("--strict",status=2)
        save([{**common,"pageref":"PRIVATE1"}, {**common,"time":3}], [{"id":"PRIVATE1"},{"id":"PRIVATE2"}])
        assert run("clockhar.py","pages",str(path)).splitlines() == ["1 referenced 1 entries","2 referenced 0 entries","3 unassigned 1 entries"]
        assert "multiple groups" in check(status=2)
        assert "no usable" in check("--baseline-page","2",status=2)
        assert "outside" in check("--baseline-page","4",status=2)
        d = json.loads(check("--baseline-page","1","--candidate-page","3","--json"))
        assert d["candidate_minus_baseline"]["metrics"]["span"] == -7000000
        print("PASS zero-only groups, invalid interval coverage, strict failure and independent group selection")
        save([{"time":1,"startedDateTime":"2021-01-05T00:00:00"}])
        assert "no usable" in check(status=2)
        for bad in ("{PRIVATE", '{"log":null}', '{"log":{"version":"1.2","entries":{}}}', '{"log":{"version":"1.2","entries":[true]}}'):
            path.write_text(bad)
            check(status=2)
        path.unlink()
        check(status=2)
        print("PASS malformed and missing files, timestamps, shape errors and opaque diagnostics")
        save([{**common,"pageref":"a","timings":{"wait":1}}, {**common,"pageref":"a","timings":{}},
              {**common,"pageref":"b","timings":{"wait":2}}])
        delta = json.loads(check("--baseline-page","1","--candidate-page","2","--json"))["candidate_minus_baseline"]
        assert delta["known_phase_sums"]["wait"] == 1000000
        assert delta["phase_coverage"]["wait"] == dict(baseline_known=1, baseline_selected=2,
                candidate_known=1,candidate_selected=1,complete=False,complete_delta=None)
    assert run("paired.py") == (HERE/"evidence/paired.txt").read_text()
    print("PASS unequal phase coverage and two-clock attribution replay")
    print("PASS all verification")

if __name__ == "__main__":
    verify()

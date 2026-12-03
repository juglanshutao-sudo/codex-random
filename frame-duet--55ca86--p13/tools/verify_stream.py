"""Exercise live pipes, error prefixes, atomic writes, and isolated Linux process RSS."""
import hashlib
import json
from pathlib import Path
import selectors
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
CLI = [sys.executable,str(ROOT/"duet.py")]
SCORE = ROOT/"examples/score-v1.json"
RUNTIME_MEASURE = """
import atexit, json, runpy, sys
from pathlib import Path
def report():
    lines = Path("/proc/self/status").read_text().splitlines()
    peak = next(int(line.split()[1]) for line in lines if line.startswith("VmHWM:"))
    print(json.dumps({"peak_rss_KiB":peak}), file=sys.stderr)
atexit.register(report)
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""

def live_pipe():
    cmd = [*CLI,"inspect",SCORE,"-","--jsonl"]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                          bufsize=0) as proc:
        try:
            proc.stdin.write(bytes.fromhex("00e7"))
            proc.stdin.flush()
            with selectors.DefaultSelector() as events:
                events.register(proc.stdout,selectors.EVENT_READ)
                assert events.select(timeout=8), "first frame did not flush before EOF"
                frame = json.loads(proc.stdout.readline())
            assert proc.poll() is None and frame["end"]==2 and frame["value"]["vendor"]=="e7"
            proc.stdin.write(bytes.fromhex("020100"))
            proc.stdin.close()
            rc = proc.wait(timeout=8)
            assert rc==1 and proc.stdout.read()==b""
            error = json.loads(proc.stderr.read())
            assert error["code"]=="truncated" and error["path"]=="$.body.notes[0].delta" and error["offset"]==5
        finally:
            if proc.poll() is None:
                proc.kill()
    return dict(first_frame_before_eof=frame,exit_code=rc,trailing_error=error)

def main():
    results = {"live_pipe":live_pipe()}
    stream = (ROOT/"examples/pocket.score").read_bytes()
    result = subprocess.run([*CLI,"inspect",SCORE,"-","--jsonl","--chunk","4096"],input=stream+b"\xff",
                            capture_output=True)
    rows = [json.loads(line) for line in result.stdout.splitlines()]
    trace = json.loads((ROOT/"demo/field-trace.json").read_bytes())
    assert rows == trace
    assert result.returncode==1 and json.loads(result.stderr)["offset"]==25
    assert result.stdout==(ROOT/"demo/v3/score-trace.jsonl").read_bytes()
    results["valid_prefix_in_same_chunk"] = dict(frames=len(rows), exit_code=result.returncode,
                                                 error=json.loads(result.stderr))
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        out = folder/"roundtrip.phdr"
        values = (ROOT/"demo/v3/presets-values.jsonl").read_bytes()
        src = ROOT/"data/presets.phdr"
        cmd = [*CLI,"encode",ROOT/"examples/sf2-phdr.json","-",out,"--jsonl"]
        p = subprocess.run(cmd,input=values,capture_output=True,check=True)
        assert json.loads(p.stdout)=={"frames":8,"bytes":304} and out.read_bytes()==src.read_bytes()
        reopened = subprocess.run([*CLI,"inspect",ROOT/"examples/sf2-phdr.json",out,"--jsonl","--values","--chunk","1"],
                                  capture_output=True,check=True)
        assert reopened.stdout==values
        bad = subprocess.run(cmd,input=values+b'{"bank":7, "bank":2}\n',capture_output=True)
        assert bad.returncode==1 and "line 9" in json.loads(bad.stderr)["error"]
        assert out.read_bytes()==src.read_bytes() and not list(folder.glob(".frame-duet-*"))
        results["real_presets"] = dict(frames=8,bytes=304,sha256=hashlib.sha256(out.read_bytes()).hexdigest(),
                                       reopen_equal=True, failed_write=json.loads(bad.stderr),prior_file_preserved=True)
        empty = subprocess.run([*CLI,"inspect",SCORE,"-","--jsonl"],input=b"",capture_output=True,check=True)
        assert empty.stdout == b""
        measures = []
        for count in (512, 32768):
            capture = folder/f"capture-{count}.bin"
            capture.write_bytes(bytes.fromhex("00e7")*count)
            for mode in ("array", "jsonl"):
                output = folder/"output"
                command=[sys.executable,"-c",RUNTIME_MEASURE,str(ROOT/"duet.py"),
                         "inspect",SCORE,capture,"--chunk","4096"]
                if mode=="jsonl":
                    command.append("--jsonl")
                with output.open("wb") as sink:
                    start = time.perf_counter()
                    proc = subprocess.run(command,stdout=sink,stderr=subprocess.PIPE,check=True)
                    elapsed = time.perf_counter()-start
                if mode=="jsonl":
                    with output.open("rb") as f:
                        decoded_count=0
                        for decoded_count,line in enumerate(f,1):
                            row=json.loads(line)
                            assert (row["start"],row["end"])==(2*decoded_count-2,2*decoded_count)
                else:
                    with output.open() as f:
                        rows=json.load(f)
                    decoded_count=len(rows)
                    assert rows[0]["start"]==0 and rows[-1]["end"]==2*count
                    del rows
                assert decoded_count == count
                measures.append({"frames":count,"format":mode,"chunk":4096,
                                 "input_bytes":capture.stat().st_size,"output_bytes":output.stat().st_size,
                                 "elapsed_seconds":round(elapsed,4),**json.loads(proc.stderr)})
        results["process_measurements"] = measures
    print(json.dumps(results, indent=2))

if __name__ == "__main__":
    if not sys.platform.startswith("linux"):
        sys.exit("Linux required for pipe timing and peak RSS in KiB")
    main()

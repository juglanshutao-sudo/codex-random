"""Link kept code and stale rows at zero, verify audit against program headers and LLVM rows."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

project = Path(sys.argv[1]).resolve()
source = "int dead(int x) { return x * 3; }\nint kept(int x) { return x + 7; }\n"

def run(*args, full=True):
    print("$", *args)
    result = subprocess.check_output(args, text=True)
    if full:
        print(result.rstrip())
    return result

with tempfile.TemporaryDirectory() as temporary:
    work = Path(temporary)
    path = work / "both.c"
    path.write_text(source)
    for cc in ("gcc", "clang"):
        elf = work / cc
        run(cc, "-gdwarf-5", "-O0", "-fno-pie", "-ffunction-sections", "-c", path, "-o", work/"both.o")
        run("ld", "-Ttext=0", "--gc-sections", "-e", "kept", work/"both.o", "-o", elf)
        symbols = run("nm", "-n", elf)
        assert " T kept" in symbols and " T dead" not in symbols
        phdrs = run("readelf", "-Wl", elf)
        header = next(l.split() for l in phdrs.splitlines() if "LOAD" in l and "R E" in l)
        lo, hi = int(header[2], 16), int(header[2],16) + int(header[4],16)
        assert lo == 0
        rows = run("llvm-dwarfdump", "--debug-line", elf, full=False)
        rows = [l.split() for l in rows.splitlines() if l.startswith("0x")]
        print("LLVM rows", rows)
        spans = [(int(a[0],16),int(b[0],16),int(a[1])) for a,b in zip(rows,rows[1:])
                 if "end_sequence" not in a]
        inspect = [sys.executable, "-B", project/"line_interval.py"]
        docs = [json.loads(x) for x in run(*inspect, "audit", elf).splitlines()]
        queries = [json.loads(x) for x in run(*inspect, "query", elf,
                   *[hex(x) for x in range(hi+3)]).splitlines()]
        for i,q in enumerate(queries):
            expected = sorted(line for start,end,line in spans if lo<=i<hi and start<=i<end)
            assert sorted(m["line"] for m in q["matches"]) == expected
            overlaps = [r for r in docs if r["record"]=="overlap" and int(r["start"],16)<=i<int(r["end"],16)]
            assert bool(overlaps) == (len(expected)>1)
            if overlaps:
                assert sorted(s["line"] for s in overlaps[0]["sources"]) == expected
        assert queries[0]["status"] == "ambiguous" and queries[hi]["status"] == "unmapped"
        print("PASS", cc, len(queries), "addresses", sum(r["record"]=="overlap" for r in docs), "overlaps")

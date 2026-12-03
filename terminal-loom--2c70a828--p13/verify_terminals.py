"""Run fresh processes per TERM to avoid ncurses' process-global setupterm cache."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from inspect_trace import compare, locate, rows


def check():
    here = Path(__file__).resolve().parent
    oracle = ("import curses,sys; t,c,*args=sys.argv[1:]; curses.setupterm(t,1); "
              "sys.stdout.buffer.write(curses.tparm(curses.tigetstr(c),*map(int,args)))")
    result = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        colors = {}
        for term, cap, args in [
            ("vt100", "cup", [2, 9]), ("linux", "cup", [37, 41]),
            ("screen-256color", "setaf", [196]), ("xterm-256color", "setaf", [7]),
            ("xterm-256color", "setaf", [8]), ("xterm-256color", "setaf", [16]),
        ]:
            trace, out = root / "steps", root / "cap"
            params = list(map(str, args))
            subprocess.run([sys.executable, "-B", str(here / "run.py"), "--cap", cap, "--term", term,
                            "--trace", str(trace), "--out", str(out), *params], check=True, capture_output=True)
            expanded = subprocess.check_output([sys.executable, "-c", oracle, term, cap, *params])
            device = subprocess.check_output(["tput", "-T", term, cap, *params])
            events, data = rows(trace)
            assert data == out.read_bytes() == expanded
            for i in range(len(data)):
                hit = locate(events, data, i)
                pos = i - hit["instruction"]["output_start"]
                assert bytes.fromhex(hit["instruction"]["emitted"])[pos] == data[i]
            result.append({"term": term, "cap": cap, "args": args, "expanded": expanded.hex(),
                           "tput": device.hex(), "events": len(events), "all_bytes_located": len(data)})
            if term == "xterm-256color":
                colors[args[0]] = (events, data)
        report = compare(colors[7], colors[16])
        assert report["first_route_divergence"]["kind"] == "branch"
        assert report["first_output_difference"] == 3
        assert compare(colors[8], colors[8])["first_output_difference"] is None
        path = root / "bad.jsonl"
        path.write_text(json.dumps(colors[7][0][1]) + "\n")
        try:
            rows(path)
        except ValueError as exc:
            assert "broken offset chain" in str(exc)
        else:
            raise AssertionError("damaged chain accepted")
        return {"terms": result, "color7_vs_16": report}


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))

"""Independent ncurses command oracle, exact fixtures, and failure-path checks."""
import curses
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from loom import Fault, expand

HERE = Path(__file__).resolve().parent


def check():
    term = "xterm-256color"
    curses.setupterm(term, 1)
    cases = {
        "cup": [[r, c] for r in [0, 23, 47] for c in [0, 79, 131]],
        "setaf": [[n] for n in [0, 7, 8, 15, 16, 17, 128, 255]],
        "setab": [[n] for n in [0, 7, 8, 15, 16, 17, 128, 255]],
        "sgr": [[0] * 9, [1] * 9, [0, 0, 1, 0, 1, 0, 0, 0, 1]],
        "initc": [[7, 1000, 500, 0], [128, 127, 432, 999]],
    }
    oracle = []
    for cap, args in cases.items():
        program = curses.tigetstr(cap)
        for params in args:
            expected = subprocess.check_output(["tput", "-T", term, cap, *map(str, params)])
            result = expand(program, params)
            assert result == expected, (cap, params, result, expected)
            oracle.append([cap, params, result.hex()])
    differential = 0
    for n in (-127, -1, 0, 2, 17, 129, 999):
        for spec in (b"%d", b"%:6.3d", b"%x", b"%#.5o", b"%: 7d", b"%2.2X", b"%:07d"):
            program = b"%p1" + spec
            assert expand(program, [n]) == curses.tparm(program, n), (n, spec)
            differential += 1
    nested = b"%?%p1%t%?%p2%tA%eB%;%e%p2%tC%eD%;"
    assert [expand(nested, [a, b]) for a, b in [(1, 1), (1, 0), (0, 1), (0, 0)]] == [b"A", b"B", b"C", b"D"]
    assert expand(b"%p1%l%d|%p1%:-7.2s", [b"fish"]) == b"4|fi     "
    assert expand(b"%p1%{2}%/%d,%p1%{2}%m%d", [-3]) == b"-1,-1"
    assert expand(b"%i%i%p1%d;%p2%d", [4, 7]) == b"5;8"
    assert expand(b"%{0}%c%{255}%c%%") == b"\x80\xff%"
    ctx = {}
    expand(b"%p1%PA%p2%Pa", [8, 9], context=ctx)
    assert expand(b"%gA%d%ga%d", context=ctx) == b"80"
    errors = []
    for prog, args, offset in [(b"%?", [], 0), (b"abc%t", [], 3),
                              (b"%?%p1%;", [0], 5), (b"%p1%d", [b"3"], 3),
                              (b"x%+", [], 1), (b"%p1%l", [1], 3),
                              (b"a%{x}", [], 1), (b"%p1%:10000d", [1], 3)]:
        try:
            expand(prog, args)
            raise AssertionError(prog)
        except Fault as exc:
            assert exc.offset == offset, (prog, exc.offset)
            errors.append(str(exc))
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        trace, out = root / "steps", root / "out"
        base = [sys.executable, "-B", str(HERE / "run.py"), "--out", str(out), "--trace", str(trace)]
        subprocess.run(base + ["--file", str(HERE / "examples" / "label.ti"), "s:fish", "127"], check=True, capture_output=True)
        assert out.read_bytes() == b"short:[fish        ] 007f\n"
        steps = [json.loads(line) for line in trace.read_text().splitlines()]
        assert any(s["op"] == "t" and s["next"] > s["offset"] + 2 for s in steps)
        before = out.read_bytes(), trace.read_bytes()
        for other, stdin in [(["--source", "%p1%d", "s:no"], ""), (["--step", "--source", "%{2}%d"], "q\n")]:
            proc = subprocess.run(base + other, input=stdin, capture_output=True, text=True)
            assert proc.returncode == 2 and (out.read_bytes(), trace.read_bytes()) == before
        bad = subprocess.run(base + ["--cap", "not_a_cap"], capture_output=True)
        assert bad.returncode and b"unavailable" in bad.stderr
    return {"tput_version": subprocess.check_output(["tput", "-V"], text=True).strip(),
            "byte_exact_tput_cases": oracle, "format_differentials": differential,
            "error_offset_cases": errors, "nested_paths": 4, "cli_failure_preserves_outputs": True}


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))

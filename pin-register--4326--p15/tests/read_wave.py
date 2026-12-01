"""Independent interoperability check; needs PyVCD 0.4.1; imports no simulator code."""
import csv
from pathlib import Path
import sys
from vcd.reader import TokenKind, tokenize


def verify(trace_path, wave_path):
    with open(trace_path, newline="", encoding="utf-8") as stream:
        trace = list(csv.DictReader(stream))
    assert trace
    expected_names = set(trace[0]) - {"time_ns", "tick", "phase"} | {"clk"}
    names, current, observed = {}, {}, {}
    t = 0
    scale = None
    with open(wave_path, "rb") as stream:
        for token in tokenize(stream):
            if token.kind == TokenKind.TIMESCALE:
                scale = token.timescale.magnitude.value, token.timescale.unit.value
            elif token.kind == TokenKind.VAR:
                v = token.var
                assert v.size == 1 and v.id_code not in names and v.reference not in names.values()
                names[v.id_code] = v.reference
            elif token.kind == TokenKind.CHANGE_TIME:
                if current:
                    observed[t] = dict(current)
                t = token.time_change
            elif token.kind == TokenKind.CHANGE_SCALAR:
                v = token.scalar_change
                current[names[v.id_code]] = v.value
    observed[t] = dict(current)
    assert scale == (1, "ns") and set(names.values()) == expected_names
    assert sorted(observed) == list(range(0, (len(trace)+1)*5, 5))
    for row in trace:
        expected = {n: row[n] for n in expected_names - {"clk"}}
        expected["clk"] = str(int(row["phase"] == "after"))
        assert observed[int(row["time_ns"])] == expected, row
    last = observed[int(trace[-1]["time_ns"])] | {"clk":"0"}
    assert observed[t] == last
    print(f"{Path(wave_path).name}: {len(names)} signals, {len(trace)} phases, final fall {t} ns; matched")


if __name__ == "__main__":
    verify(*sys.argv[1:])

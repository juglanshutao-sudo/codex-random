"""Compare all fixture table rows and bounded token streams with Bison 3.8.2."""
import argparse
from collections import Counter
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mirror import Grammar, Machine, kernel

HEADER = """%{
#include <stdio.h>
#include <stdlib.h>
static int yylex(void);
static void yyerror(const char *msg) { (void)msg; }
%}
%define api.token.prefix {TOK_}
%define lr.default-reduction accepting
"""

DRIVER = """
%%
static char *cursor;
static int yylex(void) {
    char *end;
    long token = strtol(cursor, &end, 10);
    if (end == cursor) return 0;
    cursor = end;
    return (int)token;
}
int main(void) {
    char line[4096];
    while (fgets(line, sizeof line, stdin)) {
        cursor = line;
        puts(yyparse() == 0 ? "1" : "0");
    }
    return 0;
}
"""


def emit(data):
    lines = ["%token " + " ".join(data["tokens"]), "%start " + data["start"], "%%"]
    for lhs, rhs in data["rules"]:
        lines.append(f"{lhs}: {' '.join(rhs) if rhs else '%empty'} ;")
    return HEADER + "\n".join(lines) + DRIVER


def bison_rows(xml):
    rows = Counter()
    for state in xml.findall(".//automaton/state"):
        items = [(int(e.get("rule-number")), int(e.get("dot"))) for e in state.findall("./itemset/item")]
        core = tuple(sorted((r, d) for r, d in items if r == 0 or d > 0))
        if core == ((0, 2),):
            continue  # Bison uses a separate final state after shifting $end.
        acts = []
        for e in state.findall(".//transition[@type='shift']"):
            t = e.get("symbol")
            acts.append(("$", "accept", 0) if t == "$end" else (t, "shift", 0))
        for e in state.findall(".//reduction"):
            t = e.get("symbol")
            # In particular, retain actions marked enabled=false.
            acts.append(("$" if t == "$end" else t, "reduce", int(e.get("rule"))))
        rows[core, tuple(sorted(acts))] += 1
    return rows


def mirror_rows(m, mode):
    rows = Counter()
    table = m.canonical if mode == 'canonical' else m.lalr
    for i, row in enumerate(table):
        sid = i if mode == 'canonical' else m.members[i][0]
        acts = [(t,k,0 if k == 'shift' else v) for t, cell in row.items() for k,v in cell]
        rows[kernel(m.states[sid]), tuple(sorted(acts))] += 1
    return rows


def verify(path, mode, dest, tmp):
    data = json.loads(path.read_text())
    machine = Machine(Grammar(data))
    engine = "canonical-lr" if mode == "canonical" else mode
    out = dest / f"{path.stem}-{engine}"
    out.mkdir(parents=True, exist_ok=True)
    (out/"grammar.y").write_text(emit(data))
    cmd = ["bison", f"-Dlr.type={engine}", "--report=lookaheads", "--report-file=states.output",
           "--xml=states.xml", "-o", str(tmp/"parser.c"), "grammar.y"]
    run = subprocess.run(cmd, cwd=out, check=True, capture_output=True, text=True)
    (out/"warnings.txt").write_text(run.stderr)
    xml = ET.parse(out/"states.xml")
    ref, got = bison_rows(xml), mirror_rows(machine, mode)
    if ref != got:
        raise ValueError((path.name, mode, ref-got, got-ref))
    conflicts = machine.conflicts(mode)
    nstreams = positives = 0
    if not conflicts:
        exe = tmp/"parse"
        subprocess.run([os.environ.get("CC", "cc"), "-std=c99", str(tmp/"parser.c"), "-o", str(exe)], check=True)
        ids = {e.get("name"):e.get("token-number") for e in xml.findall(".//terminals/terminal")}
        streams = [s for n in range(5) for s in itertools.product(data["tokens"], repeat=n)]
        lines = [" ".join(ids[t] for t in s) for s in streams]
        verdicts = subprocess.check_output([str(exe)], text=True, input="\n".join(lines)+"\n").splitlines()
        if len(verdicts) != len(streams):
            raise ValueError("incomplete Bison C trace")
        with (out/"streams.tsv").open("w") as f:
            print("tokens\tbison\tmirror", file=f)
            for stream, raw in zip(streams, verdicts):
                actual = int(machine.parse(stream, mode)["accepted"])
                print(" ".join(stream), raw, actual, sep="\t", file=f)
                if actual != int(raw):
                    raise ValueError((path.name, mode, stream))
                nstreams += 1
                positives += actual
    return dict(grammar=path.stem, mode=engine, normalized_states=sum(ref.values()),
                conflicts=len(conflicts), tested=nstreams, accepted=positives)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", type=Path)
    dest = ap.parse_args().out.resolve()
    dest.mkdir(parents=True, exist_ok=True)
    version = subprocess.check_output(["bison","--version"], text=True).splitlines()[0]
    if version != "bison (GNU Bison) 3.8.2":
        sys.exit("This comparison requires Bison 3.8.2")
    with tempfile.TemporaryDirectory(dir=dest) as temp:
        runs = [verify(p, mode, dest, Path(temp)) for p in sorted((ROOT/"examples").glob("*.json"))
                for mode in ("canonical","lalr")]
    report = json.dumps(dict(bison=version, max_tokens=4, runs=runs), indent=2)
    (dest/"summary.json").write_text(report+'\n')
    print(report)


if __name__ == '__main__':
    main()

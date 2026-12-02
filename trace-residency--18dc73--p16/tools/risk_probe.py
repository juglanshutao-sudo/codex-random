"""Optional independent token inspection, with pyvcd==0.5.1 installed."""
from pathlib import Path
from vcd.reader import TokenKind as K, tokenize

root = Path(__file__).resolve().parents[1]
for name in ("samples/turnaround.vcd", "samples/boundaries.vcd"):
    print(name)
    tick, ids = 0, {}
    with (root/name).open("rb") as f:
        for event in tokenize(f):
            if event.kind is K.VAR:
                decl = event.var
                ids.setdefault(decl.id_code, []).append(decl.ref_str)
            if event.kind is K.CHANGE_TIME:
                tick = event.time_change
            if event.kind in (K.DUMPON, K.DUMPOFF):
                print(tick, event.kind.name, event.span.start.line)
            if (event.kind in (K.CHANGE_VECTOR, K.CHANGE_SCALAR)
                    and event.data.id_code in ('!', '"') and tick in (0, 4, 5, 7, 8, 10, 13)):
                print(tick, event.span.start.line, event.data)
    print("aliased declarations:", {i:a for i, a in ids.items() if len(a)>1})

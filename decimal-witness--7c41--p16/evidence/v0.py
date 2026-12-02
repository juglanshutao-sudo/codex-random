"""Probe repeated signals, trapping and precision-free representation."""
from decimal import Context, Decimal, DecimalException, Inexact

def flags(ctx):
    return sorted(s.__name__ for s, on in ctx.flags.items() if on)

c = Context(prec=3, traps=[])
for _ in range(2):
    before = set(flags(c))
    result = c.divide(Decimal(1), Decimal(3))
    print("shared context", result, "new bits by difference", sorted(set(flags(c)) - before))
probe = c.copy()
probe.clear_flags()
probe.traps[Inexact] = True
reg = Decimal("-0.00")
try:
    reg = probe.divide(Decimal(1), Decimal(3))
except DecimalException as exc:
    print("instruction raised", type(exc).__name__, "step flags", flags(probe), "old register", reg)
assert str(reg) == "-0.00" and str(Decimal(str(reg))) == "-0.00"
assert flags(probe) == ["Inexact", "Rounded"]

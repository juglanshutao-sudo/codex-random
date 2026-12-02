"""Run from project root: python evidence/v0_probe.py"""
import gettext

old = gettext.c2py("n != 1")
for label, expression, start, period in [
    ("permutation", "n == 1 ? 1 : 0", 2, 1),
    ("conflict", "n % 10 == 1 ? 0 : 1", 2, 10),
    ("late_exception", "n == 10001 ? 0 : n != 1", 10002, 1),
]:
    new = gettext.c2py(expression)
    witnesses = {}
    for n in range(start + period):
        witnesses.setdefault((old(n), new(n)), n)
    print(label, "prefix", start, "tail period", period, "old/new -> smallest n", witnesses)
    assert all(new(n) == new(n + period) for n in range(start, start + 2 * period))
    if label == "late_exception":
        assert all(old(n) == new(n) for n in range(1000)) and new(10001) != old(10001)

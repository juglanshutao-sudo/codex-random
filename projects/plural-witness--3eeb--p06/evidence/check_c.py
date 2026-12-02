"""Compare fixed trusted benchmark expressions to the host C unsigned-long ABI."""
from pathlib import Path
import json
import random
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from plural_rule import MAX_N, Parser, value

# Fixed research cases; no user-supplied catalog or command text is compiled.
CASES = (
    "n == 1 ? 0 : (n % 10 >= 2 && n % 10 <= 4) && (n % 100 < 12 || n % 100 > 14) ? 1 : n != 1 && (n % 10 <= 1) || n % 10 >= 5 || (n % 100 >= 12 && n % 100 <= 14) ? 2 : 3",
    "n == 1 ? 0 : n != 0 && n % 1000000 == 0 ? 1 : 2",
    "n == 0 ? 0 : 31 / n",
    "n && (n - 1) % n",
    "(n + 1) * 19 < n",
    "1 || (1 / n)",
    "5 - n == n + 7",
)
rng = random.Random(20261201)
counts = sorted(set(range(512)) | {999999, 1000000, 1000001, MAX_N-1, MAX_N}
                | {rng.getrandbits(64) for _ in range(500)})
# Force all decimal constants to unsigned long, following gettext's integer model.
import re
rows = [re.sub(r"\b[0-9]+\b", lambda m: m[0]+"UL", s) for s in CASES]
source = """
#include <limits.h>
#include <stdio.h>
_Static_assert(sizeof(unsigned long) * CHAR_BIT == 64, "oracle requires 64-bit unsigned long");
int main(void) {
    unsigned long n;
    while (scanf("%lu", &n) == 1) {
""" + "".join('        printf("%lu ", (unsigned long)(' + expr + '));\n' for expr in rows) + """
        putchar('\\n');
    }
}
"""
with tempfile.TemporaryDirectory() as work:
    path = Path(work)
    (path/"oracle.c").write_text(source)
    subprocess.run(["cc", "-std=c11", "-O2", "oracle.c", "-o", "oracle"], cwd=work, check=True)
    run = subprocess.run([str(path/"oracle")], input="\n".join(map(str, counts))+"\n",
                         text=True, capture_output=True, check=True)
trees = [Parser(s).parse() for s in CASES]
answers = run.stdout.splitlines()
assert len(answers) == len(counts)
for n, line in zip(counts, answers):
    expected = list(map(int, line.split()))
    actual = [value(tree, n) for tree in trees]
    assert actual == expected, (n, actual, expected)
print(json.dumps({"abi": "unsigned long 64", "counts": len(counts), "expressions": len(CASES),
                  "comparisons": len(counts)*len(CASES), "mismatches": 0}, indent=2))

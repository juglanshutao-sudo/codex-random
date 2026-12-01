# P04 independent reproduction · Interface Ledger

Reviewer C (`/root/research_reproduce`), independent reproduction and counterexamples. Frozen commit `eee5a79a3102af004794bc575ba28c73ce59f3fa`. Environment was CPython 3.12.14, Linux 6.18.64, x86_64, glibc 2.41. The optional scientific libraries were SciPy 1.17.0, Matplotlib 3.10.8 and mpmath 1.3.0. I extracted the tracked project from the stated commit into a separate temporary directory and ran the commands below there.

```sh
mkdir -p /tmp/af-researcher-c
git archive eee5a79a3102af004794bc575ba28c73ce59f3fa interface-ledger--af1d--p04 | tar -x -C /tmp/af-researcher-c
cd /tmp/af-researcher-c/interface-ledger--af1d--p04
```

## Full replay

```sh
python3 -B ledger.py run --out /tmp/af-researcher-c/p04-out
diff -rq evidence /tmp/af-researcher-c/p04-out
python3 -B -m unittest -v
```

The sweep printed `Locked criteria passed; 1248 primary and 624 sensitivity rows`. All five files, including the 32 controls and complete panel trace, matched byte for byte. All nine tests passed. The raw primary CSV SHA-256 was `67bb03857ae15ac5cb284c44a33dd77d680fc7d10faabe872158e943bb82259b`. Independently pairing the 140-call uniform and aligned-adaptive rows by center and power gave 78/78 strict wins and a ratio of median errors of 602.7018760891585.

## Counterexample to the open-panel property

```sh
python3 -B ledger.py case --center 0.9999999999999998 --power 1e32 --budget 140
```

The accepted CLI case has exact reference 1.554312234475219e−16. Both aligned methods return 7.771561172376095e−17, half of the reference. This centers a two-ulp panel near 1. A separate instrumented step isolates the endpoint-rounding mechanism.

```python
from quadrature import integrate
c = 1 - 2**-52
for method in ('aligned-uniform', 'aligned-adaptive'):
    xs = []
    strict = integrate(lambda x: xs.append(x) or float(x > c), method, 140, c)
    inclusive = integrate(lambda x: float(x >= c), method, 140, c)
    print(method, xs.count(c), xs.count(1.0), strict.estimate / (1 - c),
          inclusive.estimate / (1 - c))
```

| Method | Calls at c | Calls at 1 | Strict estimate / truth | Inclusive estimate / truth |
| --- | ---: | ---: | ---: | ---: |
| Aligned-uniform | 1 | 1 | 0.5 | 1.0 |
| Aligned-adaptive | 3 | 3 | 0.5 | 1.0 |

`quadrature.py` computes open Gauss nodes in real arithmetic, but a rounded binary64 node can coincide with a boundary. The resulting step integral depends on a single point's convention despite supplying the exact interface. The registered grid has moderate centers and its five files reproduce.

**Verdict.** The fixed experiment passes. Add precision-limit handling to the library and public CLI for unresolvable open panels. A possible correction checks `a < left_node < right_node < b` before evaluating the rule and explains how the binary64 width limits the request. Recheck the two-ulp case, both endpoint conventions, and the complete grid after correction. This review covers only the named frozen snapshot.

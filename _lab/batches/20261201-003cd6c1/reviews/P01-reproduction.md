# Shocklane · independent reproduction and counterexamples

Reviewer `/root/review_reproduce`, batch 20261201-003cd6c1, 2026-12-02 UTC. I copied the frozen working-tree files into an isolated directory. SHA-256 for `solver.py` is `9524fea663e136a4e040047b3fe54afea386b8a21d9174bc45e2f81231429d37`, for `study.py` it is `9496efa872c50721f08e229525b165aac55f2bc013fb214ace27cf3ff85f65d5`, and for `plot_results.py` it is `366a520816b81de79b4599488a6e73cc587dea38aa6511284c6b800c6d6f76b2`.

## Frozen run

Linux, CPython 3.12.14 and Matplotlib 3.10.8. From the copied project, with an initially absent output directory and writable private Matplotlib cache, I ran:

```sh
python -B -m unittest -v
python -B solver.py > ../pilot.csv
diff evidence/v0-first-step.csv ../pilot.csv
python -B study.py --out ../fresh
diff -rq results ../fresh
python -B plot_results.py --data ../fresh --output ../front.png
cmp evidence/front.png ../front.png
```

All five tests passed. Both CSV comparisons and the figure comparison returned 0. Across 36 first-step rows, the maximum normalized discrepancy from the prediction was 1.0669e−16. The 144 terminal rows gave worst absolute mass residual 1.0061e−16 and minimum registered near/unsplit ratio 1.632616. All 36 uniform-case L1 values and all 36 passive-vs-unsplit terminal differences were exactly zero.

## Counterexample from front alignment

I compared the solver to the LF neighbor-average stencil using rational arithmetic on an eight-cell initial state. The background states and Courant number remain 1/4, 3/4 and 1/2000. Moving the jump by half a cell makes the intervening cell average 1/2. The normalized one-step L1 becomes 0.4999375. A quarter-cell shift gives 0.749953125. With zero shift it is 1. The three middle updated cell averages for half a cell were 0.374984375, 0.5 and 0.625015625. The largest observed solver-to-stencil difference was 5.56e−17. Godunov preserved all three projected equilibria exactly. This quantifies why face alignment belongs in the one-step claim.

```python
from fractions import Fraction as Q
from solver import step
for shift in [Q(0), Q(1, 2), Q(1, 4)]:
    u = [Q(1,4)]*4 + [Q(3,4)-shift/2] + [Q(3,4)]*3
    v = [u[0], *u, u[-1]]
    q = Q(1, 2000)
    f = lambda x: x*(1-x)
    ref = [(a+b-q*(f(b)-f(a)))/2 for a,b in zip(v,v[2:])]
    got = step(list(map(float,u)), .25, .75, float(q), 'classical_lf')[0]
    print(shift, float(2*sum(abs(a-b) for a,b in zip(ref,u))),
          max(abs(float(a)-b) for a,b in zip(ref,got)))
```

## Numerical defect outside the registered range

`step` accepts every binary64 Courant number in (0,1]. At `1e-309`, reciprocal overflow corrupts the entire classical LF state even for a constant solution with finite physical boundary flux. This is directly reproducible from the project directory:

```python
from solver import step
print(step([.375]*4, .375, .375, 1e-309, 'classical_lf')[0])
print(step([.25,.25,.75,.75], .25, .75, 1e-309, 'classical_lf')[0])
```

Both returned four NaNs. At `1e-300` the same calls produced the constant state and [0.25, 0.5, 0.5, 0.75]. Godunov and fixed Rusanov returned finite values at both Courant numbers. Computing the update from the LF stencil avoids introducing the reciprocal into the cell state. Boundary fluxes require separate handling if a caller can supply differing boundary states at Courant numbers where physical numerical flux exceeds the representable range. The published H1/H2 grids do reproduce. I recommend a constant-state regression test and either a stable implementation or an explicit range error for unsupported inputs.

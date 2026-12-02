# P14 · UnitQuill · Independent product review

Task 20261201-55f5acddbf-P14. Reviewer /root/systemsqa. I did not author the product or its tests. I ran the git archive of commit 1c7fd651058b0112422feaf1b4ac692c76e7a6d7, project tree b6803f724282e0cdda5daf3ab2c4390b6842db3e, on Linux with CPython 3.12.14 and SymPy 1.14.0 as an external audit oracle.

## Operator replay and mathematical checks

- Replayed the five CLI commands recorded in evidence/v1-models.json, including the intended exit 1 for conflict.uq. All five stdout transcripts and exit statuses matched exactly. On stdin, a fractional power of an anchored metre produced `m^(2/3)`. Adding a length to a time and applying sin to a length each produced a mathematical conflict. A denominator of zero returned diagnostic exit 2 on line 2. The documented returns separate all three cases.
- `python3 -B -m unittest -v` passed 14 tests. `python3 -B oracle.py` independently reran the project baseline of 432 unique, 97 parametric and 200 inconsistent two-variable systems.
- My additional 120 cases passed through the equation DSL. I generated integer 4×4 coefficient matrices with random.Random(550014) and entries in [−2,2]. In two of every three trials, row 4 was twice row 1 minus row 2. I generated three-dimensional integer right sides, with every other one produced as A times an integer solution. I declared four anchored temporary variables in seconds, metres and kilograms, then emitted products of powers as source equations. SymPy's exact rank of A and its augmented matrix gave 38 unique, 40 parametric and 42 inconsistent cases, matching all statuses. For consistent systems, every particular column gave the original RHS and every returned parameter column was in the null space. For each inconsistency I multiplied the exported source rows by the reported rational weights and recovered zero for every left coefficient and precisely the nonzero claimed residual for the three SI components.
- SciML demonstrates differential-equation unit validation and registration of functions. The smaller DSL here implements scalar constraints, including dimensionless transcendental arguments. The source and README correctly distinguish compatible dimensions from numerical conversion or prediction of the right physical equation. [ModelingToolkit validation and units](https://docs.sciml.ai/ModelingToolkit/v11.12/basics/Validation/)

## Finding and verdict

Low, diagnostic display, owner P14. Run `printf 'var x: m\n\tx = y\n' | python3 -B unitquill.py -`. The returned source coordinate 2:6 correctly counts the tab as one source character. The source line contains the tab while the marker line prints five spaces. At eight-column tab stops the offending y appears at column 13 and the caret appears at column 6. Preserve tabs in the marker prefix or expand source and marker consistently. Machine-readable source positions and solver results are unaffected.

Exact inference, certificates and the published CLI cases passed. A human-readable caret alignment fix remains. The independent generated systems covered four unknowns with three nonzero base components. I did not benchmark dense or very large systems.

## Frozen V3 and V4 retests · 2026-12-02

I exported and ran V3 commit ae1f8e6c19f4319791bddfe4fb8dc2bf2344f870, tree cbae0b136121f4824c78b41ae0bf4426dca8ccf4. With the original tabbed input, the error kept character coordinate 2:6 and both the displayed y and caret were at screen column 13. All 16 tests passed. The suspension CLI JSON reproduced the archive and an additional nested derivative/integral with fractional powers yielded the expected m^(1/2) s. The independent 120-system matrix and certificate audit and five earlier transcripts still matched.

I found a compatibility regression at V3. A previously valid file with `var integral: m`, `var rate`, `rate = integral` returned 0 at V1 and 2 at V3. The variable deriv behaved identically. I reported these results before the fix.

I then exported V4 commit 0cb890b5834f92868a09284c4920873fe0b8c092, tree a9cd8b868576d177880677b3777cdb007240f88e. Both original files again exited 0 and inferred rate in metres. Another real stdin invocation used both names as declarations and as function calls in the same model. With deriv in seconds and integral in metres, x=deriv(integral, deriv) gave m/s and y=integral(x, deriv) gave m. All 17 project tests, the 729-case project oracle and my 120-system audit passed. I repeated the tabbed caret and archived suspension on this final pin. Both reported issues are closed.

# Crossing Drift · independent scientific review A

Reviewer `/root/research_theory` examined the protocol, reference methods, novelty, endpoint conventions and scientific claim. Immutable tree **60cd1f1686d97d77c675308ef4e1ad8d8c971f59**, project `crossing-drift--af1d--p01`. Extracted with `git archive <hash> <project> | tar -x -C /tmp/af-theory-reviews`. CPython 3.12.14, SciPy 1.17.0, Linux 6.18.64 x86_64.

## Finding and disposition

**The fixed-grid hypothesis is supported. Correct the public trace's initial event convention before release.** The registered failure conditions combine four accuracy comparisons with complete detection. Both locators observe the very same bracket on each trajectory. The independent positive-time clock, paired phases, multiple step sizes and near-peak missed-event counts justify the restricted claim. Both endpoint phase and amplitude may differ under Verlet. The trace establishes the combined endpoint-state effect, without assigning a percentage to each source.

The known methods are accurately characterized. SciPy documents cubic Hermite dense output for RK23, along with missed sign changes when multiple crossings occur in one step. The contribution here is the controlled comparison of interpolation and trajectory error against a known clock. [SciPy solve_ivp](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html)

From the extracted directory I ran:

```sh
python -B -m unittest -q
python -B crossing.py run --output /tmp/af-theory-replay01
diff -qr evidence/results /tmp/af-theory-replay01
python -B crossing.py trace --source exact --phase-id 4 --level 0.773010453362737 --step 0.0625 | head -4
```

Seven tests passed. The evidence directories compared equal. Exact-state ratios at the two registered steps were 15443.9791 and 63022.3937. Verlet ratios were 0.986261 and 0.992237; all primary matches were complete.

The final command reports event 1 as missing at reference `1.1102230246251565e-16` and event 2 matched at reference `6.283185307179586`. This level equals the sampled initial position `sin(2π·4.5/32)` with positive velocity. The open-left bracket convention excludes a crossing at the initial sample. In `analytic_clock`, the round trip through `asin(sin(phase))` leaves a small positive difference, and the strict zero check therefore assigns the initial sample event 1 and drops the eighth positive-time crossing. Phase 6 at level 0.9569403357322089 produces the same extra missing event. The registered threshold of 0.35 is unaffected.

Make the analytic clock consistent with the binary64 initial state and its direction. Test these two exact levels and immediate floating neighbors without indiscriminately suppressing a genuine event just after zero. Retest all primary outputs plus the public trace before closing the finding.

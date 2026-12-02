# Final independent replay · Impact Almanac

Signed /root/p12, independent reproduction reviewer. Rechecked the original P10 question review, P11 method review and P12 reproduction report against 37c01d1e1f10943a7daf9ef4a12f9df29af7c346. Materialized the project files from individual Git blobs in a fresh /tmp/p12final directory. CPython 3.12.14, Linux.

```sh
python3 -m unittest discover -s tests -v
python3 almanac.py sweep --out /tmp/p12final/sweep
for f in cases.csv events.csv boundary-sensitivity.csv checks.json; do cmp "data/$f" "/tmp/p12final/sweep/$f"; done
python3 almanac.py case --height .001 --gravity 1e308 --restitution .5 --step 1e-156 --out /tmp/p12final/extreme
diff -rq data/extreme /tmp/p12final/extreme
python3 almanac.py case --height .5 --gravity 1 --restitution .75 --step .7 --out /tmp/p12final/held
```

All twelve tests passed. Four sweep outputs and both extreme-case CSVs matched byte for byte. The sweep returned eight true checks.

- **Numeric range.** The original accepted extreme now ran normally. Its localized first hit was at 4.472135954999579e−156 s, with 42 resolved hits, correct rest and zero final height. The split-root computation agrees with sqrt(.002)/sqrt(1e308). A suite CLI test also exercised clean rejection of unrepresentable energy.
- **Design integrity.** Independently constructed typed rows via sweep() and describe(). Each variant returned false for registered_case_method_coverage: rows[2:], rows+[rows[0]], replacing the first row with another copy of the second, changing only the first step to .015, and retaining only the aligned and h0.5_g1.0_e0.5_s0.31 case IDs. The complete design has 130 unique case/method pairs.
- **Contact boundary.** The saved sensitivity CSV exactly reproduced. dt=.05 yields +1.734723475976807e−16 m at the analytic crossing and detects at 1.05 s, with penetration .05125 m. dt=.1 and .01 detect at 1 s. The strict endpoint convention is explicitly retained and quantified. The aligned dyadic elastic control passes.
- **Energy.** In the held-out case the first projected impact is at 1.4 s. Projection raises potential by .48 J, and restitution dissipates .42875 J. Starting from .5 J gives .55125 J, versus .28125 J for the physical first rebound. Across the full sweep, regrouped the raw events by case and solver and recomputed work as g times penetration, restitution loss as (1−e²) times incoming kinetic energy, then compared with changes in successive outgoing kinetic energies and with the final energy. The localized tail uses the previous remaining rebound energy as dissipation. All 4,136 events and 130 full-run balances were below 1e−13 of release energy in this independent binary64 calculation.

The original coverage, numeric-range and missing-accounting findings are resolved. The boundary study documents the floating-point exception. The reported findings remain confined to the named numerical schemes and fixed parameter design. Signed for final reproduction at the stated commit.

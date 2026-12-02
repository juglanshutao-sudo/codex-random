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

## Release addendum · explicit rebound peaks

Signed /root/p12, independent reproduction reviewer. **V4 release retest passed at ac97e622418c455081181276d1b2dbaabb4832e6.** Recovered every project file from that revision's Git blobs in a separate /tmp/p12v4release tree. CPython 3.12.14 on Linux. The earlier V3 assessment above is retained.

```sh
python3 -m unittest discover -s tests -v
python3 almanac.py sweep --out /tmp/p12v4release/sweep
python3 almanac.py case --height .5 --gravity 1 --restitution .5 --step .06 --out /tmp/p12v4release/normal
python3 almanac.py case --height .001 --gravity 1e308 --restitution .5 --step 1e-156 --out /tmp/p12v4release/extreme
python3 almanac.py case --height .5 --gravity 1 --restitution 1e-200 --step .25 --out /tmp/p12v4release/tiny
python3 almanac.py case --height .005 --gravity 1 --restitution 5e-324 --step .025 --out /tmp/p12v4release/unresolved
for f in cases.csv events.csv checks.json boundary-sensitivity.csv apexes.csv; do cmp "data/$f" "/tmp/p12v4release/sweep/$f"; done
diff -rq data/extreme /tmp/p12v4release/extreme
```

The suite passed all 15 tests. All eight audit checks passed. The five generated sweep files and three extreme-case files matched the V4 releases byte for byte. The four legacy sweep files and two legacy extreme-case files also matched the independently regenerated V3 records from the previous review.

For all five runs I joined the apex records to case/method/event index and checked uniqueness and completeness. From the recorded downward gravity g, outgoing speed v and launch time t, a separate 96-digit decimal calculation found s=v/g and evaluated the position v·s−g·s²/2. I compared the exported peak height and delay to relative tolerance 1e−33 and independently checked the horizon using v≤g(T−t). For each ordinal launch I compared its analytic height to h·e^(2n) and tested the sign and magnitude of the exported difference. I separately classified contacts against the analytic accumulation time plus the documented 1e−12 drop-time margin.

The sweep yielded 3,918 ordinal launches, 186 chatter launches and 32 inelastic contacts. Of the predicted peaks, 26 lay beyond the horizon. Chatter rows had a nominal peak and empty oracle/error fields. The inelastic contacts had empty peak fields. In the normal case the first projected peak was .13005 m and the reference .125 m, a +.00505 m error. The extreme-gravity case returned 45 correctly classified records. With restitution 1e−200, the analytic and observed first rebound were 5e−401 m while the stored binary64 rebound energy was zero. With restitution 5e−324 and a slower incoming speed, the outgoing velocity itself rounded to zero. All three such contacts were labeled unresolved_launch and had empty peak fields.

The README describes nominal continuous-flight peaks between solver updates, horizon flags, ordinal pairing, omitted oracle errors after physical rest, distinct zero-launch handling and absence of enumerated rows for the infinite tail. The output implements that scope. The explicit apex observable previously missing from the registered contract is present in both the sweep and custom-case workflows.

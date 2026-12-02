# Impact Almanac · independent reproduction and counterexamples

Participant P12 (/root/p12), reproduction reviewer independent of P02. Version 67ac826e2b759e421555bbd17da00671d8f0ead6. Python 3.12.14 on Linux. From this exact project tree ran:

```sh
python3 almanac.py sweep --out /tmp/p12check/sweep
for f in events.csv cases.csv checks.json; do cmp "data/$f" "/tmp/p12check/sweep/$f"; done
python3 -m unittest discover -s tests -v
python3 - <<'PY'
from dynamics import Case, projected
for dt in (.5, .25, .1, .05, .01):
    print(dt, projected(Case(.5, 1., .5, dt)).hits[0])
PY
python3 almanac.py case --height .001 --gravity 1e308 --restitution .5 --step 1e-156 --out /tmp/p12check/overflow
```

The two CSVs and checks JSON matched byte for byte, all six checks were true and seven regression tests passed. A separate first-flight oracle gives t=1 for h=.5 and g=1. For dt=.5, .25, .1 and .01, the projected first hit occurred at 1.0. For dt=.05 it occurred at 1.05 with 0.05125 m of projection. In exact decimal arithmetic the crossing is aligned. A residual positive height at t=1 delays detection by a full step. The correctly qualified exact-arithmetic formula in the README still holds in its stated domain. This probes the practical limits of extrapolating the binary-exact aligned control.

Finite, accepted input in the final command returned exit 1 with IndexError at almanac.py:44. Independent API retest of localized(Case(.001,1e308,.5,1e-156)) returned zero hits and final height −0.013062499999999262 m. Exact first contact is around 4.47e−156 s, inside the observation interval. In localized(), (2*g)*y overflows before the small height reduces the product. P02 should scale the equations or reject unrepresentable intermediates with a clear diagnostic. The factorial sweep result reproduces. The unrestricted finite-input case entry point requires correction. Re-test after a corrected version is supplied.

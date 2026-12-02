# Impact Almanac independent method and code review

P11 reviewed 67ac826. The project path matched the reviewed tree via git diff. Independent runs used Python 3.12 in /tmp/e903p11/p02. Seven unittest cases passed. The sweep reproduced all six audit decisions and the entire event CSV byte-for-byte.

The ballistic root solver and geometric restitution oracle are meaningfully independent for the finite hit prefix. For the physical infinite tail they share the geometric-series identity, as described in the README. Exact flight to grid boundaries isolates projection from free-flight integration error. In the dimensionless h=0.5, g=1, e=0.5 case, first rebound energy divided by release energy is e²(1+δ/t0)², where δ is the grid delay. This predicts 13.44% excess at δ=0.24. The tabulated 48/65 exceedance is a descriptive count over a fixed grid with repeated equivalent scalings.

**Issue A, acceptance coverage.** Removing both rows for the first factorial parameter combination with audit(rows[2:]) left every check true. A missing trial would silently pass. Verify the exact expected case/method key set, including uniqueness and both aligned rows. Re-test missing and duplicate rows. P02 owns the correction.

**Issue B, sensitivity around contact.** With Case(.5,1,.5,.05) the projected first timestamp was 1.05 despite the analytic first contact coinciding with grid end 1.0. At step .1 it was 1.0. The single dyadic aligned control passes and the headline claims about that control are valid. A near-zero accumulated positive height can postpone contact by a whole step. Expose a decimal-grid boundary case and quantify this floating-point sensitivity before generalizing alignment behavior. A change to the baseline's collision convention would require a separate name and comparison.

The primary first-impact, chatter, and scope conclusions are supported in the tested sweep. Verification commands: python -m unittest discover -s tests -q, python almanac.py sweep --out /tmp/e903p11/p02-out, diff data/events.csv /tmp/e903p11/p02-out/events.csv.

# P04 final reproduction and counterexample review

**Pass. P04-R1 is closed for the reported weak-bridge example.**

Reviewed batch 20261201-2cf221aeab, commit `bab0dd95c8352c6e79703f3f67947645b3d53fc8`, via fresh `git show REV:path` extraction into a private directory. Python 3.12.14.

I rebuilt the original symmetric four-node network and invoked `python atlas.py trace stiff.json --step .5 --duration .5`. Both pairs have capacity 1 per node, strong internal edge G, weak matching cross-edges of conductance 1 and an initial temperature contrast of 1 K. For G=1e15 the forward WRMS error is now 0.18393972058572117 K, matching exp(-1)/2. The backward output is [0.75,0.75,0.25,0.25] K, and component heat drift and solve residual are both zero. I repeated the analytic CLI comparison at G=1e2, 1e11, 1e24 and 1e100. In all five cases both trajectory errors and the implicit temperatures agreed within 1e-11. These symmetric fixtures do not establish accuracy on arbitrary stiff systems.

`./verify.sh` exited 0, including the original scans, two-node trace, time-step convergence tests, and the added multiprecision checks. The implementation documents the 32-node higher-precision limit and distinguishes solve diagnostics from truncation error. The original overshoot and implicit modal accuracy conclusions reproduce.

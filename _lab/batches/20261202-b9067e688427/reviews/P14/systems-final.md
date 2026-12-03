# P14 independent final engineering and interaction review

**Verdict: PASS.** Reviewed revision `23f7e05525db2329aa516aa441a0bbfab2e1ddeb` against the original blind screenshot findings and frozen V1 counterexamples.

In a real Chromium 156 session at 390×844, saving the failed {p} hypothesis, recalculating unchanged text and reloading retained the same selected candidate, empty closure and negative verdict. A 154-character invalid token kept document width at 390 pixels, and a corrected program then computed normally. Six independent default pairs exposed all 64 answers in the picker. I selected answer 64, confirmed its six b-atoms and stable verdict, and followed the documented keyboard route: two tabs from the editor, Enter, then Tab focused a0. Candidate controls started at y=884 in normal flow, versus 4,004 at V1; the jump brought them into view immediately. I examined the fresh desktop and phone captures: the keyboard focus is visible, and the desktop rejected self-cycle now shows its explicit proper submodel. No JS page exception occurred. [Reviewer screenshots: phone](systems-final-mobile.png) · [Desktop](systems-final-desktop.png)

The V1 public-CLI oracle agreed on 30 generated programs with clingo 5.8.0. External regeneration of the 64-model file was byte-identical. The shipping explicit-subset suite validated 9,600 candidate certificates across all three explanation classes. To reproduce the live interaction and regenerate screenshots, run `python -B systems-final-probe.py PROJECT` with Playwright, Chromium, clingo and Node. [Reviewer probe](systems-final-probe.py) · [Browser and CLI output](systems-final-probe.txt) · [Semantic regressions](systems-final-regression.txt)

**Remaining scope.** This is a finite, already-ground normal-program teaching tool. Full enumeration stops above 12 atoms. Phone users reaching the controls by scrolling still pass the editor and summary; the direct link and keyboard route provide the short path tested here. Persistence is local to the browser origin.

Signed by the independent systems reviewer, 2026-12-03.

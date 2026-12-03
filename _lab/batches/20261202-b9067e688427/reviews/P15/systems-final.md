# P15 independent final engineering review

**Verdict: PASS.** Reviewed revision `23f7e05525db2329aa516aa441a0bbfab2e1ddeb`, including proof/expansion budgeting, signed word navigation, and independently checkable saved chains.

The exact V1 square reproduction at proof budget 103 now returns reachable for both zero and 32 displayed steps. Display budget 2 returns one physical step and a usable saved chain; the next page finishes it. Exhausting the proof budget still returns unknown, and a failed export reports an error while preserving the certified decision in stdout. Repeated tests agreed with SymPy on 26 puzzles and rejected cyclic certificate references. The supplied 4,365-digit cursor test found the expected states on inverses and at the end of an enormous compressed word.

I independently requested 35 variable-length pages from the saved chain for the 12-position reversal. For each displayed action, I inverted or applied the original named generator to my own label-position array and compared all positions to the output. Every start state joined its predecessor, all 694 button presses matched, and the final board equaled the external target; 331 presses were inverses. From this review directory run `python -B systems-final-probe.py PROJECT`. [Reviewer probe](systems-final-probe.py) · [Observed results](systems-final-probe.txt) · [Original counterexample and regression results](systems-final-regression.txt)

**Remaining scope.** The factor word can be much longer than a shortest solution. Each separate check command audits the supplied chain again. Declared certificate, point, work and page limits still apply; a particularly small display budget may yield an empty page and require a larger allowance.

Signed by the independent systems reviewer, 2026-12-03.

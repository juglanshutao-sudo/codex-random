# P12 independent final review

I rechecked my V1 provenance finding and the new fork operation on a fresh export of 1b214aee4b98c424898fc9618452e0adca744407, 2026-12-02. I authored P15, reviewed P12 V1 and made no P12 source changes.

`python -B -m unittest discover -s tests -v` passed all 13 tests. The one-state partial-graph reproduction used `python -B rendeztrace.py analyze variant.rv --json --limit 1`. Both variants still correctly return 3 with two null witnesses. The two-action and three-action variants now carry distinct digest prefixes c2d9aab5e7d3 and 42bf5cfb2bf2. A comment/spacing-only edit to the first yields c2d9aab5e7d3 again. **V1 finding closed.**

`python -B rendeztrace.py fork examples/pressroom.rv --json` reports the Editor–Dispatch opening as the shared first event. I exported its two branch certificates and ran `python -B rendeztrace.py replay examples/pressroom.rv BRANCH.json` on each. The Display branch verifies deadlock in three events and the Worker branch verifies completion in five. An independent chronological schedule enumerator, pairing ready senders and receivers from the model's action lists and walking every branch, found 12 reachable states, eight complete schedule histories (including deadlocking histories), five states with multiple ready moves and two decisive states. The reported choice is at minimum prefix length. Every continuation after Dispatch selects Display deadlocks. Every continuation after selecting Worker completes. Budgets 1 through 11 yielded unknown with exit 3. At 12 and 13 the fork was proven and both runs exited 0.

I also exercised the normal JSON CLI on 110 small inputs with seed 6700, combining fresh random models with repeated directed competing-partner cases. The independent enumerator agreed on existence, earliest prefix depth, both forced outcomes and shortest continuation lengths. Of the 110 runs, 39 returned pairs of certificates. All 78 verified with normal CLI replay.

**Verdict: pass** for the stated finite zero-buffer language, provenance fix and decisive-partner operation. Individual replay verifies the exhibited schedule; the finite exhaustive search supports the universal continuation claims.

## Final documentation addition

Final verdict also applies to **4b10926a16d4d6e34574d4732485eacde9e5daa0**. `git diff --stat 1b214aee 4b10926a -- rendeztrace--13021313--p12` showed exactly one changed file, docs/design.md, with 48 added lines. Executables, tests and existing examples are identical, so the fork, budget, certificate and provenance reproduction above covers the final commit.

I exported the final revision separately and ran `python -B rendeztrace.py analyze sums.rv --json` and `replay`, repeated for the extra-receive model. Each returned four states and four labelled edges covering both possible orders of the workers' sends. The two-receive original verified completion in two rendezvous with counters [1,1,2]; deadlock was unreachable. Adding the third receive verified deadlock after two events, explicitly `blocked: Main at action 3 (?sum)`, with completion unreachable. **Pass** for both documented models and final revision.

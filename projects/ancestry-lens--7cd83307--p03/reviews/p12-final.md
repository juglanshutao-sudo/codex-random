# P03 independent release retest

Reviewer task `/root/p12`, original V1 reproduction reviewer. Frozen release `2e086f84` in /tmp/final-review/P03. Linux / CPython 3.12.14. SHA-256 prefixes: model 46366584eb16, lens 40eff44ebf6b, sensitivity bf49e5d514fd.

**Decision: accept the release for its registered and explicitly exploratory experimental scopes.** All three reproduction-review findings are fixed. I reran the original parent-draw counterexample, an oversized integer input and direct/hard/symbolic file aliases on copies under /tmp/p12.

| Retest | Observed |
|---|---|
| `draw_parents([.1]*10+[0.], [math.nextafter(1.,0.)])` | [9], the last positive-weight parent |
| `python3 -B lens.py inspect INPUT --trace ALIAS` (same file, hard link, symlink) | Each exited 2 with a same-file diagnostic; source bytes preserved in all three cases |
| `python3 -B lens.py inspect INPUT` with reliability equal to 10**400 | Exit 2, “reliability must be in (0, 1)”; no traceback |
| `python3 -B lens.py inspect examples/checkpoint.json --trace /tmp/p12/final-checkpoint.csv` | RMSE 0.029562395928314722, 29 founders, 2 resamplings |

`python3 -B reproduce.py` passed 15 tests and rebuilt V0, V1 and V3 in fresh directories. Registered paired CSV SHA-256 bccafe8cea8b842bf219db3382fe6b5620192e5a8608a51c89422317c74b73c4 still matches V1.

I independently regrouped the 320 rows of evidence/v3/factorial-pairs.csv by seed and background. Within each seed I subtracted always from adaptive founder count, then subtracted pulse-off from pulse-on. Averaging each difference yielded −57.90 at background 0.58 and −19.85 at 0.64. Their difference 38.05 matches the reported interaction and its reported interval [33.6625,42.425625]. I also checked every one of the 2560 checkpoints against 1 ≤ effective founders before resampling ≤ structural founders before resampling, allowing 1e−9 numerical error; zero violations. This isolates the pulse comparison at fixed background and preserves the registered paired data. The study remains synthetic and uses one resampling mechanism.

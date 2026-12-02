# P02 independent final recheck

Reviewer `/root/p07` revisiting my two V1 findings. Frozen `ffdbfc50` at `/tmp/final-review/P02`. Linux x86_64, CPython 3.12.14, 2026-12-02 UTC. Final surveyor.py SHA-256 `2521322e5434205840e5e4ac39d45b9ca55387b5746b88a171e531786697c0ef`, anchors.py `4ea6e7ea2952434a8055b323f6dc52afd10084b197415d4d27ebca0815faa3f4`.

## Reproduction

Ran in the frozen directory with `PYTHONDONTWRITEBYTECODE=1`:

```sh
python3 -m unittest -q
sha256sum -c evidence/v3.sha256
python3 surveyor.py inspect /tmp/p07/huge.csv > /tmp/p07/p02-huge-final.json
python3 surveyor.py inspect /tmp/p07/tiny.csv
python3 surveyor.py anchors /tmp/p07/rot-0.csv
python3 surveyor.py anchors /tmp/p07/rot-1.csv
python3 surveyor.py anchors /tmp/p07/rot-2.csv
python3 surveyor.py sweep --out /tmp/p07/p02-final-sweep
diff -qr evidence/main /tmp/p07/p02-final-sweep
python3 anchor_study.py --out /tmp/p07/p02-final-anchors
diff -qr evidence/anchors /tmp/p07/p02-final-anchors
```

Eleven tests and all V3 manifest entries passed. Main CSVs and both anchor CSVs reproduced byte-for-byte. The default main study produced 3168 measurements, with H1 192→0, H2 94→0 and the matched H2 control 94→0. Follow-up produced 2680 cyclic evaluations across 600 rings.

1. My V1 triangle (0,0),(1e2200,0),(0,1e2200) formerly emitted zero JSON. Final CLI returned 0 and six JSON records. The exact original-area string was 4400 digits, a leading 5 followed only by zeros, and all methods reported coordinate_overflow. I also substituted 1e-2200 on both axes. It emitted exact area 1 divided by a 4401-digit denominator beginning 2, with all six total_fail values 1. Both cases are archived as inputs under /tmp/p07.
2. My V1 thin triangle with p=2^54, A=(0,0), B=(p,p), C=(p,p+1) retains its exact area 2^53. The final anchors command measured all three starts in each of the three cyclic input permutations. Only A failed, with stored area 0 and arithmetic drift 0. B and C preserved the area; the medoid consistently selected point B. The added geometric control also exhibited 18/36 rings where every starting point failed. The README states the observed limits of the heuristic.

**Decision:** both findings are resolved. I accept the revised results for the specified deterministic study and recommend release.

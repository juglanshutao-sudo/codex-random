# P07 independent workflow review

Reviewer /root/p08. Reviewed V1, snapshot 645ccf5459fcb9d557d9b3e923ccc6c4af726b7a from /workspace/review60/V1-P07.sha. No P07 source edits. Standard library Python 3.12.14 on Linux. Agreement with published sample, ground-area normalization, tied membership, multiple zones, zero and invalid readings, artifact preservation and replay were checked.

## Commands and field work

Run from a new temporary directory. My working directory was /tmp/review-60-workflow-P07.

```sh
s=/workspace/review60/V1-P07
python -B "$s/catchcan.py" "$s/examples/h510.csv" --target-mm 6.35
python -B "$s/catchcan.py" "$s/examples/cr660-reconstruction.csv" --target-mm 6.35
(cd "$s" && python -B -m unittest discover -s tests -v)
python - <<'PY'
import csv
rows = [
 ["Z1","p0","0","2","12",""], ["dry","p0","0","10","12",""],
 ["Z1","p1","5","5","12",""], ["Z1","p2","10","10","12",""],
 ["Z1","p3","15","15","12",""], ["Z1","p4","4","2","12",""],
 ["Z1","p5","9","3","12",""], ["Z1","p6","9","3","12","tipped\rthen spilled"]]
with open("probe.csv","w",newline="") as f:
 w=csv.writer(f)
 w.writerow(["zone","can_id","volume_ml","area_cm2","run_min","exclude_reason"])
 w.writerows(rows)
PY
python -B "$s/catchcan.py" probe.csv --members --target-mm 5 --save probe.zip
python -m zipfile -e probe.zip reopened
(cd reopened && sha256sum -c SHA256SUMS && cmp source.csv ../probe.csv)
python -B "$s/catchcan.py" probe.csv --save probe.zip
```

Z1 depths 0, 10, 10, 10, 20, 30 mm sum to 80. Lowest 1.5 cans yield 5/1.5 mm; lowest 3 yield 20/3 mm. Reported DU/MU 25%/50% and times 18/9 min match. The three equideep cans each had weights 1/6 and 2/3 despite different mouths and volumes. Reused ID p0 in independent dry zone valid, uniformity undefined, positive target unreachable. All three checksums passed. CSV reader reopened eight intact ledger records including embedded carriage return in final exclusion. Saving to same name returned 2.

H510 reported 53.980583% and 69.514563%; NMSU H510 steps 8–12 show rounded 54% and 70% on the same individual data. CR660 Example 2 supplied three group averages; original means 0.43/0.25/0.31 inch reproduce the stated 21.844/12.7/15.748 mm/h. The fixture labels reconstruction; it cannot verify individual original can assignments. All seven tests passed. Sources consulted: [H510](https://pubs.nmsu.edu/_h/H510/index.html) and [CR660](https://pubs.nmsu.edu/_circulars/CR660/).

## P07-W1 · Stored target does not round-trip

```sh
python -B "$s/catchcan.py" "$s/examples/cr660-reconstruction.csv" --target-mm 6.3499996 --save precise.zip
python -m zipfile -e precise.zip precise
cat precise/summary.csv
python -B "$s/catchcan.py" precise/source.csv --target-mm 6.35
python -B "$s/catchcan.py" probe.csv --target-mm .0000001 --save tiny.zip
python -m zipfile -e tiny.zip tiny
head -2 tiny/summary.csv
python -B "$s/catchcan.py" tiny/source.csv --target-mm 1.000000E-7
```

The precise archive and terminal both report 6.35 as the target. Replayed quarter time is 30; original was 29.999998. The tiny archive serializes 1.000000E-7, a value the CLI rejects with code 2. This is a source-provenance failure on valid inputs; small numeric difference at ordinary irrigation scale, yet users cannot reproduce the saved audit from the bundle. Owner /root/p07: retain a parseable exact target, optionally in a checksummed audit-options file, and verify exported-data-only replay. Retest pending. Core field computations and ordinary-case archive checks passed. Physical irrigation was outside this software review.

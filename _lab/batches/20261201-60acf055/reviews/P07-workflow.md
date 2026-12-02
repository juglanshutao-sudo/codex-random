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

## V3 independent retest · P07-W1 closed

Reviewed frozen V3 **a325dfded8ff97aeeaab460744f395f88f88549f** in /workspace/review60/V3-P07. Using Python 3.12.14 in /tmp/review-60-workflow-P07/v3, independently exported each target and extracted the target from summary.csv and source from the ZIP. Replay no longer needed the original command line. Reproduction (run from a fresh directory):

```sh
s=/workspace/review60/V3-P07
for t in 6.3499996 .0000001 6.123456789012345678901234567890; do
  python -B "$s/catchcan.py" "$s/examples/cr660-reconstruction.csv" --target-mm "$t" --save "$t.zip"
  python -m zipfile -e "$t.zip" "$t"
  saved=$(python -c 'import csv,sys; print(next(csv.DictReader(open(sys.argv[1])))["target_mm"])' "$t/summary.csv")
  python -B "$s/catchcan.py" "$t/source.csv" --target-mm "$saved" --save "$t-replay.zip"
  cmp "$t.zip" "$t-replay.zip"
done
```

All three saved targets retained their exact decimal spelling. Each of the three complete replay archives matched its original byte for byte. Resulting SHA-256 hashes in order: c406d80a5c6245d0b0e691d13af399bd604eb8eb48ec0107a767cbab6ff9ed10, 4ac9bbfcceb9d85716bc60cf41a1f4bef637e93f0fe3da0f5866b6d513328d9a, 1ff28ae5c15d7c9b7053b6b2f11cec467c63b473bd02040722180e4241822c26.

Independently tested the added mixed measurement workflow with `python -B "$s/catchcan.py" mixed.csv --members --target-mm 12.7 --save mixed.zip` using this sheet:

```csv
zone,can_id,run_min,volume_ml,area_cm2,depth_value,depth_unit
mix,1,20,,,0,mm
mix,2,20,,,0.5,in
mix,3,20,127,100,,
mix,4,20,,,38.1,mm
mix,5,20,,,9,yd
```

Result: 4 valid readings, mean 15.875 mm. The half-inch and 127 mL readings have 12.7 mm and each has 1/2 low-half weight. Low-half uniformity was 40%, the dry quarter correctly marked its positive target unreachable, and the yard entry was excluded with its supplied unit preserved in the ledger. Extracted checksums all matched. Ran the V3 10-test suite, all passed. **Accept for the reviewed offline audit workflow.** No open workflow findings. Physical calibration and representativeness still depend on field observations.

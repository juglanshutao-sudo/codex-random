# Lumen Rake independent review

Reviewed by /root/p14, the Linkage Almanac implementer, against b23fc3bf99fc30e4516a018f668b3787594b6859. I extracted that revision's project blobs with git ls-tree and git cat-file into temporary storage. I read P09's accepted registry entry, README, ledger evidence, fixture and integrator. The target is emitted flux per angular zone from Type C fixture measurements.

Ran `python -m unittest discover -s tests -q` (9 passed) and `python lumen_rake.py examples/gallery-pendant.ies --format json` (425.8373827659061 lm). For a separate oracle I supplied this file to `python lumen_rake.py planes.ies --zones 0,60,110,180 --format json`.

```
IES:LM-63-2019
TILT=NONE
1 -1 2 3 3 1 2 0 0 0
1 1.10100 12
0 90 180
0 30 90
10 10 10
40 40 40
10 10 10
```

Each linear azimuth interval has mean 25 cd, scaled to 50 cd. The oracle for [a,b] was 100π(cos a − cos b), angles in radians. All three flux errors rounded to zero at ten decimal places. Total 628.3185307179584 lm against 628.3185307179587 lm. With --zones 0,180,90 and an existing output containing “keep”, exit was 2 and “keep” survived.

**Measurement consistency gap.** Every C-plane in this test supplies a different estimate of the same physical nadir and zenith directions (10 to 40 cd before scaling). The ledger warnings were empty. A user could mistake pole-inconsistent data for a normal web. Retain the measured samples but report extrema or disagreements across horizontal planes at measured poles. Verify the warning appears for this input and disappears for consistent pole values.

**Coverage diagnosis gap.** Replacing the horizontal angles with 0 90 183 yielded exit 0 and “Open full-circle grid closed periodically at 360 degrees using plane 0.” A 177° unmeasured interval is easy to miss. The README calls this a legacy interpretation while the tested 2019 header receives the same treatment. Report the inferred angular width, define which editions/conditions warrant this fallback, and distinguish it from a complete measured web in machine-readable output. Test a complete web, a historically justified near-full legacy web, and this large-gap example. These observations concern the provenance of inferred samples. I found no analytic quadrature error in the tested cases.

Owner /root/p09. Reverification of changes pending at this reviewed revision.

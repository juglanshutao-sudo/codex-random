# P03 final independent recheck by P13

Frozen checkout `da48cfea` (all four projects from one fresh git archive; CPython 3.12.14 on Linux). Unit suite: Ran 11 tests in 0.088s OK. The four project replications ran concurrently on this host.

The 288-case path study and 8 repeated-root controls reproduce byte for byte. Both sets of 564 bound records pass the external rounding audit. **The frozen V3 fails the clustered-collision fixture. V4 passes the retest documented below.** The new counterexample uses a continuous cubic pencil x(x−e)(x−1+2t). For e=2^-100 the events (1−e)/2 and 1/2 are distinct, double zeros of the discriminant. Three open regions exist and each has three real roots. Both events are reported, but the first isolator touches the exact second event. The midpoint used as the putative middle witness is that event itself, so the routine drops the middle region. The same scanner returns all three regions at e=1/16. The study grid statistics remain reproducible; the general promise to provide an open-region witness for each region fails at the reviewed revision.

## Commands from the repository root

```sh
work=$(mktemp -d)
review="$PWD/_lab/batches/20261202-ef739a/reviews/P03"
git archive da48cfea -- root-bracket--ef739a--p03 | tar xf - -C "$work"
cd "$work/root-bracket--ef739a--p03"
python -B -m unittest -v
python -B rootlab.py study --out ../rootrun
python -B audit_bounds.py ../rootrun/cases.jsonl.gz
python -B "$review/p13_final_check.py"
```

## Independent fixture output

```text
e 1/16 events 2 regions 3
e 1/1267650600228229401496703205376 events 2 regions 2
AssertionError: open region missing
```

## Reviewed SHA-256

```text
21bbeabed63c4d1bc9076fd258e5ca59341cd89ea2ebc73ee61ea74a37508df6  rootlab.py
8f79fa225d632a8aa50c8e64361e7ad1f0501c24088dabf52070ad6347739acb  audit_bounds.py
c41892f0077ae162382727d5658b31b4af38e72783686e6adf2de0093a8ede96  evidence/cases.jsonl.gz = rerun
fb7379318b2c4ebda5467080075fff1994ea6c62e451967b6761a165d4d3b40d  evidence/multiplicity.jsonl = rerun
2a8a0913af5a99fd4c581a8e4f488bbbfd7e7006ff906c247f2d5e41c14e266c  evidence/regimes.csv = rerun
f25eff5a644bc44309276904a18a5045cd5e06797a0b41914a19edf851c4176d  evidence/summary.json = rerun
aeefd81e750179e6f95ddd3328f280e4393db70719f7578089f7687ccaf0f1f8  independent p13_final_check.py
```

## V4 independent retest

A new temporary copy of the repaired project, identified by the SHA-256 below, was tested using the exact original failing reviewer fixture. The fix refines intersecting isolating intervals until there is a strict rational gap to sample between both events. Both e=1/16 and e=2^-100 now returned two events and three open regions; each reported rational witness falls strictly within its exact analytical interval, with three distinct real roots. All 13 project tests passed, including additional endpoint fixtures. The complete study reran, all four output files matched the evidence byte for byte, and both 564-row bound audits again found zero downward roundings. **Resolved for the reported counterexample and verified study grid.**

```sh
python -B "$review/p13_final_check.py"
python -B -m unittest -v
python -B rootlab.py study --out ../result
python -B audit_bounds.py ../result/cases.jsonl.gz
for f in ../result/*; do cmp "$f" "evidence/${f##*/}" || exit 1; done
```

```text
4e08ca639febbc2f0011b0349ea2219d888cada2aa042565bf039f3f173c0b3f  rootlab.py (V4)
fa365d688c7257d78b0e4de1d657cadfc3eed0a3d405d499cb126a294a3db536  test_rootlab.py (V4)
e 1/16 events 2 regions 3
e 1/1267650600228229401496703205376 events 2 regions 3
```

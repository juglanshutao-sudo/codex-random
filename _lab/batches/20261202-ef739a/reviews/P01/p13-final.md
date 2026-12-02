# P01 final independent recheck by P13

Frozen checkout `da48cfea` (all four projects from one fresh git archive; CPython 3.12.14 on Linux). Unit suite: Ran 3 tests in 0.082s OK. The four project replications ran concurrently on this host.

The original two frozen input sets reproduce byte for byte. The balanced and resolution reruns independently checked 126 + 108 unique cases and 1512 + 1296 paired-batch observations, with 3/3 first positions for each algorithm on every input. The independent band audit recalculated practical classifications and median crossings. In the resolution grid, the reversed-order transitions shifted one grid interval on this host for both lengths. This is a counterexample to reading the recorded adjacent interval as an invariant boundary; the paper limits its own claim to sampled timings. Raw replay CSVs and JSON are compressed alongside this review. No blocking finding.

## Commands from the repository root

```sh
work=$(mktemp -d)
review="$PWD/_lab/batches/20261202-ef739a/reviews/P01"
git archive da48cfea -- scar-front--ef739a--p01 | tar xf - -C "$work"
cd "$work/scar-front--ef739a--p01"
python -B -m unittest -v
python -B scar.py supplement balanced ../balanced
python -B scar.py supplement resolution ../resolution
python -B audit_supplement.py ../balanced ../resolution
python -B "$review/p13_final_check.py" evidence/v2 evidence/v3 ../balanced ../resolution
```

## Independent fixture output

```text
evidence/v2 band counts [('bit', 26), ('near-or-mixed', 8), ('sparse', 8)] crossings [(128, 'reversed', 1, 4), (128, 'shuffled', 0, 0.25), (128, 'shuffled', 0.25, 1), (512, 'reversed', 0, 0.25), (512, 'reversed', 1, 4), (512, 'shuffled', 0, 0.25), (512, 'shuffled', 1, 4), (1024, 'reversed', 0, 0.25), (1024, 'reversed', 1, 4), (1024, 'shuffled', 0, 0.25), (1024, 'shuffled', 1, 4)]
evidence/v3 band counts [('bit', 18), ('near-or-mixed', 11), ('sparse', 7)] crossings [(512, 'reversed', 1.75, 2.125), (512, 'shuffled', 1.0, 1.375), (1024, 'reversed', 2.875, 3.25), (1024, 'shuffled', 1.375, 1.75)]
../balanced band counts [('bit', 25), ('near-or-mixed', 8), ('sparse', 9)] crossings [(128, 'reversed', 0, 0.25), (128, 'reversed', 0.25, 1), (128, 'shuffled', 0, 0.25), (128, 'shuffled', 0.25, 1), (512, 'reversed', 0, 0.25), (512, 'reversed', 1, 4), (512, 'shuffled', 0, 0.25), (512, 'shuffled', 1, 4), (1024, 'reversed', 0, 0.25), (1024, 'reversed', 1, 4), (1024, 'shuffled', 0, 0.25), (1024, 'shuffled', 1, 4)]
../resolution band counts [('bit', 19), ('near-or-mixed', 11), ('sparse', 6)] crossings [(512, 'reversed', 1.375, 1.75), (512, 'shuffled', 1.0, 1.375), (1024, 'reversed', 2.5, 2.875), (1024, 'shuffled', 1.375, 1.75)]
```

## Reviewed SHA-256

```text
212ba3fd0e4ca04d6c67a5d3661d38fec8acdf624f4e3b0526c6b38439ad25b1  supplemental.py
1a1361b1ebe8986e1f0d139f341972df2091e066163774a531655ec23d889766  audit_supplement.py
5fdaa8b7ac8c89b6ae3de0b55d5040aa274c096e7c59857396a6da6d3076155f  balanced/calibration.csv
a1d8b0043e50a055b1a023d8152b29709934c0773125c758f32120132da9f55f  balanced/cases.jsonl.gz
d7bb67b2644642dd41da6a47e835af4a8dbbda9436425f41a57d11f91f91c802  balanced/pairs.csv
962131375fbea16187e96290430cd08a679695d74e6d6a6d9ed06a7609066d4a  balanced/summary.json
62629285a5a5ec1dd22eaf2421d3b75534623a4e1efcc1c81b6fe4ac7ef6bee1  balanced/trials.csv
1994153de886279b0054bc2e4861fff64158a6cffa119ad19e8e21cbb8207fd1  resolution/calibration.csv
7fbb628115483c63ca7eb2873c42d5d633cf25dd5b76f72e8cd0a99b050d3d29  resolution/cases.jsonl.gz
2c306039cd4da935c8a15d824fbdb5b61da0e93e68eb4ff63fb24accf554a1fe  resolution/pairs.csv
c18af8abb8c8a6f7ea0bd54d0806035692c717115c34630e2a11b873d575f0fb  resolution/summary.json
eea8d6a5af7834780433aa98da93d79328c3b4c8ddf0dd5f672ca4e33994d163  resolution/trials.csv
9ae07af1a1e1fcd4594999af5e0f430357c4538ba1ad9866d16237cac1b7fe24  independent p13_final_check.py
```

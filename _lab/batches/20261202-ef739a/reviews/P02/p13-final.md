# P02 final independent recheck by P13

Frozen checkout `da48cfea` (all four projects from one fresh git archive; CPython 3.12.14 on Linux). Unit suite: Ran 8 tests in 0.085s OK. The four project replications ran concurrently on this host.

Both full quota curves reproduce byte for byte. The 20-voter subset audit replicated half-quota ratio 1.659209624 and all 62 dualities. A fresh maximal-size game has 121 equal active voters, seven zero weights, and weight scale 10^40. Their projected active order is uniform. Reversal selects the same pivotal voter exactly at effective quota 61. At that quota the exact paired/iid risk ratio is 2; at every other effective quota it is 119/120. All 242 ends of quota buckets give the expected exact fractions. No blocking finding.

## Commands from the repository root

```sh
work=$(mktemp -d)
review="$PWD/_lab/batches/20261202-ef739a/reviews/P02"
git archive da48cfea -- pivotal-deal--ef739a--p02 | tar xf - -C "$work"
cd "$work/pivotal-deal--ef739a--p02"
python -B -m unittest -v
python -B pivotal.py sweep --weights 5,3,2,1,1 --budget 128 > ../mixed.csv
python -B pivotal.py sweep --weights 1,2,3,2,1,5,3,2,1,2,4,5,6,7,9,3,2,1,1,2 --budget 128 > ../paper.csv
python -B validate_profile.py
python -B "$review/p13_final_check.py"
```

## Independent fixture output

```text
128 voters, 121 equal active and 7 dummies; 242 quota endpoints, 10^40 scale; exact risks and overlaps agree
```

## Reviewed SHA-256

```text
d570747dac6431ddd2030cbe630238a49298e6954ff2b6e98eb390602516e9ca  power.py
7f4baf5f30481abdec59370a6d6e0f620ed31e7d1e5bc0217c89253bcdb74377  pivotal.py
184a052c479fbdbc30ecbf5065ef76f98334505a61b26da56a12b8b9f9acc3d8  validate_profile.py
14d59a76f224a4b83792d3337117c79e358ae1e329d4d8ef38b936219e791a0e  evidence/quota-mixed.csv = rerun
107f055aab8bdb445e5cbdbd88ef5253ca60ac2562a01df65890b332f848e428  evidence/quota-paper.csv = rerun
881cce556526a36695ae3bc1dd146bd57a687a3509304f4c6e9f39bc5ffa094b  independent p13_final_check.py
```

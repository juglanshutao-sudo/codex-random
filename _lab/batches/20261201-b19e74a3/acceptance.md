# Final archive acceptance for batch 20261201-b19e74a3

**Result: 16/16 project source archives passed the recorded acceptance checks.** Batch QA reviewer `/root/methods`, 2026-12-02 UTC. The table identifies the source tested for each project. Independent review documents may be added in later repository commits. I compared every extracted file with its Git blob ID, 443 files total. All matched.

Python was 3.12.14, with NumPy 2.3.5, SciPy 1.17.0, Matplotlib 3.10.8, Astropy 8.0.3 in the astronomy environment, Node 24.22.3 and Chromium 156.0.8078.79 on Linux. Python Playwright was 1.62.0. The browser tests exercised mobile viewports and touch emulation. Physical phones and hardware print registration were outside these checks.

## Extracting the tested revisions

The following setup uses a fresh temporary directory. Supply the full revision and directory from the table. Commands for each project below run from its extracted directory. The audit machine had an Astropy environment at `/tmp/p05/astro`; a fresh machine can install P05's requirements in its own environment. The two paths under `/tmp/b19e-p10-final-qa` and `/tmp/b19e-p16-final-p10` identify previously completed independent runs in this workspace.

```sh
mkdir -p /tmp/b19e-archive-qa/out
git archive "$revision" "$project" | tar -x -C /tmp/b19e-archive-qa
cd "/tmp/b19e-archive-qa/$project"
```

| Project directory | Final source commit | Archived files |
| --- | --- | ---: |
| [drift-null--b19e--p01](../../../drift-null--b19e--p01/README.md) | `4690b6474a605a5f7bd93762257a0c5b2a88b8a0` | 24 |
| [rack-reuse--b19e--p02](../../../rack-reuse--b19e--p02/README.md) | `a7c045d38d86b618100b6ab33f19030fe2654249` | 25 |
| [gibbs-margin--b19e--p03](../../../gibbs-margin--b19e--p03/README.md) | `ea40b28fd999563839d94b4853930b1155092325` | 23 |
| [delay-ladder--b19e--p04](../../../delay-ladder--b19e--p04/README.md) | `1524b6acb868e6d32a06f8474fafa12e473507dc` | 33 |
| [exposure-weights--b19e--p05](../../../exposure-weights--b19e--p05/README.md) | `e7b04207e08c01f8bbab7698c5af3b3a2fc1e3e8` | 25 |
| [junction-log--b19e--p06](../../../junction-log--b19e--p06/README.md) | `e607499129f1a1bbc68136622d354f0bd635c345` | 19 |
| [coverage-joinery--b19e--p07](../../../coverage-joinery--b19e--p07/README.md) | `822f6dad7b83f1df5464a1114e36ed56beb703ce` | 52 |
| [sky-sentence--b19e--p08](../../../sky-sentence--b19e--p08/README.md) | `83195ba682e5c37c94b66cb66e381dd360e68df6` | 22 |
| [tilt-orchard--b19e--p09](../../../tilt-orchard--b19e--p09/README.md) | `dd55463eb6d556d47e7f37eb90e2057c6dff3212` | 33 |
| [ripple-plate--b19e--p10](../../../ripple-plate--b19e--p10/README.md) | `58f66335b3107caeb0aa9d9f078d44024f893eab` | 29 |
| [score-step--b19e--p11](../../../score-step--b19e--p11/README.md) | `508a36f9e025ecd31d612f18772b75d5eacbe078` | 23 |
| [token-mill--b19e--p12](../../../token-mill--b19e--p12/README.md) | `f838b1fb3ee5c746b64fa17bd0c3556695a05328` | 24 |
| [bell-rota--b19e--p13](../../../bell-rota--b19e--p13/README.md) | `9f22de7e7bf2d5e1dcbe97cb2f1901670f484872` | 23 |
| [causal-postmarks--b19e--p14](../../../causal-postmarks--b19e--p14/README.md) | `ab16593b3be57fdf4dc46e5ccae05d2497f9a47f` | 24 |
| [statement-relay--b19e--p15](../../../statement-relay--b19e--p15/README.md) | `1c976f7eb7ba834e743cc08a645d27358f7731a7` | 28 |
| [bitter-rectangle--b19e--p16](../../../bitter-rectangle--b19e--p16/README.md) | `291e4b09a13faaa2d294204281a5fc8d1e7b5149` | 36 |

## P01 · drift-null

7 tests. The sample emitted 9 variance rows, including the Allan-only m=96 result. All five generated study files matched the archive. All 30 means were within 1.7729 Monte Carlo standard errors.

```sh
python3 -B -m unittest -v
python3 -B drift_null.py analyze evidence/study/example-ramp.csv --m 4 16 48 64 96 > ../out/p01.csv
python3 -B drift_null.py study ../out/p01-study
diff -qr evidence/study ../out/p01-study
```

## P02 · rack-reuse

5 tests. Four requests generated 12 policy events. GD-unit hit 1/5 bytes and LRU hit 0/5. The 45 pairing rows across five seeds reproduced byte for byte.

```sh
python3 -B -m unittest -v
python3 -B rack.py replay examples/small-reuse.csv --capacity 3 --events ../out/p02-events.jsonl > ../out/p02-replay.json
python3 -B rack.py study ../out/p02-study
cmp ../out/p02-study/pairing.csv evidence/pairing.csv
```

## P03 · gibbs-margin

Four registered checks passed. The V2 diagnostic JSON and all 26 continuum rows matched. The generated PNG passed Pillow verification at 1620×639. Fontconfig reported an unwritable cache and Matplotlib used a temporary directory.

```sh
python3 -B margin.py experiment ../out/p03-study
python3 -B review_checks.py > ../out/p03-v2.json
cmp ../out/p03-v2.json evidence/v2-checks.json
python3 -B continuous_checks.py ../out/p03-continuous.csv
cmp ../out/p03-continuous.csv evidence/continuous.csv
python3 -B figure.py ../out/p03-study ../out/p03-figure.png
```

## P04 · delay-ladder

6 tests. The custom 500/500 Ω trace had 129 rows and a median crossing of 1.2524028007 ns. Four stressed or control circuits regenerated the recorded JSON byte for byte.

```sh
python3 -B -m unittest -v
python3 -B ladder.py case --r-ohm 500,500 --c-pf 0.5,1.5 --trace ../out/p04.csv > ../out/p04-case.json
OPENBLAS_NUM_THREADS=1 python3 -B check_custom.py > ../out/p04-stress.json
cmp ../out/p04-stress.json evidence/v2/custom-checks.json
```

## P05 · exposure-weights

9 tests. The supplied RXTE FITS inputs yielded five bins. The first and last have 264 and 62 s of good time out of 300 s. The gap report matched the archived JSON, including the missing-TELESCOP warning.

```sh
/tmp/p05/astro/bin/python -B -m unittest discover -v -s tests
/tmp/p05/astro/bin/python -B exposure_weights.py examples/rxte-bins.fits examples/xte_test.evt.gz --gti-hdu 2 --json --gaps --output ../out/p05.json
cmp ../out/p05.json evidence/rxte-gaps.json
```

## P06 · junction-log

9 tests. Batch conversion exported 8 rows, 4 clean and 4 flagged. The documented exit status 1 preserves the flagged audit. The uncertainty interval 622.81211796–624.23941855 °C matched the archived JSON.

```sh
python3 -B -m unittest discover -v -s checks
python3 -B junction_log.py convert examples/logger.csv ../out/p06-audit.csv --tolerance-c 0.1 || test "$?" -eq 1
python3 -B junction_log.py bounds 24.904 25 --voltage-error-mv .01 --cold-error-c .5 > ../out/p06-range.json
cmp ../out/p06-range.json evidence/ti-range.json
```

## P07 · coverage-joinery

13 tests. The two LCOV inputs merged and reopened with identical counts. The archived cumulative GCC capture agreed at 10 line, 6 branch and 2 function positions. The JSON impact report matched.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B joinery.py merge examples/negative.info examples/range.info --out ../out/p07
python3 -B joinery.py explain ../out/p07 examples/grade.c 8 > ../out/p07-line.txt
python3 -B joinery.py merge ../out/p07/merged.info --out ../out/p07-reopened
cmp ../out/p07/merged.info ../out/p07-reopened/merged.info
python3 -B tools/verify_capture.py --merged ../out/p07/merged.info
python3 -B joinery.py impact evidence/impact-bundle --json > ../out/p07-impact.json
cmp ../out/p07-impact.json evidence/impact.json
```

## P08 · sky-sentence

19 tests. The strict interleaved log produced three episodes and a summary. The TAG-block demo yielded two separate device episodes and a summary.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B sky_sentence.py --strict examples/interleaved.log > ../out/p08-log.jsonl
python3 -B sky_sentence.py --strict examples/tagged.nmea > ../out/p08-tagged.jsonl
```

## P09 · tilt-orchard

All 15,236 model transitions passed the independent oracle. In a SHA-bound isolated Chromium run, reviewer `/root/p15` completed the eight plots, both replay directions, reload, two-tab persistence, touch simulation and narrow-screen checks. I independently verified the engine at this SHA. A redundant browser attempt in my shell stopped at the sandbox's localhost bind restriction. I used the completed isolated-checkout browser run for this acceptance. [Independent Chromium replay](../../../tilt-orchard--b19e--p09/reviews/final.md) · [Campaign run](../../../tilt-orchard--b19e--p09/evidence/v3-browser.txt)

```sh
node tests/engine.mjs
# Prior isolated Chromium replay by /root/p15, documented in reviews/final.md
python3 tests/review.py
python3 tests/browser.py
```

## P10 · ripple-plate

Core tests covered 51 anti-phase nodes, 5 mirror pairs, 540 independent sums, three recipe round trips and seven invalid inputs. The existing isolated Chromium run exported registered films, reloaded the shelf, exercised mobile controls and recomposed 2,160,000 pixels with maximum channel difference 1. I verified its exported ZIP and JSON byte for byte against this archive, checked the three ZIP members and CRC, and matched all five application asset hashes to reviewer `/root/p16`’s separately exercised build. [Browser test record](../../../ripple-plate--b19e--p10/evidence/v3-run.txt) · [Registered export](../../../ripple-plate--b19e--p10/evidence/registered-films.zip)

```sh
node tests/core.cjs
# Existing clean-archive Chromium run with saved output
python3 tests/browser.py /tmp/b19e-p10-final-qa/run
# Independent packaging comparisons against that run
cmp evidence/registered-films.zip /tmp/b19e-p10-final-qa/run/registered-films.zip
cmp evidence/operated.ripple.json /tmp/b19e-p10-final-qa/run/operated.ripple.json
sha256sum -c /tmp/b19e-p16-final-p10/sources.sha256
```

## P11 · score-step

The frozen V3 test log records 11 passing tests. The separate final QA checkout matched all six Python source and test files byte for byte. I inspected its regenerated review and corrected JSON. In my archive the public anchored alignment produced the archived output byte for byte. Its nine-line TSV reopened through `correct` to generate labeled JSON. [Regression run](../../../score-step--b19e--p11/evidence/v3/tests.txt) · [Anchored alignment](../../../score-step--b19e--p11/evidence/v3/confirmed-rehearsal.txt)

```sh
# Recorded full regression invocation at this revision
python3 -m unittest -v
# Independently re-open the saved review through the public CLI
python3 -B score_step.py align examples/rehearsal.json --model examples/model.json --anchor 3:3 --review ../out/p11-confirmed.tsv > ../out/p11-alignment.txt
cmp ../out/p11-alignment.txt evidence/v3/confirmed-rehearsal.txt
python3 -B score_step.py correct examples/rehearsal.json ../out/p11-confirmed.tsv -o ../out/p11-confirmed.json
```

## P12 · token-mill

8 tests. The example emitted four tokens. The compact export had five DFA states. Both the scan JSON and the saved transition table matched the archived records byte for byte.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B token_mill.py scan examples/rules.json examples/source.txt > ../out/p12-scan.json
python3 -B token_mill.py table examples/compact.json --compact > ../out/p12-dfa.json
cmp ../out/p12-dfa.json evidence/compact-table.json
cmp ../out/p12-scan.json evidence/scan.json
```

## P13 · bell-rota

12 tests. The 13-row gallery plan passed independent reopening and verification. The repaired crowded score was exported and replanned into a playable chart.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B bell_rota.py plan examples/gallery.json > ../out/p13-plan.json
python3 -B bell_rota.py verify examples/gallery.json ../out/p13-plan.json
python3 -B bell_rota.py breath examples/crowded.json --format score > ../out/p13-playable.json
python3 -B bell_rota.py plan ../out/p13-playable.json --format chart > ../out/p13-chart.txt
```

## P14 · causal-postmarks

9 tests. The `approve` versus `pitch` query returned `after`. The consistent three-event cut retained sent-but-unreceived `pitch#71`. Both exported JSON results matched their archived examples.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B postmarks.py compare approve pitch examples/desk.jsonl examples/editor.jsonl examples/press.jsonl > ../out/p14-proof.json
cmp ../out/p14-proof.json evidence/compare-approve-pitch.json
python3 -B postmarks.py cut --through pitch --through coffee --through plates examples/desk.jsonl examples/editor.jsonl examples/press.jsonl > ../out/p14-snapshot.json
cmp ../out/p14-snapshot.json evidence/snapshot.json
```

## P15 · statement-relay

17 tests. The out-of-order and overlapping imports persisted three unique source files in SQLite. Reopening the database yielded three active entries and zero holds. The two currencies remained separate at USD 996.35 and EUR 20.2. C-7 returned two account-scoped matches.

```sh
python3 -B -m unittest discover -s tests -v
python3 -B relay.py --db ../out/p15.db import examples/03-final.ofx
python3 -B relay.py --db ../out/p15.db import examples/01-open.ofx examples/02-overlap.ofx
python3 -B relay.py --db ../out/p15.db report --format json > ../out/p15-audit.json
python3 -B relay.py --db ../out/p15.db trace C-7 --format json > ../out/p15-trace.json
```

## P16 · bitter-rectangle

The frozen engine log records agreement on 125 Ferrers shapes, six campaign results and 30 mirror replies. The recorded Chromium run won all six challenges, exported a 43-node proof, tested replay, mobile touch and 320/390/1366-pixel viewports. The fault-recovery replay covers two-tab progress and three worker failures. I verified all 16 source, test, asset and demo hashes, then reproduced the 11-safe-bite starter match byte for byte. [Engine comparison](../../../bitter-rectangle--b19e--p16/evidence/v3-engine.txt) · [Browser run](../../../bitter-rectangle--b19e--p16/evidence/v3-browser.txt) · [Recovery run](../../../bitter-rectangle--b19e--p16/evidence/v2-recovery.txt)

```sh
# Completed engine, Chromium campaign and recovery runs in the archived evidence
node tests/engine.mjs
python3 tests/browser.py
python3 tests/recovery.py
# Independent packaging check and fresh public demo
sha256sum -c evidence/v3-sources.sha256
node demo/first-batch.mjs > ../out/p16-match.txt
cmp ../out/p16-match.txt demo/first-batch.txt
```

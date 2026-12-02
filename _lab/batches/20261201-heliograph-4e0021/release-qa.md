# Heliograph CLI release QA

Pinned source commit `efac37757ada155ba5c5d25f5ea53433f7445d1f`. Executed 2026-12-02 UTC by /root/binomial, the P01 author. P01's run here is an author replay and the other eleven are cross-project release checks. The pre-existing independent project reviews carry separate attribution.

Twelve isolated directories were reconstructed from the specified commit's trees and blob objects under `/tmp/heliograph-release-qa-JmuCf2og`. Every command below ran from its project copy. The smoke workloads used only the shipped local fixtures, with CPython 3.12.14, isolated output/cache locations and one BLAS thread. The twelve suites executed **129 tests, all passing**. All 42 suite and smoke invocations matched their expected exit statuses. A separate reader opened each core output. Project-authored reference data were used only after generation for equality checks.

The tables below record the commands and exit statuses. Each project retains its fixtures and reference outputs. P07 used 120 records in this smoke run. P09–P12 have separate visual QA.

## P01 · Binomial Coverage Atlas

9 suite tests passed. Replayed 31,812 one-sided/point/plateau candidates in 108 cases with direct-sum max error 9.1e−15. Six regenerated study files matched byte-for-byte. PNG decoded at 1575×660.

| Command | Observed exit |
|---|---|
| `python -B -m unittest -v` | 0 |
| `python -B atlas.py audit --n 10 --method wilson --domain .05 .95` | 0 |
| `python -B atlas.py point --n 10 --p .94 --method wilson --count 8` | 0 |
| `python -B atlas.py study --output qa-study` | 0 |
| `python -B check_evidence.py qa-study` | 0 |

## P02 · Braess Court

15 suite tests passed. The diamond's mean equilibrium time increased by 1/2. The reopened 312-row CSV matched the archived sweep byte-for-byte.

| Command | Observed exit |
|---|---|
| `python -B -m unittest -v` | 0 |
| `python -B lab.py compare fixtures/diamond.json --json` | 0 |
| `python -B lab.py sweep --csv` | 0 |

## P03 · Edge Echo

9 suite tests passed. 1,080 method/history cases and 20,160 samples. Reopened raw study files matched the archived data, including decompressed CSV streams. Regenerated figure decoded at 1189×841.

| Command | Observed exit |
|---|---|
| `python -B -m unittest -v` | 0 |
| `python -B edge_echo.py twins` | 0 |
| `python -B edge_echo.py study --out qa-study` | 0 |
| `python -B draw_demo.py --study qa-study --out qa-figure.png` | 0 |

## P04 · Winding Fill Census

10 suite tests passed. Star disagreement area 2696/525 with ten bands. The 56-case area study and 56-case boundary study matched the two committed JSON files byte-for-byte.

| Command | Observed exit |
|---|---|
| `python -B -m unittest -v` | 0 |
| `python -B census.py area examples/star.json --bands` | 0 |
| `python -B study.py` | 0 |
| `python -B boundary_study.py` | 0 |

## P05 · Symbol Shelf

10 suite tests passed. Reopened the relocated symbol shelf containing one release and one unique member. Verification reported no issues. Address 0x401126 resolved to scale_ticks in /src/meter.c at line 4.

| Command | Observed exit |
|---|---|
| `python -B -m unittest -v` | 0 |
| `python -B example/demo.py qa-shelf` | 0 |
| `python -B shelf.py verify --shelf qa-shelf/relocated` | 0 |
| `python -B shelf.py resolve --shelf qa-shelf/relocated --binary qa-shelf/release/meter 401126` | 0 |

## P06 · Station Thread

10 suite tests passed. Aquarium route trace identified 138 pathways and two closed pathway records. The reopened junction report contained 12 directional pairs and the requested L1/L2 closures.

| Command | Observed exit |
|---|---|
| `python -B -m unittest -v` | 0 |
| `python -B station.py data/aquarium place-aqucl --close-facility 925 --pair door-aqucl-atlanticelev 70043` | 0 |
| `python -B station.py data/junction J --close-facility L1 --close-facility L2 --json` | 0 |

## P07 · Script Link

12 suite tests passed. Exported collection JSON matched the archived report. It had three records, two paired groups and six diagnostics. The minimal 120-record scale command reread 120 records, produced 234,483 bytes, and validated every record.

| Command | Observed exit |
|---|---|
| `python -B -m unittest -v` | 0 |
| `python -B script_link.py examples/collection.xml --format json -o qa-report.json` | 0 |
| `python -B evidence/scale.py --records 120` | 0 |

## P08 · Inline Vow

15 suite tests passed. Reopened clean handoff and data-lineage JSON matched archived reports. Clean input had four clear units. The negative handoff had four violation and one review units. V3 data-lineage had one clear and two review units.

| Command | Observed exit |
|---|---|
| `python -B -m unittest -v` | 0 |
| `python -B inline_vow.py examples/handoff.xlf --json` | 0 |
| `python -B inline_vow.py examples/needs-attention.xlf --json` | 1 |
| `python -B inline_vow.py examples/data-lineage.xlf --json` | 1 |

## P13 · Flash Ledger

12 suite tests passed. 748 rows, zero violations for commit-last. The expected failing synthetic publish-first example returned 1. Its 256-byte recoverable flash image matched the committed image. A separate process recovered generation 2 with an empty record window.

| Command | Observed exit |
|---|---|
| `python -B -m unittest -v` | 0 |
| `python -B ledger.py sweep examples/oven.json --output qa-good.csv` | 0 |
| `python -B ledger.py replay examples/oven.json --adapter publish-first --append 4 --cut 20 --image qa-flash.bin` | 1 |
| `python -B ledger.py recover examples/oven.json qa-flash.bin` | 0 |

## P14 · Deb Delta

10 suite tests passed. Both pairs reported differences (documented exit 1). Reopened diagnoses matched both supplied JSON reports. The before/after transition sample had four checksum transitions.

| Command | Observed exit |
|---|---|
| `python -B -m unittest -v` | 0 |
| `python -B debdelta.py --json examples/left.deb examples/right.deb` | 1 |
| `python -B debdelta.py --json examples/before.deb examples/after.deb` | 1 |

## P15 · Calendar Remap

12 suite tests passed. NetCDF was reopened through a separate SciPy reader, confirming 366 rain cells and the coverage variable. The JSON budget classified 361 full, three partial, two empty and the tool reported a zero residual.

| Command | Observed exit |
|---|---|
| `python -B -m unittest -v` | 0 |
| `python -B calendar_remap.py examples/forcing.nc rain --calendar proleptic_gregorian --years 2000 2000 --trace 59 60 132 183 --out qa-rain` | 0 |

## P16 · Steel Triage

5 suite tests passed. Training/demo added 12 cases, second import left all 12 unchanged, review CSV re-opened with 12 rows. A separate SQLite show of uci-1183 matched saved case JSON at revision 2 with two history entries.

| Command | Observed exit |
|---|---|
| `python -B -m unittest discover -s tests -v` | 0 |
| `python -B demo.py qa-steel` | 0 |
| `python -B steel.py show qa-steel/queue.sqlite uci-1183` | 0 |

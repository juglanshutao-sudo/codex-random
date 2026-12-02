# Iterations

## V0 · 2026-12-02 · Placement feasibility

The open question was whether retaining one maximum subsequence could coexist with a stable copy order and a simple physical instruction for every other book. The probe chose its anchors by enumerating subsequences, then performed each move on a Python list using successive destination barcodes. A test would fail upon any mismatch with the independently sorted target. Running `python3 evidence/probe.py` reached that target on all 3,280 rank sequences of length 0 through 7 over three ranks. A book displaced past four neighbours needed one lift. Two class decimals differing at the 18th fractional digit tied under binary float, motivating digitwise comparison. [Probe source](evidence/probe.py) · [Raw results](evidence/v0.txt)

## V1 · 2026-12-02 · Physical scan to verified shelf

Implemented strict UTF-8 CSV ingestion, a narrow LC parser, a longest nondecreasing subsequence with backpointers, a stable target, and a barcode-based replay engine. Replaced exhaustive anchor selection with binary-search tails and replaced list searches on each move with linked neighbours. Added the two-file scanner workflow for circulation desks that export barcodes and spine labels separately. It carries the physical line of both source records into the plan.

Ran the following from the project directory.

```sh
python3 shelf.py plan examples/cart.csv
python3 shelf.py plan examples/scanner.csv --catalog examples/catalog.csv --json > evidence/catalog-plan.json
python3 shelf.py replay examples/scanner.csv --catalog examples/catalog.csv evidence/catalog-plan.json > evidence/repaired.csv
python3 shelf.py plan evidence/repaired.csv
python3 shelf.py plan examples/blocked.csv
python3 -m unittest -v test_shelf
```

The nine-volume fixture required three relocations. Replanning the replay output required zero. Unsupported dates and local suffixes in the negative fixture blocked the complete plan with two source lines. The 15 tests covered every six-book permutation against shortest distances in the physical move graph (720), every length 0–6 sequence over three keys against exhaustive subsequences (1,093), a 5,000-volume shuffle, and CLI/schema/file failures. The 5,000-volume run also replayed every instruction with plain list removal/insertion as a separate execution model. [Test run](evidence/tests-v1.txt) · [Demo](evidence/demo.txt) · [Second planning pass](evidence/second-pass.txt)

The Yale, Kent State, OCLC and LC references were opened or searched on 2026-12-02. Their specific filing examples and remaining product gaps appear in the [README](README.md). The examples are synthetic and the workflow has not been piloted on a physical library shelf. Owner verification used Python’s standard-library test runner and the Superpowers verification-before-completion skill. V1 is available for independent review.

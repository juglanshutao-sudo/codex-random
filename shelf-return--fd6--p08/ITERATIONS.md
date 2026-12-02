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

## V2 · 2026-12-02 · File and pipe decoding

The independent P05–P08 tool review found that invalid UTF-8 in an unused catalog label blocked a file but slipped through stdin. Reproduced the reviewer's probe at V1 and added a byte-for-byte path/pipe regression. Before the fix, the file exited 2 and the pipe exited 0 with 311 bytes of instructions. Using the same strict UTF-8 decoder, BOM handling and untranslated newline mode on both sources fixed that case. A UTF-8 non-ASCII label on an unscanned book remains valid, and embedded CRLF in a scanned label survives JSON and CSV. The regression failed on the old pipe behavior and passed after the change. All 16 tests passed at V2. [Failure](evidence/review-baseline.txt) · [Owner rerun of reviewer probe](evidence/review-fix.txt) · [Suite](evidence/tests-v2.txt)

## V3 · 2026-12-02 · Verify the physical result

The initial replay could certify a list of instructions even if a worker missed a move or replaced a volume with an unexpected one. Added a field check that takes a saved V1-compatible plan and a fresh barcode-only scan. It validates the embedded inventory and replays the original plan before comparing barcode identities and positions. With matching membership it computes a second minimum-move witness against the saved target, preserving the original relative order of equivalent copies. With a membership discrepancy it reports missing and unexpected volumes, their positions and the minimum to order the matched subset. Full relocation instructions become available once membership reconciles.

Three physical-order fixtures model successive points in a synthetic repair. In both of the first two scans the row count is correct. The first nevertheless contains a substituted barcode and one lift among eight matched books. The second restores membership and needs one lift (D-102 before D-088). The final scan matches all nine target positions. The verification command returns exit codes 1, 1 and 0 respectively. The regression suite applies the remaining instructions to a separate list, rescans the result through stdin and also exercises swapped equivalent copies, malformed embedded provenance, damaged plans, duplicates and empty shelves. All 21 tests passed. [Command transcript](evidence/rescan-transcript.txt) · [Discrepancy JSON](evidence/rescan-mismatch.json) · [Tests](evidence/tests-v3.txt)

Reproduce with `python3 -B -m unittest -v test_shelf` and the three rescan commands in the README. The archived fix run records the original independent probe rerun by the owner. Rescan exercises a field workflow with synthetic scans. Checking label changes on the shelf still requires a fresh labeled inventory.

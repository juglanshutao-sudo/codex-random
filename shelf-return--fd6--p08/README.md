# Shelf Return

Read one library shelf from left to right and get a numbered list of volumes to move. Each instruction names a barcode, its spine label and the book it should immediately precede. In the example, a worker can leave six of nine books in place.

## Try the example

Python 3.10 or later, standard library only. Run from this directory.

```sh
python3 shelf.py plan examples/cart.csv
python3 shelf.py plan examples/cart.csv --json > plan.json
python3 shelf.py replay examples/cart.csv plan.json > repaired.csv
python3 shelf.py plan repaired.csv
```

The last command reports zero relocations. Replay simulates the saved instructions against the original scan. To check the physical work against the saved target, scan the barcodes again and use the rescan command below. [Sample move list](evidence/demo.txt) · [Replay output](evidence/repaired.csv)

### Take a scan

Supply a UTF-8 CSV with the exact header `barcode,call_number`. Each row represents one volume. Barcodes are unique, case-sensitive strings of visible ASCII characters without spaces. Keep leading zeros. For a multiline spine label, quote the entire field. The file can use LF or CRLF. A header-only file represents an empty shelf.

A scanner that supplies only identifiers can use a CSV with header `barcode` and a separate catalog extract with header `barcode,call_number`. The scan establishes physical order. The catalog can contain extra items. Its barcodes must be unique, and each scanned barcode must resolve to a supported label.

```sh
python3 shelf.py plan examples/scanner.csv --catalog examples/catalog.csv --json > catalog-plan.json
python3 shelf.py replay examples/scanner.csv catalog-plan.json --catalog examples/catalog.csv
python3 shelf.py --help
```

Use `-` for one input on stdin. Source errors go to stderr with exit code 2 and suppress the entire plan. Diagnostics use the starting physical line of a CSV record. The saved plan includes original labels, scan line numbers, catalog line numbers when applicable, untouched barcodes, instructions and the target shelf. Replay checks that the original records and line references match, verifies the minimum, then executes the saved instructions by barcode.

### Follow the move list

Start with the shelf in scan order, then carry out each numbered instruction from top to bottom. Lift the named volume and insert it immediately left of its named neighbour, or at the far right when the instruction says so. The neighbour is identified by barcode even when a previous step moved it. Positions in a scan cease to be reliable after the first move. In JSON, `"before": null` means the right end.

### Verify the physical shelf

Carry the saved JSON plan to the shelf. Read every barcode again, left to right, into a fresh CSV with the single header `barcode`. The plan contains the inventory and target order, so only these two files are needed.

```sh
python3 shelf.py rescan evidence/catalog-plan.json examples/rescan-incomplete.csv
python3 shelf.py rescan evidence/catalog-plan.json examples/rescan-pending.csv
python3 shelf.py rescan evidence/catalog-plan.json examples/rescan-confirmed.csv --json
```

The first example has nine scans but one missing and one unexpected volume. It names the missing volume's label and expected position, gives the unexpected volume's observed position, and measures how many lifts would order the eight matched volumes alone. Reconcile the membership and rescan for a full move list. In the second example every volume is present and one lift remains. The third matches the saved target. [Three CLI runs](evidence/rescan-transcript.txt) · [Machine-readable discrepancy](evidence/rescan-mismatch.json)

The check targets exact barcode positions, including the order of copies whose filing keys tie. A switched pair of such copies can satisfy the filing policy while still differing from the saved target. The saved plan supplies the spine labels for rescan instructions. Relabelled books require a new scan with current labels and a new plan. Exit code 0 confirms the exact shelf, 1 reports valid discrepancies and 2 signals invalid input. An inventory mismatch produces `null` for the JSON move list. Every returned full move list is recomputed from the latest observed order.

## Filing policy

The parser supports one explicit subset for LC-style monographs.

| Field | Interpretation |
| --- | --- |
| Class letters | One to three uppercase ASCII letters. The first belongs to A–H, J–N, P–V or Z. Letters file alphabetically. Prefix syntax does not establish that an LC schedule assigned the class. |
| Class number | One to four whole-number digits, with an optional dot and one or more decimal digits. The whole and fractional parts file numerically. |
| Cutter(s) | One or more sequences each containing one uppercase letter and one or more digits. A preceding dot is optional. File each letter alphabetically and its digits as a decimal fraction. A leading zero in the fraction matters. |
| Date | Optional final four-digit year, starting with 1–9 and separated by whitespace. Equal class and Cutter tuples file undated first, then by year. |

Space, tab and line breaks are allowed between components, around dots and between a Cutter letter and its digits. Digit strings must be contiguous. Lexicographic comparison of fractional digit strings after trimming trailing zeros gives exact decimal comparisons without a floating-point conversion. Equal filing keys retain their original scan order. The raw label remains available for identification.

Local flags, copy and volume designators, work letters, date ranges, ordinals and MARC subfield syntax need staff interpretation. For instance, `QA10 .A3 v.2` produces an error. An uppercase sequence such as `V2` in a Cutter position is syntactically a Cutter here. Use this policy only for sections where that interpretation fits. The scanner and catalog modes read exports and make no catalog edits.

## Why the move count is minimal

Every untouched book retains its order relative to every other untouched book. Those books must therefore form a nondecreasing subsequence of the scan’s filing keys. If its maximum length is L among n books, any solution has to lift at least n − L books. The planner uses binary search on the smallest achievable tail of each length and stores predecessor links to reconstruct one such subsequence.

Stable sorting gives the target order. Walk the target from right to left. For each book outside the retained subsequence, insert it immediately before its successor, or at the end when it has none. With the retained books already in relative order, each placement sets the book’s order against the anchors and already-placed volumes. After the last step the entire shelf matches the target. Every moved book is lifted exactly once, meeting the lower bound. Multiple optimal lists can exist.

Planning uses O(n log n) filing-key comparisons and O(n) auxiliary slots. A key comparison may traverse shared label prefixes. Doubly linked barcode neighbours make replay O(n + moves) after ordering checks. The objective counts single-volume removals and insertions on one continuous shelf with room for reinsertion. Walking distance, packing shelf bays and inter-room routing require additional information.

## Evidence and provenance

```sh
python3 evidence/probe.py
python3 -m unittest -v test_shelf
python3 shelf.py plan examples/blocked.csv
```

The last command is a deliberate rejection. Saved results include the [blocked records](evidence/blocked.txt), [V0 enumeration](evidence/v0.txt), [V3 test run](evidence/tests-v3.txt) and [catalog plan with source rows](evidence/catalog-plan.json). Review history and measured changes are in [ITERATIONS.md](ITERATIONS.md).

- Yale’s shelflist order supplies the TR647 decimal Cutter sequence, two-Cutter ordering and the undated-before-dated rule used in the tests. Its other local practices illustrate the boundary of this policy. [Yale University Library](https://web.library.yale.edu/book/export/html/820)
- Kent State’s shelving tutorial covers alphabetic class lines, numeric class lines and split spine labels. The CSV fixtures exercise multiline input. Its volume, copy and location rules remain outside the supported grammar. [Kent State University Libraries](https://www.library.kent.edu/university-libraries/library-congress-tutorial-call-number-and-shelving)
- OCLC describes a three-digit class-decimal pattern in WMS, including a fourth-digit example that can enter a fallback sort. The test files 76.315, 76.3155 and 76.316 within the same class using all digits. The comparison is with OCLC’s published behavior. WMS and Digby were not run. [OCLC Support](https://help-it.oclc.org/Metadata_Services/WorldShare_Record_Manager/Additional_resources_for_WorldShare_Record_Manager/How_call_number_sorting_works_in_WMS)
- LC’s training material explains why a final zero adds no filing value to a Cutter. That motivates treating equivalent fractional representations equally. [LC Classification instructor manual, session 5, slide 20](https://www.loc.gov/catworkshop/courses/fundamentalslcc/pdf/classify-instr-manual.pdf#page=176)

The referenced institutions are sources on filing practice. The code, sample barcode assignments, shelf arrangements and demonstrations were created for this project. No patron or holdings records were used. [MIT license](LICENSE)

# SpreadLedger

Reconcile one digitized newspaper issue with a physical collation sheet. For an accession reviewer, the actionable unit is a leaf in a particular issue and section. One leaf can point to a TIFF master, JPEG 2000 service image, PDF derivative and ALTO transcription. Opening the generated register shows the source row, candidate delivery position, individual file records and article links together.

## Try a documented delivery

Python 3.10+ with its standard library. Work from this directory. Choose a new output directory for each run. These commands neither edit the METS nor open its external URLs.

```sh
python3 spreadledger.py examples/national-tribune-18981110.xml \
  --collation examples/tribune-collation.csv --out /tmp/spread-tribune
python3 spreadledger.py examples/defects.xml \
  --collation examples/defects.csv --out /tmp/spread-defects
python3 -m unittest discover -s tests -v
```

Open `/tmp/spread-defects/review.html` in a browser. Expand **L5**, follow **Inspect delivery 2**, then expand that position. The duplicate supplement can belong to L5 or L6. Follow **Compare whole-issue mappings** to expand the two complete assignments. Each pairs L1 with delivery 1 and allocates delivery 2 to exactly one supplement leaf. Its master has a filename, but the second pointer names an undefined FILEID. L2 needs comparison with the source. L3 records a gap predating digitization. L4 is a blank that the example agreement permits the vendor to omit. The project includes the [generated defect register](evidence/defects/review.html) and the [real issue register](evidence/tribune/review.html).

The real METS describes eight delivery positions and 32 file records. Position 1 has reel sequence 529, filename `0528.tif`, MODS page extent start 1 and no printed page number. The example CSV is a **training transcription built from that same XML**. The eight correspondences exercise extraction; they do not independently establish that the historic source was complete. The second scenario is entirely synthetic.

## Use your own issue

```sh
python3 spreadledger.py /collection/issue/issue.xml --collation collation.csv \
  --asset-dir /collection/issue --out ./issue-review
```

Omit `--collation` for a delivery inventory alone. Point `--asset-dir` at the directory relative to which local FLocat references resolve. With it the tool checks regular-file existence and flags absolute paths, escapes, remote URIs and missing files. Without it every location is explicitly unchecked. Presence says nothing about file bytes, completeness of a scan, OCR quality or digital signatures.

**Inputs.** Use the exact UTF-8 CSV header in [the template](examples/defects.csv). Input order is physical reading order. Preserve identifier strings including leading zeroes.

| Field | Meaning |
|---|---|
| source_id | Required unique record from the institution's physical sheet |
| section, label | Section and printed mark, transcribed literally; leave unknowns empty |
| source_status | `present` or `blank_required` expects a scan. `blank_optional` permits omission under your agreement. `source_missing` records a pre-existing loss |
| reel, frame | Optional frame anchor. A frame requires a reel; use identifiers as written in the METS |
| note | Free-text physical evidence or local policy |

**Outputs.** The JSON inventory preserves all file groups, hrefs, MIME/USE values, page divisions, logical evidence, per-page problems and issue notices. The CSV expands ambiguous records into one row per possible position and carries JSON arrays for files and reasons. `may_be_unmatched` on a source row means an equally scoring solution leaves it unpaired. `may_be_extra` in the JSON is its delivery-side counterpart. An unplaced delivery row has no source ID. UTF-8 CSV fields retain literal source text; import them as text into spreadsheets. Zero exit means a report was produced, including cases with unresolved evidence. Invalid input exits 2. Output publication requires a new directory.

### Reconciliation policy

1. Select the single PHYSICAL structMap, or a single untyped page map as used by the National Tribune. Walk nested sections and pages. Apply numeric ORDER among siblings when complete, positive and unique. Otherwise preserve document order and flag partial/conflicting values. Position, local ORDER, MODS extent sequence, printed label (ORDERLABEL or MODS page-number detail), reel and frame remain separate.
2. Resolve page DMDID and file pointers (including nested area FILEID). File USE takes precedence over inherited file-group USE. Logical headings with direct file/area references or explicit smLink endpoints gain evidence-backed page positions. Preserve contradictory link and file evidence, undefined references, unassigned files and shared file pointers for reviewer inspection.
3. Compute a maximum-weight, order-preserving matching. A qualified reel/frame agreement outranks all available weaker evidence combined. Compatible matching printed labels earn two points and an agreeing named section adds one. Known reel/frame disagreement vetoes pairing. Without a matching frame, known section disagreement vetoes pairing. Unknown printed labels require a qualified frame. Each frame match also earns the same optional label/section corroboration. A frame-backed printed-mark or section discrepancy remains a contradiction.
4. Compare prefix and suffix optimum scores for every match and gap edge. All supported alternatives survive, including a unique candidate position paired in only some solutions. A sole unavoidable candidate means metadata agreement under this policy. A source gap with a counterpart becomes a contradiction. Asset checks and recorded file-reference defects remain inspectable. Each row lists every possible position. The whole-issue section shows how choices can coexist. The report stores up to eight distinct complete assignments, gives all unpaired leaves and extra deliveries for each, and flags additional solutions when present. JSON exposes the same mapping examples as position arrays indexed by `mappings.source_order`, with `null` for an unpaired leaf. The row-level candidate sets stay exhaustive when the display is capped.

The solver uses O(source leaves × delivery pages) time and memory and limits a single issue to one million grid cells. The method cannot identify a visually incorrect scan whose metadata agrees, infer the original layout of a bound volume, infer missing numbers, or prove that missing evidence represents a lost scan. Swapped leaves may yield competing gaps. Multi-issue batches, METS2, external mdRef, XML Base, arbitrary logical-to-logical link graphs and image comparison are outside the supported input profile. Page-specific metadata must be embedded inline MODS. Region coordinates in area pointers are not interpreted. Content-divisions sharing a file are flagged for inspection.

## Source, licensing and comparators

* **Actual demand.** The Library of Congress guide records defective, missing and blank pages during source collation. Its inspection example distinguishes faint source printing from washed-out filming using the earlier sheet. This motivates an independent reception check. Adoption of this particular CSV was not studied. [Collation and Bibliographic Preparation](https://guides.loc.gov/directory-of-us-newspapers/collation-bibliographic-preparation)
* **DVV 2.3.** Its April 2023 guide describes batch validation, digital signatures and viewing. SpreadLedger consumes issue structure and adds physical-sheet correspondence. It does not certify NDNP conformance. [DVV guide](https://www.loc.gov/ndnp/tools/DVV2UserGuide_04_07_2023.pdf)
* **University of Oregon Newspaper Curation App.** Its technical workflow separates metadata work, issue XML generation, batch building and reviewer decisions. Here the receiving reviewer works from the generated package and a separate sheet. [Technical workflow](https://uoregon-libraries.github.io/newspaper-curation-app/workflow/technical/)
* **Open ONI.** Its batch instructions distinguish issue XML and reel targets, optional BagIt verification, and the validated issue-file naming convention. This utility focuses on one issue and can run without an ingest service or images. [Create Your Own Batch](https://github.com/open-oni/open-oni/wiki/Create-Your-Own-Batch)
* **Public example.** The supplied `examples/national-tribune-18981110.xml` is an unmodified METS metadata file created by the Library of Congress, Washington, DC, for the *National Tribune* of 10 November 1898 (LCCN sn82016187, batch dlc_harry_ver01). SHA-256 `aa0694d6dda75995844c8157d5f279cba1f714c0328eb5be3a4f99b907219639`. U.S. federal government metadata, public domain in the United States; no page images or OCR body are included. The Library's general rights guidance applies to individual collection items. [NDNP's catalogue of validated examples](https://www.loc.gov/ndnp/guidelines/examples.html) · [Exact issue XML](https://tile.loc.gov/storage-services/service/ndnp/dlc/batch_dlc_harry_ver01/data/sn82016187/00211102366/1898111001/1898111001_1.xml) · [LOC rights](https://www.loc.gov/legal/)
* Original code, authored fixtures and documentation are distributed under [MIT](LICENSE). The three comparison products supplied no source code or runtime components.

The [iteration record](ITERATIONS.md) and [solver tests](evidence/tests-v3.txt) and [current browser checks](evidence/browser-v3.txt) capture the experiments. The optional browser verification script uses Pillow, Playwright for Python and system Chromium at `/usr/bin/chromium`. After installing both, run `python3 evidence/check-report.py`; the report itself has no browser library or network dependency.

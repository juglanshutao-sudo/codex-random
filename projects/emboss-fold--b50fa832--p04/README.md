# EmbossFold

Plan the bound volumes of an already-transcribed braille book. Enter a maximum number of physical sheets and get a new Portable Embosser Format (PEF) file and a sheet-by-sheet crosswalk back to the source. For a damaged sheet, use its volume-local sheet number to regenerate both original sides.

## Run a job

Python 3.10+ with lxml 5.x or 6.x is required. These commands start in the directory containing this README.

```sh
python -m pip install -r requirements.txt
python embossfold.py pack examples/workbook.pef --sheets-per-volume 3 --out packed-job
python embossfold.py replace examples/workbook.pef --sheet 1:2 --sheet 1:4 --sheet 2:1 --out repair-job
```

Each command creates a new directory with `book.pef` and UTF-8 `sheets.csv`. The parent directory must exist. Existing jobs are protected. The exit status is 0 for a written job and 2 for a rejected request. The first command assigns seven source pages to two volumes as follows.

| New volume | New sheet | Source volume.sheet | Front page | Back page |
|---:|---:|:---|---:|:---|
| 1 | 1 | 1.1 | 1 | 2 |
| 1 | 2 | 1.2 | 3 | Blank at duplex section end |
| 2 | 1 | 1.3 | 4 | Blank in simplex |
| 2 | 2 | 1.4 | 5, an intentional empty page | Blank in simplex |
| 2 | 3 | 2.1 | 6 | 7 |

The second command retrieves the last sheet of the first duplex section, the empty simplex page and the final duplex pair. Each selection refers to the PEF supplied on that command. To reprint sheet 2 from output volume 2 after binding, run `python embossfold.py replace packed-job/book.pef --sheet 2:2 --out repair-bound-job`. Ranges such as `--sheet 1:2-4` are inclusive. Repeated or overlapping selections print each sheet once in book order.

## Verify a finished binding or replacement job

The operator can check the two files that will travel together before sending the PEF to the embosser. Supply the source, the finished directory and the original job limit or the requested damaged-sheet list. The checker reads each XML separately, resolves the rows and line gaps, assigns fronts and backs from page parity and compares the results with every row of the CSV.

```sh
python embossfold.py verify packed-job examples/workbook.pef --sheets-per-volume 3
python embossfold.py verify repair-job examples/workbook.pef --sheet 1:2 --sheet 1:4 --sheet 2:1
```

For the workbook the first check reports five sheets in volumes of two and three sheets. Three sheets changed volume-local address. Verification checks the volume budget, paper size, intact sections, justified volume cuts, full selection, exact braille row sequences, implicit blank sides and every CSV coordinate and digest. A mismatch exits 2 and identifies the first affected sheet when possible. These checks cover the physical plan and row data. Use the optional `--schema` when the job also requires published PEF grammar validation.

## Production rules

- Every section begins on a fresh recto. Each pair of duplex pages uses one sheet. An odd final duplex page consumes a sheet, as does every simplex page. An empty page element consumes its assigned side.
- Sections stay intact and in reading order. Starting at the first section, each volume takes the longest prefix that fits the budget and has identical effective column and row dimensions. Under these constraints this yields the fewest volumes. Any valid first volume ends no later than the greedy cut. Moving the cut forward leaves a suffix that fits within the remaining volumes, and the argument repeats. The last volume can be short. Duplex and row gap may change at section starts within one volume.
- Optional `--max-cols 40 --max-rows 25` on `pack` enforce an equipment envelope in braille cells and rows. A section exceeding either limit or the sheet budget fails with its original volume/section address. Each page also has to fit its own declared geometry. Each row costs four dot-height units plus its resolved following row gap, including the final row's gap, consistent with the DAISY Schematron check.
- The document metadata and section/page/row content are carried forward. Inherited geometry, duplex and row gaps are resolved before sections move. A copied section has explicit defaults, while page and row overrides keep their scope. Extension attributes retain in-scope XML prefix bindings, including aliases and locally shadowed names used in attribute values. No normalizing braille whitespace, wrapping lines or changing page text. The output retains the source identifier. The source and job directory identify which physical plan an audit belongs to.
- This profile covers straight-bound simplex and interpoint sheets. Covers, separator stock, saddle-stitch imposition, driver-added blanks, printed-in-braille volume labels and device feed direction require production decisions outside this planner. A transcriber should check any pre-existing volume references after rebinding. File-level conditions were verified. No physical embosser or binding operator participated in the test.

## Read the crosswalk

All addresses start at 1. `volume`, `sheet` and `section` name the output. `source_volume`, `source_sheet` and `source_section` name the source. The sheet and section counters restart within each volume. `recto_page` and `verso_page` are document-wide source XML page ordinals. The corresponding `*_section_page` columns count within the original section. `verso_state` gives the reason when a back carries no source page. That back has an empty digest. A present empty page has the SHA-256 digest of the UTF-8 string `[]`.

Columns `cols`, `rows`, `rowgap` and `duplex` encode the effective section defaults. Each page digest hashes its ordered `[[row text, effective row gap], …]` as compact UTF-8 JSON with literal Unicode. Distinct empty lines, braille blank cells, dots 7/8 and effective per-row spacing participate in that fingerprint. The actual braille rows remain in the PEF. XML encoding, namespace prefixes and indentation may differ.

## Validation and reproduction

The CLI checks the PEF 2008-1 namespace, required geometry and basic head/body structure, braille cell repertoire, row widths and physical line heights. Namespaced metadata is preserved. The supported embossing body is the direct volume/section/page/row hierarchy. Volume-level extension attributes and extension children in the embossing hierarchy are rejected because their meaning after regrouping is unspecified. For full input and output grammar checks, pass `--schema path/to/pef-2008-1.rng` to either command. The default geometry checks do not validate the entire metadata vocabulary. [PEF specification and normative grammar](https://braillespecs.github.io/pef/pef-specification.html)

```sh
python -m unittest discover -s tests -v
python spike/v0.py examples/workbook.pef
python tests/interop.py
```

The first two run offline. The last downloads the published schema and three hash-checked DAISY test fixtures into a temporary directory. For an offline rerun, provide `--inputs path/to/local-samples --schema path/to/pef-2008-1.rng`. Download paths and expected SHA-256 values are in `tests/interop.py`. The fixtures come from DAISY project interoperability tests, not a production customer book. Their raw XML dates include a timezone suffix rejected by the normative PEF date pattern. The probe confirms strict rejection, compares every page after packing the untouched input, and separately tests strict processing on a disposable copy that changes only the date. No third-party test documents or schema are redistributed. [Pinned DAISY fixture directory](https://github.com/daisy/pipeline-mod-braille/tree/4aa40ac0c1106e6b8ff03e4dbe79967c90affa2a/pef-utils/pef-utils/src/test/resources)

`examples/workbook.pef` is original synthetic verification material. `evidence/packed/` and `evidence/replacements/` contain real outputs from it. Unit tests include malformed input, geometry transitions, section and row-level inheritance, Unicode and a brute-force cut oracle. See [release test output](evidence/v3-tests.txt), [verification examples](evidence/v3-job-check.txt) and [DAISY interoperability results](evidence/v3-interop.txt).

## Place in a braille workflow

BrailleBlaster documents saving a whole transcription as PEF and selecting embossed page ranges. Dotify CLI embosses, validates and splits a PEF at its existing volume boundaries. DAISY Pipeline formats structured source into PEF before conversion to an embosser-ready format. EmbossFold accepts that already-paginated intermediate and computes bounded, section-preserving volume cuts with source sheet addresses. The published workflows establish the input and the need to distinguish pages from physical sheets. Frequency of rebinding and replacement in production has not been measured. [BrailleBlaster manual, Save BRF/PEF and Emboss](https://www.brailleblaster.org/docs/manual/manualV2.php) · [Dotify CLI](https://github.com/brailleapps/dotify-cli) · [DAISY ZedAI to PEF](https://daisy.github.io/pipeline/modules/braille/zedai-to-pef/doc/) · [DAISY geometry rules](https://github.com/daisy/pipeline-mod-braille/blob/4aa40ac0c1106e6b8ff03e4dbe79967c90affa2a/pef-utils/pef-utils/src/main/resources/schema/pef-2008-1.sch)

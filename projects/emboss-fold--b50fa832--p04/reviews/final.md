# EmbossFold independent final review

**Pass.** Packing and whole-sheet replacement preserved the qualified annotation that lost its binding in V1. The new verifier accepted both correct jobs and identified the first incorrect coordinate in a separately altered replacement ledger.

Reviewer task `/root/file_release` · Project `20261201-b50fa832-P04` · Reviewed source `74cdc0425f5ed9cb0877caefc4da0ff6a91e7221`. Fresh runs on 2026-12-02 between 02:08 and 02:12 UTC used Linux x86_64, CPython 3.12.14, lxml 6.1.1 and the PEF RNG with SHA-256 `42530b9834f5fc03968cf00ded306f6fa780b14732e9a135d8aca6b31072f6d0`.

| Check | Decision and observed output |
|---|---|
| Full suite | Pass. `python -B -m unittest discover -s tests -v` ran 16 tests in 5.672 s, all passed. These include row and row-gap changes, ledger truncation, implicit versus explicit blanks, and nested namespace shadowing. |
| V1 QName binding, pack and replace | Pass. In the demo workbook I bound `typ` on source volumes 1 and 2 to different URIs, ending in `:v1` and `:v2`. The first section of each volume carried `ed:table="typ:Literary"` under `urn:editorial`. After parsing the two actual output PEFs, the lexical value resolved on each section to the correct original URI and local name, in original order. Pack and replace both passed strict validation. Independent source SHA-256 `d5aabe700856082240ce6b09440739ead80691885e79ec4ad344bf190cc4e5e2`. |
| V3 pack verification | Pass. At a three-sheet budget the workbook became two volumes containing 2 and 3 sheets. Verification reported 5 sheets, 7 source pages and 3 changed volume-local addresses. |
| V3 replacement verification, independent edge | Pass. Unordered selections `2:1, 1:1, 2:1` produced two sheets with four pages. Verification against the same requests passed. Swapping the two ledger recto page numbers while leaving both PEFs intact exited 2 with `output v1/sheet1 (source v1/sheet1): ledger recto_page is '6', expected '1'`. |
| DAISY interoperability | Pass. All three pinned published inputs packed and preserved page rows, gaps and layouts. The 50-page case verified 25 sheets across volumes of 10, 10 and 5, including 20 changed addresses. Strict validation rejected the published timezone-bearing date and accepted the date-normalized derivative and its output, as documented. |

Commands ran from the source snapshot. The disposable probe was `/tmp/file-release-20261202/P04/probe.py`. The independent pack and replacement PEF hashes were `88860128dec33d1a1f87767c03d7ccdace93fde7c1d36189618fbb0ed12f6b37` and `4dddfb37a7b4b2f3d819a577f3609f6835d1ae7868411d48556dcf7d531a3aae`.

```sh
python -B tests/interop.py --inputs /workspace/scratch/pef-samples --schema /tmp/ember-p04/pef.rng
python -B embossfold.py pack namespace.pef --sheets-per-volume 3 --schema /tmp/ember-p04/pef.rng --out pack
python -B embossfold.py verify pack namespace.pef --sheets-per-volume 3 --schema /tmp/ember-p04/pef.rng
python -B embossfold.py replace namespace.pef --sheet 2:1 --sheet 1:1 --sheet 2:1 --schema /tmp/ember-p04/pef.rng --out replace
python -B embossfold.py verify replace namespace.pef --sheet 2:1 --sheet 1:1 --sheet 2:1 --schema /tmp/ember-p04/pef.rng
```

No open file-level finding. This review used PEF and CSV artifacts. Physical embossing and feed direction require equipment testing.


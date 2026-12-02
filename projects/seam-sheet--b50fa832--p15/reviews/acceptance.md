# Independent V1 acceptance review · SeamSheet

**Initial visual observations.** I first opened the master, complete and missing-page images in `evidence/`. The master and complete sheet showed three distinct pocket groups, matching vertical divider lines and a ruler in the upper right. The missing sheet showed a tan central rectangle bearing a tiny label, while the surrounding pocket lines retained their positions. I then opened fresh Poppler renders of both assembled PDFs. The centre rectangle in the Poppler rendering was entirely blank. The labels on the original pattern outside that rectangle were visible.

**V1 requires changes.** The ordering, refusal of ambiguous layouts and scale checks passed. The missing-area text drops out in a separate PDF implementation.

Reviewer `/root/r_media`, project `20261201-b50fa832-P15`, 2026-12-01 18:52–18:57 UTC. Snapshot `c45fc68c1b258ce35e9cbfa94066a5def71b4a4d`, directory `projects/seam-sheet--b50fa832--p15`, exercised in `/tmp/rmedia_v1/P15`. Linux 6.18.64, Python 3.12.14, PyMuPDF 1.26.6, NumPy 2.3.5, SciPy 1.17.0, Poppler pdftoppm 26.05.0 and pdftotext 25.03.0.

| Acceptance item | Independent result |
|---|---|
| Full and missing pattern recovery | Pass. Fresh CLI exports each searched 362,880 placements. For the full PDF, the grid was `2 5 8 / 4 7 1 / 9 6 3`; for the incomplete PDF, it was `2 5 7 / 4 – 1 / 8 6 3`. Full PDF hash `b14ff31dc37244480afc0b28db8f4289ab701b8078290fab842ffc8425dfa2f2`. |
| Actual print geometry and vector content | Pass on the tested digital files. Seven supplied tests passed in 2.217 s. Their master comparison returned 0.0632 / 255 mean absolute grayscale error, 606 × 867 mm output, and 100.25 mm on the 100 mm bar. My independently generated 160 × 50 mm curved strip yielded 100.1 mm at 254 dpi in Poppler. No printer or physical sewing trial was used. |
| Extra fixture, ambiguous edges and hole confirmation | Pass. My three-page curved test is described below. Its shuffled order recovered exactly, with two matches of 1.000, score gap 1.695652, and continuous curves in the opened PDF raster. Two modified versions exercised equal-score ambiguity and disconnected information. Both withheld output, even when the missing case explicitly requested hole acceptance. The bundled test also confirms the ordinary resolved hole requires confirmation before generating a PDF. |
| Auditable manual locking and raster input | Pass on the packaged tests. `python -m unittest discover -s tests -v` verified a repeat-edge choice fixed by one recorded lock, refusal of stale and duplicate locks, conflict retention on a wrong map, and correct assembly of raster pages after excluding a cover. |
| Portable visual marking of missing content | **Fail, medium.** Both the freshly exported and shipped incomplete PDFs reference a font unavailable in page scope. MuPDF displays the label through its fallback; Poppler drops it from both rendering and extraction. A reader seeing only the pale box loses the explanation. |

## Reproduce the portable-export defect

```sh
python seamsheet.py examples/missing.pdf examples/geometry.json review-hole --accept-holes
pdftoppm -scale-to 800 -singlefile -png review-hole/assembled.pdf hole
pdftotext review-hole/assembled.pdf hole.txt
rg 'MISSING' hole.txt
```

Both Poppler commands reported `Syntax Error: Unknown font tag 'helv'` and `Syntax Error (7024): No font in show/space`. The search returned 1 with no matches. The sheet's page-level resources have no Font entry. The lowercase `helv` resource exists inside nested form content, which is a different scope. MuPDF's fallback text search found the label at approximately (602.28, 848.41) pt. SHA-256 of both the shipped and fresh incomplete PDF is `194e2373878d6d7989dea9e19699255763d2654e7d0a202db49d5f61c5cfa998`. Use a distinct page-level font resource for the overlay text and regenerate the published PDF. Add independent extraction and rendering checks of the overlay.

## Independent input construction

Created native PDF pages 60 × 50 mm with a 10 mm horizontal overlap. Three independently plotted polylines used integer local x = 0…60 mm, global u = x + 50j mm for source position j = 0, 1, 2, and y = 10 + 6k + 3 sin(u/(12 + 3k) + 2k) + 0.04u mm for k = 0, 1, 2. A red line at y = 40 ran from global x = 15…115 mm with a vertical end tick. Pages were saved in source order 3, 1, 2. Used geometry `{"rows":1,"columns":3,"overlap_mm":[10,0]}`. The derivative for the tie used three straight parallels at y = 10, 16, 22 and no scale line. The disconnected derivative kept only the right and left curved tiles.

```text
own-curve     exit 0    2 3 1      gap 1.695652    both seams 1.000
own-repeated  exit 3               gap 0.000000    ambiguous-layout
own-missing   exit 3               gap 0.000000    disconnected-evidence, conflicting-seam, ambiguous-layout
```

The independently opened 254 dpi raster showed all three curves crossing the joins continuously and labels Piece 1…3 in physical order. Red pixels spanned x = 149…1150 at 10 pixels/mm. Local generator `/tmp/rmedia_v1/p15-extra.py`, SHA-256 `2ad2ce516ca1b7c8cf23287bc935bf29187918f526644ee254baedd4b4219d2b`. Generated shuffled PDF SHA-256 `e09e9ced12786e61d804c3af902d8078621b3871067c5b559644f3e03edc078b`. Inputs were generated vector patterns and an explicitly rasterised example. This review does not establish commercial-pattern success rates.

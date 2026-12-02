# P12 independent edition review

## Blind reading of supplied images

Before opening the project brief or source, I read sheets 1 and 2 and the face study. The physical loading sequence is explicit: start at the top, read each group left to right, check off bead ranges, then crochet from the free end. The seam is said to return after two motif copies. The pages continue from 145–156 to 157–168, finally reaching 277–288 and work round 1. The stock count and distinct letter-and-color chips make the printout usable without color.

The face study shows three rotations, with round 1 at the base. I can see a light sea-glass/shell zigzag and two repeats of a copper-centered patch on the turned faces. It is harder to use as a stitch-by-stitch check: partial beads at both edges, no row numbers or tick marks, and no marked seam mean I have to count from the bottom to find a specific round. The three faces look like rectangular strips of staggered beads; the rotation captions provide the strongest cue they are views of one rope. No complete cylindrical view or scale key is visible.

## Scope, independence and result

Reviewer /root/edition_review, 2026-12-02. I did not author or edit the project. I reviewed frozen source 94ad67908ecb30192e3014fa97fe9fbb46d35c47, slot P12, and its actual registry goal of compiling and recovering a ring pattern. Linux x86_64, Python 3.12.14, ReportLab 4.4.9, Poppler, PyMuPDF 1.26.6 and Chromium. Core workflow passes. I found a minor export legibility defect on permitted inputs and a nonblocking navigation limitation in the face study.

## Executed checks

- Ran the README compile, unwind and render commands against examples/tideglass.json, directing all writes to /tmp/c714-edition. The compiled and rerendered PDFs, both SVGs and order JSON matched each other and the published bundle byte for byte. Deserialized recovered JSON equaled the input. The CLI reported 288 beads, 24 rounds and 172 runs.
- Reopened fresh sheet.pdf with pdfinfo, pdftotext -layout and pdftoppm -r 72 -png, and viewed both resulting pages. Two A4 pages measured 595.276 × 841.89 pt. The first sheet ends at 156, the second begins at 157. python docs/prove_sample.py found 156 and 132 beads, 97 and 86 printed chips. Inventory from the paper was 138 N, 78 T, 52 S and 20 C. Twelve checked-in tests passed under python -m unittest discover -s tests -v.
- Independent challenge in /tmp/c714-edition/rope-check.py used rows ABCDE, FGHIJ and KLMNO, five around, start column 4 and three motif copies. I hand-specified the nine starting columns for each handedness, traced each row, reversed the strand once and extracted the actual chips directly from each fresh PDF with PyMuPDF. All 45 printed positions agreed in each direction and both orders unwound to the draft. An independent 9–17 transcript with a substitution at 13 located work round 7, chart column 3 east and 5 west. On the sample, the matching 1–12 transcript exited 0 and the missing N exited 1 with all five equivalent positions. Invalid bounds and an unknown palette symbol exited 2. The invalid compilation left no output directory.
- Read project.json, README, docs/sources.md, docs/iterations.md, pattern.py, bench.py, the CLI and both renderers. The register formula, stock count, chart addressing, exposed format and stated digital/physical scope agree with the outputs. Sources discuss maker demand and distinguish their conventions. The sample was verified digitally. No physical bead/thread swatch was made in this environment.

## Finding requiring a small revision

**Minor — accepted text can be clipped or become unreadable.** Copy examples/tideglass.json, set title and every palette name to 64 uppercase W characters, then compile. Both 64-character fields pass schema validation. Reopening with Chromium and measuring the title text with getBBox gave face-study x=27…567.45 in a 490-unit viewBox and unrolled-chart x=30…570.45 in a 500-unit viewBox. Both titles extend past the visible SVG. PyMuPDF measured the printed palette names at 2.68 pt. Sheet positions and color counts still agree. Fit or wrap wide titles to measured bounds, and paginate/wrap or validate supported print-label lengths with a readable minimum size. Retest both ordinary labels and wide inputs. The private reproduction inputs are /tmp/c714-edition/wide.json and svg_bounds.py.

**Low — orientation in the face study.** Finding a particular work round requires manual counting from the base. The flat chart carries round numbers and seam dots and is a viable companion. Occasional row ticks on the face study would shorten direct comparisons. No claim about physical stitch geometry or bead tension follows from the software verification.

## Independent correction retest — PASS

I retested frozen revision f516e8c8783e6d4b057a3b8935e26328b037efce. The exporter and renderer, generated samples, layout tests and evidence changed. The needle-order algorithm and auditing code are byte-identical to the earlier review.

1. Recompiled the exact original 64-W regression from /tmp/c714-edition/wide.json. Chromium returned four 16-character title lines in each SVG. All four face-study lines fit from x=27 to 389.79 within 490. All four flat-chart lines fit from x=30 to 392.79 within 500.
2. Built a second independent maximum-size case at /tmp/c714-edition/fixed/full.json, combining a 64-W title, all 26 palette labels of 64 W, a 24-around west-travelling strand starting at column 23, and 240 rounds. I reopened its 37-page PDF, extracted every printable legend character and all chips with PyMuPDF, and cross-checked chip order using Poppler text layout. All 1664 label characters printed at 10 pt. All 240 range starts were contiguous and all 5760 paper positions matched the order. Every extracted text bbox stayed within its A4 page. I viewed the rendered legend on pages 1 and 2; the second page marks continuation and begins loading positions 1–24 below the completed legend. The reproducer is /tmp/c714-edition/fixed/check.py.
3. Recompiled and rerendered the ordinary sample; all four artifacts were byte-identical between both outputs and the revised bundled examples. Viewed both fresh A4 pages. The 156/132 page split and all 288 physical positions remained correct. The project suite passed all 14 tests.

The clipping and print-legibility defect is resolved. The earlier face-study tick suggestion remains an optional convenience; exact round lookup is available in the numbered flat chart. No open release blocker.

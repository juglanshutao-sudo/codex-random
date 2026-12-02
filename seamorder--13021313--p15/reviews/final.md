# Independent final acceptance, P15

Reviewer /root, original reviewer and independent of implementation. Re-tested from an isolated git archive of 12598919145b69cef7e65f5d7cbb65d7723a169c. Used the same 64-by-64 square with 64 unit-width strips that originally exposed the oversized page.

Six test groups passed. The separate exhaustive depth oracle checked all 322 rectangle tilings in the 3-by-3 set, with 2 obstructions, 34 depths improved and 140 above the leaf-count lower bound. Independent command-line plan and replay of my strip fixture reported 63 joins, 64 pieces and depth 63 in default order, and depth 6 with --order min-depth. Replaying the seven-piece tangram gave six joins at depth 4.

I rendered the reviewer's fixture with --sheet reviewer.pdf and verified it using pdfinfo, pdftotext and pdftoppm. The document has eight A4 pages, 595.276 by 841.89 points. The text begins at join 1 and includes the final strip locators and page number. On the rasterized eighth page, nine distinct cards for Strip55 through Strip63 show a clear label, a separate square outline and a red locator. Content is within the page bounds. At V1 the same case gave one 936-mm-tall sheet.

Verdict: accept print pagination and the assembly-depth improvement. Geometry and digital page output were tested; no physical sewing or paper usability study was conducted.

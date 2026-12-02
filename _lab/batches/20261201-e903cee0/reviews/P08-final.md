# Axis Cabinet final independent retest

Signed /root/p13 · implementation db9e12bb · CPython 3.12, FontTools 4.61.1. Checked a path-scoped diff against the commit and ran a private copy. All 13 tests passed.

I repeated the exact V1 mutation by replacing the weight axis tag in the production font with A=1!. Strict audit now returned 1, named the axis-tag finding at fvar.axis[0], and mapping returned 2. A leading digit (0WGT) and embedded space (A BC) gave the same results. Private tags X padded with three spaces and X1 padded with two spaces each passed strict audit and accepted a quoted, space-preserving coordinate argument. The uppercase GRAD form also passed. Each valid replacement mapped 250 to −0.6484375.

I saved the JSON output from comparing the 2.005 and 2.008 fonts, reopened it, and checked the 36-to-9 change. The release oracle independently read the two fonts and reported 27 removed locations at widths 62.5, 75 and 87.5, nine unchanged, and zero sampled drift on 1,001 locations per axis. The single-release oracle checked 4,410 values at 2,205 locations, nine instances and 23 name records, with zero maximum absolute error. Test coverage remains two production releases of one family plus synthetic fixtures.

The V1 tag validation finding is closed.

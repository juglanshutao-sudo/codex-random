# P11 · 镜中来信

Target: Draw the view intended in a cylindrical mirror and make a dimensioned, distorted print.

Project: `mirror-annulus--891262b57f--p11` at `70940070d533321ddadbba0cf9fa910128fac7f8`.

Independent reviewer: `/root/review_creative`. I did not participate in implementation. Environment: Debian Linux, headless Chromium 156.0.8078.79, Python 3.12 with Playwright, local HTTP. The screenshots were reviewed before opening the code, design rationale or test results. The review copy was assembled by comparing every file with its pinned Git blob ID using `git ls-tree -rz <commit> -- <project>` and recomputing the Git blob SHA-1.

## Blind review of supplied screenshots

The oversized specimen drawing beside an A4 proof makes the purpose tangible. The bird appears large on the drafting surface while its curved print hugs the circle on the page. The desktop preview makes sheet scale evident, but the small actual artwork and instructions in the print proof are difficult to inspect at this scale. Color swatches, width and history are adjacent to the canvas. The mobile screenshot stacks the pieces and shows the asymmetric F/arrow test restored upright, followed by millimeter measurements, SVG/PDF and project save. “镜筒与打印” offers a clear jump to those controls. The desktop shot ends at the print-setup heading, so that state alone cannot establish setup or export.

## Independent operation and output

I read the finite-cylinder ray and inverse solver (`optics.js`), drawing, validation and SVG export (`plate.js`), and browser state handling (`studio.js`). In `python run11.py` I imported the shipped coast-mail JSON. I selected blank, placed a single ochre pixel by keyboard, undid it to 0/0 and redid it to 1/1. The simulated reflection returned RGBA `[223,183,84,255]` at the expected asymmetric position. I changed 44 to 50 mm diameter, set eye height to 160 mm, entered a title containing angle brackets and an ampersand, generated SVG, JSON and PDF, opened a different example and restored my document through import and refresh. A zero eye height disabled export and a 2,399-pixel JSON was rejected with the work intact.

I independently solved the quadratic intersection from eye to brass-cylinder surface for each colored cell corner, reflected the incoming direction at the local normal and intersected with the paper. I parsed coordinates and colors from the exported SVG as XML, including the scale endpoints and exact 210 × 297 mm sheet. Maximum differences are consistent with SVG rounding to four decimal places. The score below includes all printable colored quads in the actual shipped export and all quads in the edited drawing.

```text
coast-mail.svg printable colored quads 566 max independent specular vertex error mm 5e-05
edited reflection recovered [223, 183, 84, 255]
ed.svg printable colored quads 1 max independent specular vertex error mm 4.43e-05
Pages: 1   Page size: 594.96 x 841.92 pts (A4)
mobile {'width': 360, 'scroll': 360}
browser errors: []
```

Supplementary `node test-optics.js` and `node test-print.js` passed 4/4 and 3/3. The exported sample PDF and the new PDF were each single-page A4. No physical reflective cylinder, printed page or measured eye position was available. Real reflected clarity and printing tolerances remain unmeasured.

## Finding and verdict

**Open, limited to externally edited project imports.** The validator in `plate.js` accepts any finite in-range geometry, while geometry fields in `index.html` require 0.1 mm increments. In `python measure.py` I changed only `geometry.eye` to `170.05` in the valid saved file. Chromium reported `offstep 已打开原稿。 170.05 invalid step True export disabled True save disabled True`. The imported working state replaces the prior canvas while output controls silently become unavailable. Entering a supported eye height resolves the state. Align the validator with the UI's numeric precision and reject with a specific message before replacing a working draft, or permit the supported continuous values throughout. An ordinary UI-produced file round-tripped successfully. **Pass for the mirror geometry, in-browser drawing, normal save/open and digital A4 output.** The fractional import boundary is open pending author correction and a pinned recheck.

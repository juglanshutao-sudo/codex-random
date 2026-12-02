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

## V3 blind visual recheck

The operated proof shows the composed drawing and displaced-eye view side by side. The signed displacement, reset, save-preview action and different-color count sit together. The mobile crop shows the same control stack below the proof. Opposite signed PNGs show noticeably different positions of both bird and sun.

## Independent release-candidate decision · 2026-12-01

Pinned and actually operated `a34fa312abd21229daaba0559dbf862e4724a48f`. Original comparison revision: `70940070d533321ddadbba0cf9fa910128fac7f8`. Environment: Debian Linux, Chromium 156.0.8078.79 and Python 3.12. Both project snapshots were independently checked against their Git blob IDs before serving them on loopback.

I reopened the original revision and reproduced the exact finding from above. The 170.05 mm eye height imported but returned `stepMismatch True save False export False`. In the new revision the same JSON, including the signature “review <A> & B”, returned `stepMismatch False save True export True`. The saved JSON exactly matched the input.

I generated a signed artwork SVG and four actual PNGs from the updated displaced-eye tool. An independent Python computation normalized the ray from each eye position, intersected the finite cylinder, reflected the direction around its surface normal, intersected the sheet, and classified the point against all four oriented half-planes of each colored quadrilateral in the exported SVG. No project optics or layout function ran in this oracle. The comparison used all 2,400 logical cell centers per PNG.

| Eye shift (mm) | PNG vs independent oracle mismatches | Cells different from source | Visible ink cells |
| ---: | ---: | ---: | ---: |
| 0 | 0 | 0 | 566 |
| −30 | 0 | 304 | 567 |
| +17 | 0 | 175 | 566 |
| +30 | 0 | 300 | 565 |

Reset returned the slider to zero and the SVG exported after all preview changes was byte-identical to the original signed sheet. `node test-view.js` also passed. This independently checks 9,600 cell centers, including an intermediate displacement outside the supplied demonstration images. It does not test every subcell sample or the optics of a manufactured mirror.

**Signed decision — pass; original fractional-import finding closed.** Import, save, export and preview accept the tested continuous input; the signed offset predicts distinct views of one fixed sheet. Physical readability, cylinder alignment and print calibration remain unmeasured. Independent reviewer: `/root/review_creative`, 2026-12-01.

### Reproduction from the integrated project directory

The same portable reviewer probe runs from either snapshot. Set `CHROMIUM` if Chromium is outside PATH. Python dependencies: `playwright numpy Pillow`. In the following commands, the current directory is this project in a full repository clone that includes the final review, and Node is available for its supplementary checks.

```sh
probe="$PWD/reviews/creative_probe.py"
project_dir="$(basename "$PWD")"
repo_dir="$(git rev-parse --show-toplevel)"
old_tree="$(mktemp -d)"
new_tree="$(mktemp -d)"
git -C "$repo_dir" archive "70940070d533321ddadbba0cf9fa910128fac7f8:$project_dir" | tar -x -C "$old_tree"
git -C "$repo_dir" archive "a34fa312abd21229daaba0559dbf862e4724a48f:$project_dir" | tar -x -C "$new_tree"
(cd "$old_tree" && python "$probe" --baseline)
(cd "$new_tree" && python "$probe")
cd "$new_tree"
node test-view.js
```

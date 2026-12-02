# Stage record

## V0 · solid partition

The bounded feasibility question, rejection conditions and shell model are in [v0-plan.md](evidence/v0-plan.md). The independent polygon membership and volume witness reconstructs three boxes, 18 panels and 2,185 solid/void cells. Missing and multiply occupied cells were zero. Offset inversion recovered every nominal vertex. Run `node tests/solid.mjs`. The exact results are in [v0-solid.json](evidence/v0-solid.json). The spike covered mathematical geometry only.

## V1 · usable browser workbench

Built measured inputs, local persistence, disabled invalid export, selection, the dimensioned sheet, a six-plate exploded projection, fixed-spacing 3 × 2 layout and standalone SVG. Screenshot inspection exposed the tall projection growing beyond its drawing area; the drawing viewport was constrained for both views. Panel type was enlarged at mobile width. The browser's policy blocked direct file URL navigation; the test now reopens the actual downloaded bytes via its own temporary loopback server.

Run `node tests/sheet.mjs` for 18 placed panels, 45 clearance pairs, 7 rejected input combinations and 18 closed output contours. Run `python tests/browser.py /tmp/kerfnest-check` for the 1400 × 900 desktop interaction, a 390 × 844 touch viewport, saved-state reload, invalid input recovery and reset. The downloaded SVG from a 135 × 80 × 55 mm design reopens with 6 separate measurable paths and matching physical/document coordinates. Screenshots and the dimensions from the reopened SVG appear in evidence/. Physical fit has not been tested.

## V2 · independent review corrections

The review fixture (7.0007 × 69 × 47, t=4, k=1, n=7) reproduced 20 collapsed segments in V1. The exporter now serializes exact JavaScript coordinate numbers separately from the rounded UI display. A check at each translated contour rejects geometry that collapses in a single-precision SVG viewer. `node tests/precision.mjs` recovered all 312 original vertices, with zero collapsed segments and a minimum single-precision edge around 0.00009918 mm. A more extreme fixture was rejected. This is a numerical check only.

The segment input now sets min=3, max=51 and step=2. `python tests/browser.py /tmp/kerfnest-check` verified 7→9→7, both native range endpoints, a complete SVG download/reopen and fresh desktop/mobile captures. The assembly screenshot was regenerated from the viewport-constrained application. Browser measurements are in evidence/v2-browser.json. Verification by the independent reviewer is recorded separately in the batch log.

## V3 · fit six panels to finite stock

V1's 3 × 2 sheet gave no answer when a maker had a smaller usable piece of plywood. LightBurn's Quick Nest and Pages documentation motivated bounded rectangles, orientation control and one page per piece of stock. The new deterministic layout tries existing sheets first with 5 mm margins and 8 mm clearance. It can lock orientation for grain, reject a panel that exceeds one sheet, or return additional numbered SVG pages. The preview, panel inspector and ZIP use the same per-sheet placements.

On the default box, 300 × 200 stock yields two sheets. The same design on 105 × 165 stock requires quarter turns on four pieces and yields five pages; with rotation locked, the lid needs wider stock. Four fixtures produced 24 checked paths. Tests inverse-rotated and translated every exported vertex back to the original kerf-compensated piece. Separate checks reconstructed the 2,185-cell shell and repeated the precision regression. Browser tests downloaded the actual ZIP, verified its CRCs, reopened five SVGs and found all six named pieces once within the stock margins. The checked-in desktop, mobile, assembly and stock snapshots are from that final run. Ordinary SVG dimensions and the narrow review specimen were reopened separately.

Reproduce with `node tests/solid.mjs`, `node tests/sheet.mjs`, `node tests/precision.mjs`, `node tests/stock.mjs` and `python tests/browser.py /tmp/kerfnest-check`. Detailed geometry read directly from the reopened files is in [v3-browser.json](evidence/v3-browser.json). The packing uses rectangular envelopes, is heuristic, and treats the entered size as the usable work area. No physical laser or press-fit was tested.

### Final independent retest · stock boundary equality

The reviewer found that a nominal 136.24 × 96.24 mm stock sheet was rejected by the full-size lid at 0.24 mm kerf with rotation off. For all five requested kerfs, the outer cut bound plus margin exceeded the intended height by approximately 1.4 × 10⁻¹⁴ mm in binary arithmetic. The placement boundary and inter-part checks now compare differences against four machine epsilons scaled by the operands. This tolerance applies to comparison only; exported sizes and cut-path numbers retain their source values.

`node tests/exact-stock.mjs` accepted 0.02, 0.05, 0.21, 0.24 and 0.30 mm kerfs at their exact sheet boundaries. It rejected all 20 cases with either stock axis undersized by 0.000001 or 0.000000001 mm. The full browser run accepted each of the five exact fixtures and rejected their undersized controls. For 0.24 mm kerf, Chromium downloaded the ZIP, checked its CRC, reopened six 136.24 × 96.24 mm SVGs and found the complete box once. See [exported margins](evidence/v3-exact-stock.json) and [browser observations](evidence/v3-browser.json).

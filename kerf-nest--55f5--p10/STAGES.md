# Stage record

## V0 · solid partition

The bounded feasibility question, rejection conditions and shell model are in [v0-plan.md](evidence/v0-plan.md). The independent polygon membership and volume witness reconstructs three boxes, 18 panels and 2,185 solid/void cells. Missing and multiply occupied cells were zero. Offset inversion recovered every nominal vertex. Run `node tests/solid.mjs`. The exact results are in [v0-solid.json](evidence/v0-solid.json). The spike covered mathematical geometry only.

## V1 · usable browser workbench

Built measured inputs, local persistence, disabled invalid export, selection, the dimensioned sheet, a six-plate exploded projection, fixed-spacing 3 × 2 layout and standalone SVG. Screenshot inspection exposed the tall projection growing beyond its drawing area; the drawing viewport was constrained for both views. Panel type was enlarged at mobile width. The browser's policy blocked direct file URL navigation; the test now reopens the actual downloaded bytes via its own temporary loopback server.

Run `node tests/sheet.mjs` for 18 placed panels, 45 clearance pairs, 7 rejected input combinations and 18 closed output contours. Run `python tests/browser.py /tmp/kerfnest-check` for the 1400 × 900 desktop interaction, a 390 × 844 touch viewport, saved-state reload, invalid input recovery and reset. The downloaded SVG from a 135 × 80 × 55 mm design reopens with 6 separate measurable paths and matching physical/document coordinates. Screenshots and the dimensions from the reopened SVG appear in evidence/. Physical fit has not been tested.

## V2 · independent review corrections

The review fixture (7.0007 × 69 × 47, t=4, k=1, n=7) reproduced 20 collapsed segments in V1. The exporter now serializes exact JavaScript coordinate numbers separately from the rounded UI display. A check at each translated contour rejects geometry that collapses in a single-precision SVG viewer. `node tests/precision.mjs` recovered all 312 original vertices, with zero collapsed segments and a minimum single-precision edge around 0.00009918 mm. A more extreme fixture was rejected. This is a numerical check only.

The segment input now sets min=3, max=51 and step=2. `python tests/browser.py /tmp/kerfnest-check` verified 7→9→7, both native range endpoints, a complete SVG download/reopen and fresh desktop/mobile captures. The assembly screenshot was regenerated from the viewport-constrained application. Browser measurements are in evidence/v2-browser.json. Verification by the independent reviewer is recorded separately in the batch log.

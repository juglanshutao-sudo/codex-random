# Iteration record

| Stage | Goal, change and check | Residual |
|---|---|---|
| V0 | Tested the highest-risk corner projection on two adjacent cells. A direct chord misses the corner by 3.536 mm. Routing via the shared face gives two aligned 5 mm legs. Executable and raw output are in `v0_corner.py` and `v0.txt`. | One local fixture did not establish full-ring connectivity. |
| V1 | Built the cylindrical grid, dedicated gate wall, tree carving, solved-path overlay, physical SVG export and botanical plate. Generated two differently sized print editions, then checked tree invariants, actual vector intersections, winding number, real gate gaps, layer registration and invalid CLI inputs. Inkscape produced a one-page A5 PDF of 419.528 × 595.276 pt. The independent 254 DPI two-mask check found zero overlapping wall/answer pixels in both samples. | The two exports are digital proofs. Actual printer scaling, stock and pencil behavior require a paper test. V2 awaits independent review. |
 
Opened and visually inspected `folio.png`, `a5-answer.png` and `card-answer.png`. The A5 proof shows a continuous rust route turning through all four corners. The landscape proof has the outer marker and inner opening along the left edge. Both have space between the route and nearby walls. An early folio rendering showed small stem disconnections. The revised specimen joins the branch to defined twig anchors. The border line, gates and central type remain legible in the 740 px proof.

Source and specimen SHA-256 values are in `v1.sha256`. Run `sha256sum -c evidence/v1.sha256` from the project root. A substantive next iteration could add automatic safe placement of an artist's existing SVG inside the frame with a matching answer.

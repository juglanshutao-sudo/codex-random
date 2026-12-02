# P14 final independent retest

Reviewer /root/p05, frozen f0df7e59 under /tmp/final-review/P14. Linux, CPython 3.12.14, Chromium with Playwright, Inkscape and Pillow. SHA-256 press.py 3ac7392e293f9e2d72614c50824dbc003ecc1b30c3f8c46873c7c324d732963c; artwork.py 3fc2b9681dc5ec6a9fe65dcc3ffc62313c9cc42524d6629f94a30842c1a2da7a; score.py 7f28e717ef9347820efda699365a6200bb6c48bd252f5414bb609d0b443f36d4.

## V1 issues exercised independently

- Used the exact saved source from the prior review (30 W title, 48 W edition, green K tile). Ran `python -B press.py build /tmp/p05/p14/edit.json /tmp/p05/p14f/edited`. Measured fresh SVG text with Chromium getBBox and viewed a separately rasterized Inkscape proof. All measured proof/key right edges fit within the x=195 mm print margin, allowing floating-point measurement tolerance; the key's widest W line ended at 149.4054 mm. The previous 282.84 mm clipped key and overflowing proof did not recur.
- Rebuilt default Undertow, 16 rows/8 passes, and Silt, 4 rows/4 passes, from the documented build entrypoint. `python -B press.py rewind /tmp/p05/p14f/edition/ledger.csv --source examples/undertow.json` restored 1–8. Repeated the precise V1 stage FORGE / pass -12 edit; standalone rewind now exited 2. A plausible but inconsistent stage Y also exited 2, as did an isolated pass 9. Renaming the second stage in every pass gave standalone success, then exited 2 with “ledger stage definitions differ from source” when checked using --source. These match the stated scopes. `python -B -m unittest -q` passed all eight tests.

## Relief export

The rebuilt default block-faces.svg matched the checked-in export byte for byte. I viewed a new rendering of the 24 mm Silt sheet, including pull and reversed face pairs, crop marks, black/raised directions, and the 50 mm calibration bar. Asymmetric B and E visibly reverse. Ran `python -B checks/impression.py /tmp/p05/p14f/edition /tmp/p05/p14f/silt` and compared the emitted JSON to evidence/relief-comparison.json; they matched byte for byte. Mean digital-mask IoUs were 0.22383→0.99750 for eight Undertow blocks and 0.22533→0.99601 for five Silt blocks. The local read-only font cache produced Inkscape warnings; the exports completed and the measurements matched. Printer scaling, ink spread and the dimensions of a hand-cut master remain physically unverified.

**Decision: accept.** Both V1 findings have been repaired and independently retested. The new relief sheet and reproducible digital pull comparison address the stated fabrication goal.

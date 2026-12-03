# P12 independent final paper-reader review · PASS

Reviewer /root/review_media, 2026-12-03. Batch 20261202-b9067e688427. Frozen revision `da45d9591c53372666e3eb1a98d60f69aa96b177`. Earlier review at `5ef6c035c8fa55420c6756aa299359a8d7a8d233`. P12-M1 closed.

**P12-M1, carrying the address and recovering from a mistaken return.** I read the final page 02 and the imposed 02|23 spread. The book now has eight ruled fields arranged in four pairs. Street, gate, object and the two-character stamp have ample space, as do the two folio numbers. Page 23 tells me to consult the saved first folio and cross-check its object and stamp. When I actually returned to a first letter by mistake, the new line on the letter itself told me how to recover. The separate A4 sheet provides two cut-apart records, each with the same route fields and two wide lines for quotations. I filled both halves with entries from the actual PDF, including a second route outside the supplied slip examples, and checked the raster for clipping or overprinting. [My completed route sheets](evidence/final-reader-slips.jpg)

- 丙2 gave 裁衣埠 12 on 03 and page 07 on 04. I entered 纽扣、棉衣 on my slip, then deliberately chose the adjacent 空格 at 23. I landed on 07 again. The letter and the index now give recovery directions. With 棉衣 I reached 18, where the sender presses the button onto the page. From there I followed the optional 14 and reached 24.
- 甲3 gave 补网街 12 and page 13. I wrote 针眼、水缸 and deliberately selected 纸带, which returned me to 13. Using my recorded 水缸 led to page 17 and the sender pricking the threshold into the paper. I then followed 08 and reached 24. The two saved quotations distinguish the remembered threshold from the sender's mark-making.

I independently followed the clickable printed locations in the frozen reader, checked both recovery lines, verified the destinations and all 12 imposed folio pairs, and used the actual slip to record each reading. The six-sheet signature begins 24|01, 02|23 and its innermost pair ends 12|13. I also verified and rebuilt a separate scratch copy. The reader, whole booklet and slips reproduced equal 72 dpi RGB rasters on all 37 PDF pages, with a combined raster digest of `36f5f9b08915703baab87542d959ee5d6f2b2208309ecfb1b39e62c7747f9f73` in sorted filename order. The entry/return, 72 verse lines, 152 internal links, eight write-in areas, wrong-turn cases and two slip exercises passed on the published and rebuilt editions. The paper checks are digital imposition and filled-card simulations. Physical printer alignment and pen feel remain untested.

The frozen reader SHA-256 is `42b9c134e024a8f3dbdcb42cc24f675d21a749a84da4c060439de32c5955cb01`, booklet `59e804667df2bc24047b2b45152b29a2a97c241c2cf4a2e07e1e9a8afb5be3be`, and slips `697afa228c55171f70ce060a98848d56052ec6c9237a855427dab881e981beeb`.

Commands executed in the P12 scratch copy, with the independent route test executed on the frozen edition. `$review` denotes the P12 review directory. [Independent route test](evidence/final-paper.py)

```sh
python src/probe.py
python src/proof.py
python src/slip_proof.py
python src/typeset.py
python src/proof.py --artifacts
python src/slip_proof.py
python "$review/evidence/final-paper.py" "$frozen/edition" "$review/evidence/final-reader-slips.jpg"
```

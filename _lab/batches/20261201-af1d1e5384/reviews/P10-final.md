# P10 final independent retest

P11 examined an isolated git archive of `79c8107dec4227e5c1469e37ba140ce8b892db21`. CPython 3.12.14, NumPy 2.3.5, Pillow 13.0.0. Seven original tests passed.

```sh
python -m unittest -q
python burr.py edition ../original-review/score.json --width 413 --seed 809 --dpi 180 -o ../missing
python burr.py edition examples/transit-zh.json --width 413 --seed 809 --dpi 180 -o ../cjk
python burr.py pull ../cjk/score.json --width 413 --seed 809 --dpi 180 -o ../reopen.png
python burr.py compare ../cjk --from-state 1 --to-state 2 --at .639 .410 --threshold 12 -o ../detail
```

The original review's fontless score with 印刷 and 覆版 now exits 2 with a missing-glyph diagnostic identifying 刷 and suggesting a covering TTF/OTF. The bundled Chinese score produces distinct and readable shapes in the mounted proof and register; opened crops from both printed artifacts. The four glyph-mask SHA-256 prefixes for 印/刷/覆/版 at size 22 are a84ba8f6fab1, b6bea56d8f53, dcee5858630f and bb22408135ba. The archived score reprints the exact full proof pixels.

Independently read both mounted prints, cropped off a 31 px margin and subtracted their 8-bit luminance arrays. At a threshold of 12, found 20 of 122661 qualifying pixels, nominal 0.39825 mm² and maximum gain 28. Opened the actual three-panel enlarged plate detail. Its 64 × 64 source region [231,89,295,153) shows the local change on the corona. Every pixel of the three 256 × 256 enlarged panels matched an independent fourfold nearest-neighbor enlargement of the corresponding before, after and difference crops. The unchanged surrounding grain registers across both views. The physical-scale caption of 2.26 mm per 16 source pixels agrees with 180 dpi.

Verdict: the V1 caption defect is resolved for supported faces, and an unavailable glyph is reported before rendering. The new comparison artifact and its measured claims passed independent verification at this commit.

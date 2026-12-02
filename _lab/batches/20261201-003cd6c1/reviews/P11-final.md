# P11 · Tunnel Folio · V3 independent final review

Reviewer `/root/review_visual`, 2026-12-02 UTC. Candidate `dd4234fb2fdfdabdf7cec7e6930cf671c78423b5`. The initial rounded-leak reproducer and printed rail audit are in [P11-visual.md](P11-visual.md). I tested a fresh isolated project copy. Its model, renderer, geometry and CLI matched the frozen source files.

```sh
python -B verify.py
python -B folio.py check examples/sliver.json --strict
python -B folio.py build examples/gull-point.json --strict --out a4
python -B folio.py build examples/gull-point.json --strict --paper Letter --out letter
```

All ten distributed tests passed. I ran the original, independently constructed two-layer sliver rather than relying on the new checked-in regression fixture. The left, center and right views now each report 1/29,990 misses (0.00333444%) and strict mode exits 2. The example kit had 0/21,594 misses and full sampled visibility of the three named features at each of the three positions.

I opened the revised assembly PNG, binding sheet, and final dry-fit sheet for both paper sizes. Alternating surfaces now distinguish adjacent folds on the side of the oblique assembly sketch. The two print-and-cut gauges have matching numbered lines, a left/right designation and a front direction. Instructions explicitly align the two P1 marks and square the two edges of every subsequent panel. Each sheet retains the 50 mm scale bar. The oblique illustration prioritizes the folds and obscures the lighthouse at that angle; it remains clearly visible in the adjacent front view.

I used PyMuPDF to measure every vertical station line on the final sheets. Both gauges on A4 and Letter have offsets exactly 0, 12, 27 and 44 mm at 0.001 mm reported precision. I changed only the middle gap from 15 mm to 20 mm and regenerated. Both new gauges moved to 0, 12, 32 and 49 mm, and the rail’s flat length increased to 101.10302 mm. All eight pages in each default fresh PDF matched their supplied A4 and Letter rasterizations at 82 dpi.

| Visually checked artifact | SHA-256 |
| --- | --- |
| demo/assembly.png | 9f0b52e97647d4986757a757998a9102b45aba70b658288db7b687ae151304e0 |
| evidence/inspection-1.png | ae21914bf4aed3fc7e0e1614acd1e877b50bf2eb8a144d1ebd840244bedffdf0 |
| evidence/inspection-8.png | 1cc9da13f5bf0d2455049a3ee1d552fb3b4adde8d11911807d6f6cfe5c81785a |
| evidence/letter-8.png | 574e28ede5c2b7f2d4421ddbed67ab2834a87c9968a2f0121070477602fa9e41 |

The V1 strict leak defect is resolved. The print geometry, paired station gauges and both formats pass software verification. No physical print or glued assembly was produced. Actual printed scale, paper grain and fold behavior still require a bench check.

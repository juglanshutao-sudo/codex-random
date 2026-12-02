# Iteration evidence

## V0 · finite patch feasibility

Before adding any illustration, ran `python3 evidence/v0.py` on a 60×75 mm crop at an 8 mm edge. Pass conditions were full area to 1e−6 mm², both rhomb classes, a clear singular-input diagnosis and full area after a deterministic repair. The regular crop gave 113 tiles (70 thick), and the all-zero case diagnosed a multiple crossing. The perturbation of scale 1e−5 gave 110 tiles (71 thick). Each successful crop summed to 4500.00000000 mm². [Raw console output](../evidence/v0.txt)

## V1 · three-edition pull

Generated all three bundles with `python3 press.py NAME editions/NAME`, then exported each SVG to PDF with Inkscape and combined them using Poppler. Commands to reproduce the PDF and raster previews from the retained plates:

```sh
mkdir -p /tmp/fivefold-proofs
for p in samara soundings cleavage; do
  inkscape "editions/$p/plate.svg" --export-filename="/tmp/fivefold-proofs/$p.pdf"
  pdftoppm -scale-to 900 -singlefile -png "/tmp/fivefold-proofs/$p.pdf" "/tmp/fivefold-proofs/$p"
done
pdfunite /tmp/fivefold-proofs/{samara,soundings,cleavage}.pdf /tmp/fivefold-proofs/three-studies.pdf
pdfinfo /tmp/fivefold-proofs/three-studies.pdf
```

| Print | Thick / thin included | Edge | Detail pass Δx / Δy |
|---|---:|---:|---:|
| Samara | 66 / 41 | 24 mm | +0.22 / −0.16 mm |
| Soundings | 81 / 49 | 22 mm | −0.32 / +0.15 mm |
| Cleavage | 49 / 34 | 28 mm | +0.18 / +0.20 mm |

Each ledger covers 37,856.00 mm². PDF inspection reported three pages of 595.276×841.89 pt. The alternate CLI example in the README produced 179 tiles. Four unittest cases exercised all three locked bundles, grade and edge size, interior edges shared by two rhombi, single ownership of 200 deterministic sample points per crop (including a distant crop and singular repair), reported register and palette, invalid inputs, existing destination protection, and XML/ledger IDs. [Raw tests](../evidence/v1-checks.txt)

Opened the raster contact proof generated from the actual three PDFs. The orange ground breaks the run of green wings in Samara; the dark and pale contour bands remain distinguishable in Soundings; the large angular black-plum faces of Cleavage differ in silhouette. All three image windows reach their intended rectangular cut and leave a clear margin on every side. The small rule and tile totals are subordinate at contact-sheet size; inspect the individual vector pages at physical scale to read them. This was the author's visual check. [Contact proof](../evidence/series.png)

## V2 · the detail pass across the cut

P15's V1 review at ce912a6d found a visible contour entering the cropped sheet from a rhomb whose unshifted ground fell outside it. On Soundings with a 5 mm edge and +1,+1 mm register shift, the witness was f0--6_f1--9. The search now retains a halo for the detail pass independently of the ground ledger. Clipped area, counts, ground SVG IDs and all three committed ledgers retain their ground interpretation.

The drawing coordinates use the two half-diagonals as basis vectors. A tile occupies |x|+|y|≤1, and every motif control point satisfies |x|+|y|≤1.16. Both basis vectors are shorter than one edge. A conservative bound for curves and lines beyond the tile is therefore 0.16×edge plus the 0.74 mm allowance for round strokes or dots. Adding the maximum absolute register component gives an enclosing search margin in both page axes.

Ran the witness CLI and compared the actual detail-only SVG raster at 1782 pixels in height to a second render with a four-millimetre halo. A reconstruction of the V1 zero-halo selection differed at 1,855 pixels by more than 10/255. The corrected selection matched that larger reference at every pixel. The outside witness is present only as a mark. The ground ledger still has 2,001 tiles covering 37,856 mm². Replayed each shipped edition and byte-compared all three ledgers. [Regression output](../evidence/v2-checks.txt)

## V3 · printable positives and a digital ink check

The V1 vector layers separated grounds from detail, but each pass still held multiple colors. A printmaker preparing a separate screen for an opaque pigment needed a full-size black positive that preserved every knockout. Added optional per-ink positive masters, with a shared four-cross registration system and an ink manifest. The chosen register displacement is baked into every film. Each positive retains the master artwork's stacking order and vector curves. The stock provides the ground paper color. These films assume exact butt registration and do not add trapping or simulate ink absorption.

Produced the seven Samara screens through the actual CLI. Rasterized every positive and master separately in Inkscape, then repainted each black coverage fraction digitally over the recipe's stock color. The crop measured 728 × 832 pixels at 4 px/mm. Mean absolute channel difference was 0.050281 on a 0–255 scale. 99.9813% of pixels matched the composite within two levels in every channel. Small rounding differences occurred at antialiased boundaries. Six regression cases passed. The film test checked all seven saved positives against the ZIP and compared paint, geometry, stacking and four registration targets in each film. The combined three-page PDF was exported afresh and the proof images opened. The cream and dark positives separated the seed wings, and visible cutouts matched the fine veins in the color print. No screen exposure or physical ink measurement was performed.

```sh
python3 press.py samara /tmp/press-films --films
python3 evidence/check_films.py /tmp/press-films
python3 -m unittest -v
```

The optional digital film check uses Inkscape, NumPy and Pillow. Generating SVG positives uses the standard library. [Ink recomposition output](../evidence/v3-film-check.txt) · [Full test log](../evidence/v3-checks.txt) · [Print positives](../editions/samara-films.zip) · [Film proof](../evidence/films.png)

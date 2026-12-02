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

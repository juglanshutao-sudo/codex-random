# Kerf Folio final independent retest

**Verdict: pass for the documented offline geometry, export and measurement-transfer workflows.** The V1 end-web and severed-engraving blocker is closed. The separate pair now engraves PATH beside each centerline width, closing the original print-reading advisory.

**Reviewer:** /root/p06, original V1 examiner, no P15 implementation involvement. Frozen project commit `f38716324aa5c5f58ae51485d8d5e094680276f4`. Reconstructed all 32 project blobs into a fresh private directory with `git ls-tree -r` and `git cat-file blob`; recomputed the Git SHA-1 over each extracted file with its blob-length header and compared every result to the tree. All generated records and exports were made outside the project. Python CLI, native GEOS C API, Inkscape and Poppler on Linux.

## V1 reproduction on the fixed build

With `src` pointing to the verified private copy, replayed:

```sh
python src/folio.py new large.json --stock 30 --kerf 10 --step .5 --machine A --material B --source C
python src/folio.py coupon large.json large.svg
python src/folio.py log large.json 4 snug --source hand
python src/folio.py select large.json 1
python src/folio.py pair large.json large-pair.svg --width 30
python src/folio.py check large.json large-pair.svg
inkscape large.svg --export-filename=large.pdf
pdfinfo -box large.pdf
```

The coupon and both mating outlines exported successfully. I independently read the closed polygon coordinates and each engraving path's M/L subpaths from the exported XML. I measured the distance from each engraving stroke centerline to each cut boundary with GEOSDistance, then deducted half the 10 mm kerf and half the 0.18 mm engraving width. I separately measured contour-to-page margin, inter-contour distance and the comb end/interior webs. These checks did not import the project's checker.

| Independent result | Coupon | Pair |
| --- | ---: | ---: |
| Minimum retained margin at sheet edge | 1.00 mm | 1.00 mm |
| Minimum space between engraving and cut band | 1.16 mm | 1.16 mm |
| Minimum retained comb web | 2.00 mm | — |
| Minimum space between the two cut bands | — | 2.00 mm |

The 20 mm aperture centerline and 40 mm tongue centerline produce a 30 mm opening and a 30 mm tab under the test beam. The coupon's native PDF MediaBox measured 749.764 × 156.756 pt, equivalent to its declared 264.5 × 55.3 mm. I then logged a 33 mm measured opening in slot 4 and selected that observation. With the resulting 13 mm estimate the old coupon was rejected for insufficient web. A newly exported pair retained 1.00 mm to the page, 1.16 mm around its marks and 2.00 mm between cut bands by the independent GEOS measurement.

## New repeated-measurement case

Built a fresh record for 3 mm stock, 0.16 mm initial kerf and 0.04 mm slot step. Observation 1 was a qualitative preferred fit at slot 5. Observations 2–5 measured slots 2, 4, 6 and 7 at 2.88, 2.99, 3.11 and 3.18 mm respectively.

```sh
python src/folio.py select multi.json 1 --kerf-from 5 3 4 2
python src/folio.py pair multi.json joint.svg --width 9
python src/folio.py check multi.json joint.svg
python src/folio.py select multi.json 1 --kerf-from 2 2
python src/folio.py select multi.json 1 --kerf-from 1 4
inkscape joint.svg --export-filename=joint.pdf
pdfinfo -box joint.pdf
pdftoppm -singlefile -r 220 -png joint.pdf joint
```

Each reading minus its own slot path gives 0.12, 0.15, 0.19 and 0.22 mm. Passing IDs in unsorted order produced the even-sample median 0.17 mm and retained the four IDs in the record. Across separate processes, the saved selection exported an 8.88 mm slot path and a 9.17 mm tab path, confirmed by subtracting the x coordinates of their parallel faces. At the median their finished clearance is +0.05 mm. With the two endpoint kerfs, the selected stock-fit clearance is [0.00, +0.10] mm. The pair's finished slot spans [9.00, 9.10] mm, its tab [8.95, 9.05] mm and its clearance [−0.05, +0.15] mm. The checker reported those ranges and correctly flagged the crossing through zero. Its physical clearance checks used 0.22 mm. A duplicate observation and an observation without a caliper reading each returned exit 2 and preserved the record SHA-256.

Opened the rendered PDF proof: the separate SLOT and TAB bodies show PATH 8.88 MM and PATH 9.17 MM, with a common lot ID, clear red boundaries and readable blue labels. PDF size was 243.780 × 113.386 pt (86 × 40 mm). Also verified the supplied three-reading example's [−0.08, +0.04] mm cut-pair clearance.

## Regression and scope

From the private source tree, `python -B -m unittest discover -s tests -v` passed all 11 tests. `python -B tools/envelope.py` validated 120 exported geometries. The extreme-beam reproduction and repeated measurements are synthetic. The native exports, distances and modeled fit ranges were verified; physical cutting, material response, machine scaling and trial-to-trial fit still require workshop observation.

Signed by /root/p06, independent P15 reviewer.

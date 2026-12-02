# Margin Scribe · 页边分区器

For a digitization editor with boxed text lines, Margin Scribe learns to distinguish paragraph text from printed marginal notes, exports each line with its source coordinates, and merges explicit editorial corrections. The bundled corpus has 430 lines on six real historical pages. All example workflows run offline after installing dependencies.

## Fit, inspect and review

From this directory, use Python 3.10+ and a fresh output directory.

```sh
python -m pip install -r requirements.txt
mkdir my-run
python -B scribe.py train sample my-run/model.json
python -B scribe.py classify sample my-run/model.json my-run/holdout
cp my-run/holdout/review.csv my-run/holdout/edited.csv
# Inspect the linked crops beside the source pages. Enter body or margin in override.
python -B scribe.py merge my-run/holdout/predictions.json my-run/holdout/edited.csv my-run/holdout/final.json
python -B -m unittest discover -s tests -v
```

Open review.csv in a spreadsheet with all columns treated as text. Sort or reorder rows freely. Each crop path is relative to its review.csv directory. Open predictions.json for the page image path (relative to the input corpus), half-open bounding box, original image digest and exact PNG digest. Blank overrides retain the model decision. Copying the proposed role into override records explicit human confirmation. The merge command rejects missing, duplicated or stale rows and creates a fresh output file.

**Worked correction.** On Estor scan 0819, line tl_28 contains “diesem werte.” at the end of a body paragraph. Its short width resembled a note. The learned model predicted margin with 0.7415 support. The demonstrated review changes it to body and preserves the original prediction. [Crop](evidence/holdout/crops/4598b1ac1f6c4c5eb321c5bf.png) · [Page](sample/pages/estor_rechtsgelehrsamkeit02_1758_0819.jpg) · [Reviewed sheet](evidence/holdout/review-corrected.csv) · [Merged record](evidence/holdout/corrected.json)

## Bring your own pages

Copy the two CSV headers in sample to a working folder. Provide one row per page with a unique ID, split (train, holdout or review), and a relative image path under that folder. Each region has a page ID, page-local line ID, x0,y0,x1,y1 and label. Coordinates are integer pixels in the displayed raster, origin top left, x1 and y1 exclusive. Use body and margin on training pages. Unlabeled review lines have an empty last cell. Choose evaluation pages before fitting and keep all crops of a page together. The tool rejects identical page pixels even under a different name. Scans of the same physical leaf at different resolutions need manual grouping.

Use an image viewer's pixel coordinates and mark to append a box into a new regions file. For example, this adds an unlabeled candidate to a copy of the sample CSV.

```sh
python -B scribe.py mark sample estor_rechtsgelehrsamkeit02_1758_0819 my-line 60 945 190 978 my-regions.csv
```

Inspect that CSV and use it as regions.csv in your working corpus. Add --label body or --label margin when collecting training labels. A corpus containing only new review pages can reuse evidence/model.json with classify --split review. Inputs are horizontal presegmented lines. Binarized row profiles and geometry drive the learned classifier. Cross-column boxes, curved baselines and mixed roles need editor judgment.

## Held-out result

Four pages from Alberti and Arnold trained the model on 308 body lines and 48 marginalia. Two pages from a separate volume, Estor, supplied 55 body lines and 19 marginalia. The learned classifier identified all 19 marginalia and 54 body lines. Its macro-F1 of 0.9826 exceeded the 0.4264 majority baseline and tied the simple width rule. Eight of 74 lines fell below the preset 0.80 support threshold, including the single error. The scores are uncalibrated model outputs. These two pages establish a runnable workflow; additional volumes are needed to compare modeling strategies. [Plan](docs/protocol.md) · [Confusion matrices](evidence/holdout/metrics.json) · [Sources and rights](docs/references.md) · [Iteration log](docs/iterations.md)

## Transfer audit

**The learned model failed on Arnold when trained on the other two volumes.** It labeled 151 of 258 body lines as marginalia. Thirty-five errors had support of at least 0.80 and would have bypassed the default priority flag. Training pages from Arnold contributed to the original Estor result. Its original score alone cannot justify automatic acceptance on new volumes.

These additional whole-volume splits were selected after the initial evaluation. We kept features, thresholds and fitting parameters fixed. A simple rule identifying lines narrower than one quarter of the page as marginalia proved much more effective on Arnold.

| Held-out volume | Lines | Learned macro-F1 | Width rule macro-F1 | Errors with support ≥ 0.80 |
|---|---:|---:|---:|---:|
| Alberti | 59 | 1.000000 | 1.000000 | 0 |
| Arnold | 297 | 0.463456 | 0.985554 | 35 |
| Estor (original split) | 74 | 0.982592 | 0.982592 | 0 |

Reproduce all folds with `python -B evaluate_volumes.py sample my-run/transfer`. The audit retains every unrounded score and source line ID. [Raw predictions](evidence/transfer/predictions.csv) · [Confusion matrices](evidence/transfer/summary.json)

## Start from a page without line boxes

The bands command takes a page image, non-overlapping text zones and an approximate baseline-to-baseline distance in pixels. Draw separate zones around neighboring columns. It estimates horizontal ink density, finds separated row peaks, and keeps ink connected to the middle of each band. Open boxes.png to check the proposals. Edit coordinates in the draft's regions.csv before classification; use the same reviewed boxes with labels to build training data.

```sh
python -B scribe.py bands sample/pages/estor_rechtsgelehrsamkeit02_1758_0819.jpg my-run/draft --page estor_rechtsgelehrsamkeit02_1758_0819 --zone 50 360 572 487 --zone 573 361 694 487 --pitch 28
python -B scribe.py classify my-run/draft evidence/model.json my-run/proposed-review --split review
```

On this selected passage, the two zones yielded eight line proposals. Matching them by zone and reading order to the eight PAGE annotations gave mean box intersection-over-union of 0.7171. All eight proposed boxes received the expected role. The selector can clip punctuation, combine touching lines or split tall letters, and requires the operator to define each zone and estimate pitch. This demonstration passage was used to inspect and refine the proposal method. [Box preview](evidence/proposals/draft/boxes.png) · [Line comparison](evidence/proposals/comparison.json) · [Review sheet](evidence/proposals/review/review.csv)

[独立审查、反例与复验记录](docs/independent-review/README.md)

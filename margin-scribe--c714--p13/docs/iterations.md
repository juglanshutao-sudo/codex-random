# Iteration log

## V0 · Source-to-crop spike

Goal: verify that PAGE coordinates survive conversion and resolve to distinct printed content before fitting. Inspected the marked-up OCR-D teaching examples, then selected clean corpus scans. Rebuilt with `python -B sample/rebuild.py`: 6 pages, 430 line boxes. Opened the first training crop of each role and measured grayscale contrast. Body was 563 × 50 at SD 73.131; margin was 97 × 38 at SD 86.088. [Raw spike](../evidence/v0.txt). Remaining risk was score leakage and correction round-trip fidelity.

## V1 · Train, score, review and reconcile

Goal: ship an executable CLI and evaluate unchanged model settings against held-out Estor pages. Implemented eight geometry/ink features, class-balanced supervised logistic fitting, source crop export, an uncertainty-ordered review sheet and validated reconciliation. Kept all pages of the held-out volume out of fitting. An implementation check identified potential integer overflow in Otsu's objective; switched to floating-point moments and repeated the fixed evaluation. The original settings and split were retained.

```text
python -B scribe.py train sample evidence/model.json
fit 356 lines on 4 pages; {'body': 308, 'margin': 48}
python -B scribe.py classify sample evidence/model.json evidence/holdout
exported 74 crops; 8 below 0.80
python -B scribe.py merge evidence/holdout/predictions.json evidence/holdout/review-corrected.csv evidence/holdout/corrected.json
merged 74 lines; 1 human decisions
```

The predeclared majority-baseline improvement of 0.15 was observed (+0.5562 macro-F1). The fixed width rule tied the learned method. One short paragraph ending was misclassified and recovered through review. Inspected that page and crop, reopened the corrected JSON and verified that tl_28 retained both roles. [Raw predictions](../evidence/holdout/predictions.json) · [Test results](../evidence/v1-tests.txt). Two selected holdout pages from one volume limit transfer claims. V1 requires users to supply rectangle coordinates.

## V3 · Generate candidate lines in adjacent text zones

V1 accepted only operator-provided rectangles. Added a pixel projection command that accepts a single source image, one pitch and multiple disjoint zones, writes draft line boxes, a full-page inspection overlay and a standalone unlabeled review corpus. The saved V1 model consumes that corpus without refitting. A first projection gave body line four an x1 of 556 because it picked up descenders from the preceding long line. Inspecting the overlay revealed that mismatch. Restricting projected ink to components reaching the middle stroke band reduced x1 to 269; the source PAGE envelope ends at 278. The remaining mismatch includes clipped punctuation and differences in vertical padding.

```text
python -B scribe.py bands sample/pages/estor_rechtsgelehrsamkeit02_1758_0819.jpg evidence/proposals/draft --page estor_rechtsgelehrsamkeit02_1758_0819 --zone 50 360 572 487 --zone 573 361 694 487 --pitch 28
proposed 8 lines in 2 zones; inspect boxes.png and regions.csv
python -B scribe.py classify evidence/proposals/draft evidence/model.json evidence/proposals/review --split review
exported 8 crops; 0 below 0.80
```

Opened the final overlaid page to check boundary placement. Compared eight proposed boxes with corresponding PAGE lines; all roles agreed, mean IoU was 0.7171, minimum 0.5997. The same passage guided refinement, so this is a demonstration. Regenerated the draft in a fresh directory; all eight unit/integration tests pass. [Per-line comparison](../evidence/proposals/comparison.json) · [Test output](../evidence/v3-tests.txt). Independent review and retest tracked by batch coordination.


The independent V1 reviewer discovered a failure when reversing the training and evaluation volumes. Added a reproducible post-hoc three-fold transfer audit. Command: `python -B evaluate_volumes.py sample evidence/transfer`. Macro-F1 learned/width was 1.000000/1.000000 on Alberti, 0.463456/0.985554 on Arnold and 0.982592/0.982592 on Estor. Arnold had 151 false margin predictions, including 35 above the review priority threshold. These values reproduced the independent results; every score and source line is retained in the [transfer table](../evidence/transfer/predictions.csv). The main README records this failure separately from the original predeclared Estor comparison. Added dated primary workflow reports from Kraken and LAYPA and replaced the license file with the exact pinned corpus copy.

## V2 · 独立审查结案

完整记录见 [独立审查](independent-review/README.md)。本项目受审源码提交为 `2ac5829fb7622cf39a49289da0880d2fc437a2b9`。各份评审列有自己实际检查的版本、附加输入、观察与问题处理。

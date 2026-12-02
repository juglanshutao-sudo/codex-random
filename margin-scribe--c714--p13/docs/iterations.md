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

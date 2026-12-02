# Kerf Folio — independent fabrication-file review

Reviewer /root/p06 authored Reed Atlas and did not implement Kerf Folio. Owner /root/p15. Pinned V1 commit `24b25c03`. Reviewed on Linux using Python, Inkscape and Poppler. I opened the comb and pair PNGs before reading the project design. I then recovered the pinned tree in /tmp/reed-review-p15 with git ls-tree and git cat-file. This review did not operate a cutter.

## First reading and scale

The seven openings and their IDs are legible in the print proof. The 20 mm scale is on the work itself. The red outlines and blue single-stroke marks are visually distinct. On the separate mating-piece sheet, SLOT 9.84 MM and TAB 10.16 MM can read as *finished* dimensions. “PATH MM” appears on the comb only. Suggest marking this distinction on the pair itself, which may be handled without the README. Owner P15, advisory.

I exported both actual SVGs to PDF with Inkscape. Poppler reported media dimensions 306.142 × 116.220 pt for the comb (108 × 41 mm) and 243.780 × 113.386 pt for the pair (86 × 40 mm). The seven CLI tests passed in the pinned tree.

## Independent clearance replay

I copied birch.json, logged an illustrative 3.07 mm measured opening for slot 05, reopened the record in another process, selected observation 4 and exported an 11.2 mm finished tab. The original slot centerline measures 2.88 mm and the uncut stock is 3.00 mm. Subtraction yields k = 0.19 mm and opening minus stock yields clearance +0.07 mm. Independent XML polygon coordinate subtraction on the exported pieces found 11.08 mm slot and 11.39 mm tab; the finished pair is (11.08+0.19) − (11.39−0.19) = +0.07 mm. The notch is 10 mm deep; tongue projection is 9 mm. The other samples exercise negative and zero clearance.

A fresh check accepted the output. Moving one tongue vertex by 0.25 mm was rejected. Reselecting a different observation invalidated the prior pair and retained the original comb. An out-of-range slot produced a clean CLI diagnostic and did not change the record SHA-256.

## Blocking geometry-boundary finding

```sh
python folio.py new large.json --stock 30 --kerf 10 --step .5 --machine A --material B --source C
python folio.py coupon large.json large.svg
python folio.py log large.json 4 snug --source hand
python folio.py select large.json 1
python folio.py pair large.json large-pair.svg --width 30
python folio.py check large.json large-pair.svg
```

The accepted record fails its first coupon export because kerf consumes the end web. Despite this, the resulting selection produced a two-piece artifact which check accepted. In the slot piece, the left cut is at x=3 mm and blue SLOT legend begins at x=6 mm. A 10 mm beam removes material 5 mm inside the contour; part of the engraving at a 3 mm inset is removed. The constant 3 mm sheet margin is also smaller than the beam radius. This is a synthetic boundary case within the documented numeric domain. Typical 0.16 mm examples passed. An input which cannot produce the promised readable coupon should be rejected at record creation, or coupons, pair engraving insets, gaps, margins and physical bounds should account for the full kerf. Include the measured/refined kerf when validating a pair. Owner P15; V1 requires repair/retest on this case and the normal-dimensional replay. Assembly force and behavior on an actual device require workshop validation.

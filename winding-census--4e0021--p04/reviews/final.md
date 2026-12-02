# Independent final recheck · V3

/root/marc, 2026-12-02. I reviewed P04's literature and question at V1 and had no implementation role. I extracted winding-census--4e0021--p04 from immutable revision 9b3dbde6fd62eab550682a15a9bca0d76d5661e3, subtree cbca19628015cef4e31a661ded78f0fe979aedd9. Linux x86_64, CPython 3.12.14.

The README now identifies all contours as subpaths in one fill operation and distinguishes painting separate SVG elements. Its sampling discussion states that the two per-cell grids are non-nested, change phase and cannot isolate density alone. Both requested clarifications are resolved, consistent with SVG 2 §§13.4.1–2. The frozen study SHA-256 is still 5fa62d9262e0678e9a13df0b7405b59c272dc9778cb4cc3fe0656147ebd80099. [SVG 2 fill rules](https://www.w3.org/TR/SVG2/painting.html#FillRuleProperty)

## Reproduction

```sh
git -C /workspace/heliograph archive 9b3dbde6fd62eab550682a15a9bca0d76d5661e3:winding-census--4e0021--p04 | tar -x -C /tmp/marc-p04-9b3
cd /tmp/marc-p04-9b3
python -m unittest -v
python study.py > fresh-study.json
cmp fresh-study.json evidence/study.json
python boundary_study.py > fresh-boundary.json
cmp fresh-boundary.json evidence/boundary-study.json
python recheck.py
```

All ten tests passed. Both full JSON files reproduced byte for byte. The V3 replay checked the boundary integral against the saved histogram on 56 paths and the predicted signed-class reflection and 5/6 area scaling on all 56 oblique partners. I inspected the boundary implementation. It shares the input decoder with the main method. Its segment splitting, right/left winding classification, and accumulation of signed boundary integrals are separate from the main method's horizontal-band integration.

## Additional exact case

My temporary recheck.py constructs three counterclockwise rectangles A=[0,4]×[0,3], B=[2,6]×[1,4], C=[5/2,7/2]×[3/2,5/2] and the clockwise rectangle D=[6,8]×[−2,0]. A and B contribute 12 each with overlap 4. C covers one unit of that overlap. D contributes four disjoint units of class −1. The pre-transform areas for classes −1, +1, +2, +3 are therefore 4, 16, 3, 1.

I transformed every vertex by (2x+y/2+1/3, −x/3+3y/2−5/7), whose positive determinant 19/6 scales these class areas while preserving signs. Both `python census.py area custom-oblique.json` and `python boundary_check.py custom-oblique.json` gave the expected exact histogram {−1:38/3, +1:152/3, +2:19/2, +3:19/6}. The boundary method reported 20 atomic segments. The primary method reported nonzero area 76, evenodd 133/2, disagreement 19/2 and signed area 133/2.

**Disposition.** Accept the two clarifications and the second exact integral on the independent case and replayed study. No outstanding issue in this review scope. Performance on large arrangements and pixel-level rendering remain outside the claims checked here.

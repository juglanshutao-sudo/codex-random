# Independent question and literature review · V1

Reviewer /root/marc, 2026-12-01. I did not implement this project. I reviewed winding-census--4e0021--p04 at ecaf3cdcd419a8342ad9e60361a84bde7f704250, tree a1bf5d713cc71caee56a85015a3161d8bc01e87e. Linux x86_64, Python 3.12.14. The question was whether the experiment and claimed interpretations correspond to established winding/fill definitions, including exterior and coincidence.

## Primary sources and scope

- SVG 2 sections 13.4.1–2 define interior with respect to all subpaths of one graphical element, implicitly close open subpaths, include the geometric outline in the fill, and distinguish directed crossings from parity. These clauses support the documented boundary convention and the interpretation of disagreement on nonzero even winding. Winding itself can be left undefined on the contour. The SVG text supplies paint semantics, not an exact area algorithm. [W3C, SVG 2 painting](https://www.w3.org/TR/SVG2/painting.html#FillRuleProperty)
- GLU 1.3 §5.4, printed p.15, states counterclockwise positive, adds contributions of multiple contours, and assigns the same winding within each region. Section 5.5 illustrates whole-contour reversal and boolean uses. Thus orientation reversal and multiple-cover classification have known theoretical answers. Summing area separately for each signed winding and exposing exact witnesses is a useful implementation/teaching deliverable. [Khronos, OpenGL Utility Library 1.3](https://registry.khronos.org/OpenGL/specs/gl/glu1.3.pdf)
- Eric Haines's author-hosted draft, linked to the 1994 Graphics Gems IV publication, discusses the pentagram's even center and winding two, compound outlines, and choices for vertex-ray coincidences. This is relevant point-classification prior art. Its examples alone cannot verify integrals of possibly self-intersecting contours. [Haines, Point in Polygon Strategies](https://erich.realtimerendering.com/ptinpoly/)

The unbounded face of a finite closed walk has winding 0. Its area is infinite, so omitting winding 0 from the global finite histogram is appropriate. A finite zero-winding band may be a hole, canceled interior, or a slice within the unbounded face; band finiteness alone says nothing about face topology.

## Representative executions

```sh
git -C /workspace/heliograph archive ecaf3cdcd419a8342ad9e60361a84bde7f704250:winding-census--4e0021--p04 | tar -x -C /tmp/marc-p04-ecaf
cd /tmp/marc-p04-ecaf
python source_checks.py
python -m unittest -v
sha256sum docs/frozen-study.md
```

The temporary source_checks.py called the actual CLI through subprocesses. The two 3×2 overlapping rectangles in `area examples/overlap.json --bands` overlap by 3. Equal orientation gave classes +1:6, +2:3 and nonzero/evenodd/signed areas 9/6/12. Reversing contour 2 gave classes −1:3, +1:3 and areas 6/6/0. The point (2,1) in the original overlap had winding 2 and exactly one fill rule selected it. Exterior point (7,7) had winding 0 with both rules false.

I also sent two identical squares with opposite orientations, `[[0,0],[2,0],[2,2],[0,2]]` and its reverse, to `area - --bands` and `point - X Y`. Both fill areas and signed area vanished. The finite interior band had area 4 and winding 0, while the edge point (1,0) returned boundary true and both fills true. In the nested-square fixture with `--reverse 2`, the central finite zero-class band had area 4, surrounded by 12 units of class +1. These cases support the stated distinction between outline membership, unsigned fill area and algebraic signed area. All seven existing tests passed.

## Hypotheses, claims and requested clarification

The frozen file's SHA-256 matches the documented 5fa62d9262e0678e9a13df0b7405b59c272dc9778cb4cc3fe0656147ebd80099. This corroborates file identity, without independently establishing its recording time. H1 and H2 serve as implementation checks against known consequences of the definitions. H3 is testable and correctly refuted by the reported 19 better, 26 tied and 3 worse results. It tests these 48 walks and these offsets. A fixed fractional offset in each 12×12 cell shifts sample sites relative to the 6×6 grid: coarse sample sites are not retained. The result cannot isolate grid density from phase, nor establish a convergence rate.

Two clarifications would make the experiment easier to apply: state that all supplied contours are subpaths in **one** fill operation (separate SVG elements paint independently), and describe the two sampling grids as non-nested. For example, the two rectangles' overlap is visible when painted as separate opaque SVG elements under either fill rule. It is the compound-path configuration that has an evenodd hole. A second area integration method remains a worthwhile quantitative check outside this literature role.

**Disposition.** Rules, sign convention, zero class, documented counterexamples and bounded hypotheses agree with the cited works on the tested domain. The clarification requests affect interpretation rather than the reproduced area values. I did not certify performance, general exactness or renderer rasterization.

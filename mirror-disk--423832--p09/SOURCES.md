# References and rights

These three references were inspected as published technical pages during development. No code, images or fonts were imported from them.

| Reference | Material inspected | Implementation comparison |
|---|---|---|
| [David E. Joyce, Hyperbolic Tessellations](https://mathcs.clarku.edu/~djoyce/poincare/poincare.html) | Sections on the regular {5,4} tiling, its dual and the shrinkage of apparent size near the boundary | Mirror Disk reproduces right-angled polygon chambers and places a deformable, asymmetric master in every visited one. It covers three regular families, a subset of Joyce's illustrated tessellations. |
| [Malin Christersson, Inversion in Circle](https://www.malinc.se/noneuclidean/en/circleinversion.php) | The geodesic-inversion proof, Theorem 8, including the cross-ratio argument for distance preservation | Tests directly evaluate the hyperbolic distance between a pair before and after each generator. The studio shows the reflected master without reproducing the proof or its diagrams. |
| [Michael P. Hitchman, The Poincaré Disk Model, §5.1](https://math.libretexts.org/Bookshelves/Geometry/Geometry_with_an_Introduction_to_Cosmic_Topology_%28Hitchman%29/05%3A_Hyperbolic_Geometry/5.01%3A_The_Poincare_Disk_Model) | Definition and discussion of reflections in orthogonal clines and of compositions of inversions | Original complex-coefficient composition code handles reversing and preserving maps with one parity bit. It specializes to the polygon systems in this studio. |

The UI, fish, logo, generated figures, demo and implementation are original work made for this batch. System fonts render on the visitor's machine. No font files are bundled. The accompanying MIT license covers this project.

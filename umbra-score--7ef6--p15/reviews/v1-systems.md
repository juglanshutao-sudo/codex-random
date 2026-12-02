# P15 · Umbra Score independent review

Reviewer `/root/systems_review`. Product `20261201-7ef6eccb27-P15`, V1, frozen revision `049e542f55b881af4c82c8a9e4d5e806e8b31b24`. I tested with Python 3.12.14 and Chromium 156.0.8078.79. Browser verification served temporary SVG outputs over localhost. The independent probes are reproducible from this review directory with `python3 -B review_probe.py 15`. The playback check needs Chromium and permission to open a temporary localhost server.

## Blind contact print review

I opened the six-frame contact print before reading the documentation or code. Peach light against a mauve lake and ink reeds creates a clear dusk atmosphere. The sun and layered shoreline anchor all six frames. Long bills, trailing feet and sharp feather cuts make the birds legible, and the overlapping silhouettes at 4.1 seconds are the strongest composition. Differences in scale and opacity suggest depth. The birds retain broadly similar wing-up gestures, so the still sequence communicates travel more strongly than articulated wing movement or changes in edge softness. The contact print is legible and neatly staged. I used live playback to assess the seam.

## Observed evidence

- `python3 -B verify.py` exited 0 with 14 tests, reproduced the V0 rational calculation and emitted both example pairs. Fresh CLI Bellwether outputs matched the bundled SVG bytes. The release scene reports 2 occluders, 204 samples and 6 contact frames.
- I validated the minimum score, rendered it, changed the near diamond depth from 5 to 3, rendered into the same destination and parsed both SVG loops. The near start scale changed from 2 to 10/3. Every far diamond transform stayed identical. Changing the near depth to -1 caused exit 2 and named the failed plane order at 0 s. Both existing outputs retained their hashes.
- In a fresh Chromium session, I sought to all six contact times and to 0, 7.999, 8 and 8.001 s. The first and exact-wrap transforms matched. Maximum difference across the ±1 ms seam was 0.112259. Removing tile coordinates, the largest still-versus-live matrix discrepancy was 0.000214. Reduced-motion emulation hid the moving group and displayed the stationary group.

## Findings

**Rapid depth changes can materially distort motion between samples.** A 1-second, 4 fps score with screen depth 64 and stationary lamp at z=0 is accepted. Give one square cutout depth 1 at t=0 and depth 10 at t=0.24, with its x and y centered on the lamp and contact frames at 0 and 0.5. The first two emitted scale samples are 64 and 6.4. In Chromium at 0.12 s the observed scale was 35.200241. The geometric scale is 64/5.5, or 11.636364, so the displayed scale overshot by 202.50%. This is the documented sampling limit under an intentionally steep supported score. It leaves Bellwether's demonstrated accuracy intact. Adaptive subdivisions based on screen-space transform error, or a diagnostic when a chosen sample rate misses a tolerance, would keep the smallest permissible authored scores from producing this much distortion.

**The simple-polygon guidance is unenforced.** Replace the near diamond's points in the minimum score with `[[0,0],[5,4],[0,4],[4,0]]`. Opposite edges cross, the signed area is nonzero, and `validate` succeeds. The SVG fills that path under SVG rules. An explicit self-intersection check would catch this kind of edit before export. The README's Markdown source also escapes many inline backticks and fenced examples, making the quick-start harder to scan and copy when rendered.

## Value against precedent

Motion Canvas, Manim and SVG.js provide ways to animate authored transforms. This compiler makes a change to one physical parameter drive coordinated position and scale, then generates a matching portable loop and contact print from the common pose table. The independent depth edit and six live comparisons establish that workflow on the supplied project. A bound on interpolation error would make fast-depth shots easier to author. Flat point lighting, rigid cutouts and ordinary painter-order overlap set the current visual vocabulary.

Verdict. The supplied artwork and its normal authoring, validation and offline playback flow worked. The sharp moving-depth case makes the sampling limit visible and measurable.

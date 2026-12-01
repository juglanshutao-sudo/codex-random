# Development record

## V0 · Can a moving mark become an ensemble, then clear?

Before implementation, [the charter](charter.md) set a four-movement score, a 22-second target and a falsifiable picture test. A small pen simulation rendered four moments on a 320 × 180 surface. Run `python -B evidence/spike/spike.py` to recreate the [contact sheet](../evidence/spike/v0.jpg) and [measurements](../evidence/spike/measurements.json). The area above the prototype’s ink threshold was 0.11%, 5.40%, 14.29% and 5.80% at its four samples.

Inspecting the images exposed two problems. The identical one-pixel voices looked like wires, and the westward edge of the knot acquired dark vertical stripes as the prototype’s nibs continued to write behind the eraser. The separate opening, fan and knot were readable at thumbnail size. Those observations justified carrying the movement score forward.

## V1 · Finish the film and verify the edition

The finished score gives forty pencils individual arrival times, nib widths, pressures and delayed paths. Broken streaks and deposits catch on a static paper tooth. The strokes turn around a sheared orbit and the individual pencils lift before the eraser takes over. An irregular erasing boundary leaves pigment in the tooth. The final hand echoes the opening bend. Original sound follows the same pencil coordinates and leaves a measured rest for the handover.

```sh
python -B render.py --out evidence/edition
python -B verify.py --report evidence/verification.json
```

FFprobe and full decoding found 528 H.264 frames at 768 × 432, 24 fps, and a 22.000 s mono AAC track. A clean second rendering matched every decoded video frame and the full decoded soundtrack. Seed 620 at the same size, frame rate and time gave a dark-mask intersection-over-union of 0.589 with seed 619 at compression. At the five sampled frames, the proportion of the decoded image below a mean RGB value of 180 was 0.27%, 4.83%, 12.64%, 4.71% and 1.52%. The reply darkened 3.65% of its local evaluation patch. Audio RMS rose from 0.084 in the opening to 0.185 in compression, reached zero during the rest and rose to 0.080 during the reply. Peak absolute decoded sample was 0.740.

Inspected the five decoded pictures together and the compression frame at full size. The gathering is visible in the left-to-right spacing, the eye retains light interior pockets and the uneven eraser front reads against the surviving dark knot. The final hand is deliberately quiet against the ghost drawing. The first motion threshold used a frame-wide mean; diagnostic decoding showed that even a moving, visible opening tip occupies just a few thumbnail pixels. The final acceptance counts locally changed pixels and verifies motion independently in each scored passage.

The human meaning of the handover remains open to interpretation. Automated checks cover position, density, motion, duration, signal levels and rendering repeatability. Cross-platform decode and the clarity of the final motif at phone size have not been evaluated. V1 is ready for independent comparison.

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

## V2 · Separate the reply spatially

The [independent review](reviews/P10-epsilon.md) saw a new dark hand in V1 but found its relation to the opening less apparent in a small montage. Keep the ghost and move the returning pencil below the left-hand source gesture. Broaden the nib, return its shape almost to the original scale, bring its entrance forward from 19.85 to 19.55 s, and increase the finished hold from 0.66 to 1.20 s. V2 was rendered separately and inspected before V3.

The released [V1 film and manifest](../evidence/revisions/v1/) and [V2 cut](../evidence/revisions/v2/) remain encoded in full. Decode them beside [V3](../evidence/edition/) at 3.00, 19.42 and 21.75 s. The [comparison sheet](../evidence/exhibition/cut-comparison.jpg) shows the original return against the ghosted orbital crossing and the revised return below the original bend.

At 320-pixel display width, the reply changed 178 pixels in V1 and 268 in V2. Of those pixels, 28.65% in V1 and 100% in V2 fell onto clear paper. At 160 pixels the respective values were 28.57% and 100%. “Changed” means the mean RGB value at 21.75 s dropped by more than 12 levels relative to 19.42 s. “Clear” means the pre-reply image lay within eight darkening levels of the initially blank sheet. These are measurements from the decoded movies displayed at two small sizes.

## V3 · Give the returning hand a timed signature

The source gesture now finishes by 2.58 s, with the first follower arriving after 3 s. The opening can be seen whole before the chorus enters. Both the red pencil and the black returning hand press at 17%, 40% and 79% of the gesture. Each pressure swell thickens the nib and excites a short shaft resonance. The opening’s rising then falling interval contour returns a fifth lower, compressed into 1.25 s. The eraser keeps its softer unpitched texture, and the end still retains the carbon stain.

These decisions take up three specific observations from the [source readings](charter.md). The timing and spacing of the chorus give the initial pencil its solo as in the formal economy of *Lines Horizontal*. The old line stays visible below later marks in the manner described in Kentridge’s account of erasure. Lye’s alignment of material marks with sound led here to one clock driving individual nib swells and resonances. All shapes and waveforms are original.

[Independent model reader P14](reviews/P10-extra-first.md) received only the nine-frame, 320-pixel uncued sequence. They described concentration at the red line’s turn, a dark right-hand loop, fading traces, and a fresh stroke on the lower left. They could not infer the cause of the fading from the stills. They did not spontaneously identify the opening–closing visual rhyme. The nine stills contain no audio. This gives evidence that the new hand separates at that size. A human audience trial and subjective audio evaluation remain open.

```sh
python -B render.py --out evidence/edition
python -B exhibit.py
python -B verify.py --report evidence/verification.json
```

The [time series](../evidence/exhibition/decoded-audio-levels.csv) contains RMS and peak values from 2,200 consecutive 10 ms windows of final decoded AAC. In 90 ms windows after the six projected attacks, an FFT measured the intended pitches against neighboring frequency bands. V3 prominence was 27.12–32.34 dB. The same windows and frequencies in V2 measured −6.44 to +3.39 dB. This documents placement and tonal content. No subjective judgment of timbre or loudness is claimed. The [lossless master](../evidence/edition/original.wav) can be played separately.

The [final poster](../evidence/exhibition/exhibition-poster.jpg) uses the actual decoded compression frame. Inspection covered the poster, the uncued phone-width sequence, the three-cut comparison and the native picture. V3 retains the 22.00 s, 528-frame projection format. [Current verification results](../evidence/verification.json) and [raw cut measurements](../evidence/exhibition/cut-measurements.json).

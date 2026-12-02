# P11 · Tunnel Folio · independent visual and use review

## First look, before reading the implementation

I opened the assembly proof and three inspection sheets directly. The composition frames a recognizable striped lighthouse and sun between two banks inside a dark cave mouth. The proof shows four separated cards with a 0 / 12 / 27 / 44 mm station schedule. The binding page includes a section of the folded rail and names the paper, cutting order, glue faces and alignment sequence. The card page shows trim ticks around an intact rectangle and a conspicuous white cutout; the rail sheet labels the fins and distinguishes mountain and valley folds with different dashes and colors. Each of these paper sheets includes a 50 mm print gauge. The open-book image has solid tan side faces and cannot by itself teach the pleat pattern. The separate rail and binding pages carry that information.

| Examined image | SHA-256 |
| --- | --- |
| demo/assembly.png | 8c5034368f5bca02502d7981a927735e5c2a9d47f35a712b74a7a4cd8deae980 |
| evidence/inspection-1.png | 00cf5b6f145e32d5ace0b14c37f4a8693057221ffeae144da34524acda9dfcb4 |
| evidence/inspection-2.png | 9990a88e4e545c765eba8039c149299b3083bf67b671e80e3d126afbb96f2f7f |
| evidence/inspection-6.png | e1ba16f2422e0132ad2ffb7f2e7ce3f0f6c79764923c1449da7cc94e392797cb |

## Print and physical geometry in software

Independent reviewer `/root/review_visual`, 2026-12-02 UTC. In an isolated copy I ran the following.

```sh
python -B geometry.py
python -B verify.py
python -B folio.py build examples/gull-point.json --strict --out /tmp/r003-visual/gull
diff -qr demo /tmp/r003-visual/gull
pdfinfo /tmp/r003-visual/gull/print-kit.pdf
```

All seven geometry and print tests passed, including strict blocking, crossed contours, glue-margin invasion, paper overflow, edited-destination protection and independent A4/Letter page checks. The fresh A4 PDF, proof PNG and sightline JSON were byte-identical to the sample. The corresponding SHA-256 values are 299f21fa98b2f2baec020240114d76c2b4dcc7fc1b8ed18278ee86d0316f3933, 8c5034368f5bca02502d7981a927735e5c2a9d47f35a712b74a7a4cd8deae980 and f1bfd1dac3105c67eb62e2497d5d711dea04ce89a8c0b30b35db5528c957448e. The three sightlines reported full sampled visibility of the tree crown, lantern room and sun. All seven fresh pages rasterized identically to the published PDF.

I independently extracted the 13 vertical score strokes from each PDF rail sheet and converted PDF points to millimeters. The three printed half-webs are 8.48528, 9.60469 and 10.40432 mm. With 6 mm outward flare, twice the square root of (half-web² − flare²) gives open gaps of 11.99998, 15.00001 and 16.99998 mm. The corresponding opposite-rail strokes use reversed dash patterns. The 96.98859 mm strip, 104 mm height, 150 mm card width and 5 mm fins agree with the assembly geometry. This checks the ideal cut pattern in software. Paper grain, thickness, fold memory, glue and closed-stack interference require a physical build.

## Strict sightline check can silently miss a detected leak

Use a copy of the scene with these changes. Retain the first and last layers and clear their target lists. Use one 20 mm gap, eye distance 180 mm, eye travel 0 mm, fin 2 mm and frame minimum 1 mm. Set the front hole to the following normalized vertices in order.

```json
[[80,100],[890,100],[890,490],[953,502.7778],[890,516],[890,900],[80,900]]
```

An independent Matplotlib polygon test on the same documented 256 × 180 cell centers gives 29,990 front-aperture rays. The ray at (951.171875, 502.777778) reaches (1001.302083, 503.086420) on the backing plane and misses the card. Exactly one sampled ray leaks, or 0.00333444%. The command `python -B folio.py check sliver.json --strict` reports “leak 0%” in each view and exits 0. The warning threshold uses a percentage rounded to two decimals before comparing with zero. Check the integer miss count before rounding for display, and include the counts in the report so a user can reproduce rare misses. The example kit itself reproduced as shown.

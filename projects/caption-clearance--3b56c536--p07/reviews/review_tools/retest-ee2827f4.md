# Caption Clearance independent release retest

Project 20261201-3b56c536-P07. Reviewer /root/review_tools. Immutable commit ee2827f426d962a25aca3bb78b18ed20f09b4f65. Tested 2026-12-02 on Linux x86_64 with CPython 3.12.14.

**PASS. Release sign-off for the tested scope. The original release blocker is closed. Open findings: none.**

I reviewed the archived studio and wrapping PNGs before reading the revised implementation. The upper and lower frames both display the end of the pressure-valve instruction on a second line. The short studio cues clear the changing bands; the purple full-frame slide remains visible beneath the preserved cue.

I ran the actual CLI with an empty region list, then with a full-width lower panel. Fresh headless Chromium at 640×360 rendered the two separate exports and an unchanged reference. For the long sentence, painted bounds were [20,318,624,359] in lower and [20,21,624,62] in upper. For the wide-glyph cue, bounds were [6,339,634,359] in lower and [6,21,634,41] in upper. For all four, the cropped dimensions and every RGB byte equalled the original native reference. I inspected all four fresh screenshots and saw the same full text in both positions. The runs used Chromium 156.0.8078.79, Playwright via its local process interface and generated local WebM; sandboxed network permission was granted for browser process communication.

For the measured-margin fixture the approximate run correctly produced a review item identifying Left margin at 2000–4000 ms. The fresh --native pass read the active track and accepted the authored lower position. Its padded footprint was x=0.403125–0.596875, clear of the protected x=0.12–0.16 range, with zero conflicts. All 13 standard project tests passed. The native result applies to this named browser, viewport and font configuration.

## Reproduce

The independent tests ran from a fresh Git archive and wrote their fixtures to temporary directories. Exact subprocess invocations, observed output and raw evidence accompany this review.

```sh
mkdir -p /tmp/review-tools-ee2827f4
git -C /workspace/20261201-3b56c536 archive ee2827f426d962a25aca3bb78b18ed20f09b4f65 projects _lab/batches/20261201-3b56c536/briefs | tar -x -C /tmp/review-tools-ee2827f4
cd /tmp/review-tools-ee2827f4/projects/*--p07
python -B tests/check.py
python -B /workspace/scratch/reviews/P07/review_tools/native-ee2827f4.py
```

[suite-ee2827f4.txt](suite-ee2827f4.txt) · [native-ee2827f4.txt](native-ee2827f4.txt) · [raster-ee2827f4/measured.json](raster-ee2827f4/measured.json) · [raster-ee2827f4/upper/native-01.png](raster-ee2827f4/upper/native-01.png) · [raster-ee2827f4/lower/native-01.png](raster-ee2827f4/lower/native-01.png) · [raster-ee2827f4/upper/native-02.png](raster-ee2827f4/upper/native-02.png) · [raster-ee2827f4/lower/native-02.png](raster-ee2827f4/lower/native-02.png)

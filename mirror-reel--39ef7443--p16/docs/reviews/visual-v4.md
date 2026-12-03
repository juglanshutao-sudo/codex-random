# V4 independent print retest

The browser-margin defect found in the [previous review](visual-final.md) is resolved in Chromium 156.0.8078.79. I served the five application files directly from frozen revision 915c68c81067f20da9d2b28c9718dbabb48de779, selected the calibration artwork, downloaded both files from the interface and printed each standalone SVG at A4 landscape, scale 100%. I measured the calibration line in the resulting PDF vector geometry.

| Actual download | 0 mm requested margins | 10 mm requested margins |
| --- | --- | --- |
| 8 facets, 160 mm strip and mirror core | 1 page, 50.021 mm | 1 page, 50.021 mm |
| 8 facets, 160 mm registration jig | 1 page, 50.021 mm | 1 page, 50.021 mm |
| 16 facets, 100 mm strip and mirror core | 1 page, 50.021 mm | 1 page, 50.021 mm |
| 16 facets, 100 mm registration jig | 1 page, 50.021 mm | 1 page, 50.021 mm |

The earlier 10 mm-margin result was two pages and a 46.789 mm line. The revised on-page instruction also specifies zero margins, actual size and a single page, and asks the maker to measure the printed gauge. This retest verifies browser output. Physical printing and assembly remain unverified.

[Raw measurements and download hashes](visual-v4-raw.txt) · [Independent rerunnable probe](visual-v4-probe.py)

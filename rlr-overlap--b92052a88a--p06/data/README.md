# Station files and reuse

The bundled files are byte-for-byte excerpts from two PSMSL monthly Revised Local Reference files. Both stations list NOAA / National Ocean Service as the data authority. The full files were fetched on 2 December 2026. The station pages identify 23 November 2026 as their database extraction. The selected interval is January 1976 to December 1979. Both stations supply actual month means with the PSMSL interpolation marker in this interval. It is a demonstration of screening and offers no basis for a long-term climate inference.

| ID | Station and documentation | Original monthly observations | Included rows |
|---|---|---|---:|
| 10 | [San Francisco](https://psmsl.org/data/obtaining/stations/10.php) | [10.rlrdata](https://psmsl.org/data/obtaining/rlr.monthly.data/10.rlrdata) | 48 |
| 12 | [New York (The Battery)](https://psmsl.org/data/obtaining/stations/12.php) | [12.rlrdata](https://psmsl.org/data/obtaining/rlr.monthly.data/12.rlrdata) | 48 |

The station notes matter. San Francisco’s archive joins three historical sites with different RLR factors. New York’s early record includes a documented interval interpolated from half-tide levels. Consult the linked notes before choosing a longer window.

**Reuse basis.** The data come directly from PSMSL. In their presentation *The Permanent Service for Mean Sea Level*, Hibbert, Matthews and other PSMSL staff state on slide 4 that all data from the service are “freely available for use without restriction.” This is the provider statement supporting inclusion of the two excerpts. We retain the station authorities, database date, file sources and requested attribution. [Provider statement, slide 4](https://oceanexpert.org/downloadFile/37057%26version%3D1.0%26lang%3D1%26format%3D1#page=4) · [PSMSL citation guidance](https://psmsl.org/data/obtaining/reference.php)

Permanent Service for Mean Sea Level (PSMSL), 2026, *Tide Gauge Data*, database retrieval date 23 Nov 2026. [Data catalogue](https://psmsl.org/data/obtaining/)

Holgate, S. J. et al. (2013). *New Data Systems and Products at the Permanent Service for Mean Sea Level*. Journal of Coastal Research 29(3), 493–504. [Paper](https://doi.org/10.2112/JCOASTRES-D-12-00175.1)

**Reproduce the excerpt.** Download either linked original to an empty directory using its numeric filename, check the full SHA-256 against `sources.json`, then select the four original year blocks. An upstream revision may change the complete-file hash. The included excerpt hashes describe the bytes used here.

```sh
LC_ALL=C awk '$1+0 >= 1976 && $1+0 < 1980' 10.rlrdata > sample-10.rlrdata
sha256sum sample-10.rlrdata
```

The two files in `hand/` are original fictional records for manual checks. Their dates and cutoffs exercise the algorithm. Their level values do not describe real stations.

The files in `seasonal/` implement the original two-year counterexample specified by the independent project reviewer. A equals 6220 mm during January–June and 5980 mm during July–December. B reverses the pattern and flags June 2001 as interpolated. The exact full-cycle mean at either fictional gauge is 6100 mm.

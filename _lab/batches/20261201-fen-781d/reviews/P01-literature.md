# P01 · Literature and scope review

Reviewer `/root/p09`, independent of P01 implementation. Reviewed V1 at `37ba40dafd35d454ffbfa6fed23257cde4903ddd` on CPython 3.12.14. Scope covers the source-to-model chain, the sign and scale of the observations, and the geographical and temporal extent of the conclusions.

I compared the noon calendar phase, all five coefficients and leap denominator with NOAA p. 1. USNO specifies the J2000 epoch at noon, the adopted linear anomaly, mean longitude and secular obliquity, and the difference of mean longitude and right ascension. Its published accuracy applies to its truncated harmonic longitude. The README describes the project's Kepler substitution accurately. Horizons quantities 42 and 49 agree with the exported local apparent hour angle and UT1−UTC. At noon UTC on longitude zero the subtraction of DUT1 from angle × 3,600 uses the correct sign. The archived response states DE441, topocentric equator, airless, and 13 monthly noons. These data support a spot check only. [NOAA](https://gml.noaa.gov/grad/solcalc/solareqns.PDF) · [USNO](https://aa.usno.navy.mil/faq/sun_approx) · [Horizons](https://ssd.jpl.nasa.gov/horizons/manual.html)

Replay from the reviewed project directory:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -q
python3 sundial.py study --out /tmp/fen-p09-review-p01
cmp evidence/ephemeris.csv /tmp/fen-p09-review-p01/ephemeris.csv
cmp evidence/daily.csv.gz /tmp/fen-p09-review-p01/daily.csv.gz
```

Six tests passed and both comparisons matched byte-for-byte. The 14,610 dates yielded 2,763 model-pair differences above 30 s. The peak was 53.433154 s on 2037-01-11. Among 13 archived reference dates the orbital-model peak was 1.399879 s. The dated reference is an independent source but the study is a finite comparison of published models and observations. No global novelty, prediction for other sites, or full-range 5 s bound follows.

**Verdict: pass for the stated literature and scope.** One presentation gap for the owner: the protocol calls for the individual eccentricity and tilt controls and the V1 README demonstrates only combined zeros. On 2024-02-14, `python3 sundial.py date 2024-02-14` returned −14.160797 min; adding `--tilt 0` gives −5.071203, adding `--eccentricity 0` alone gives −9.247722, and both switches together give zero. A short dated control table would make the mechanism verifiable to readers. This is a nonblocking documentation follow-up, outside the primary falsification.

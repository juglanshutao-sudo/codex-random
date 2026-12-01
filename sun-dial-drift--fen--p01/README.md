# Sun Dial Drift · 日晷与均时差

日晷比地方平太阳时快还是慢？本实验在每日世界时正午比较 NOAA 的双谐波日历公式与椭圆轨道模型，再用 JPL 的独立太阳历表检验两者。正值代表日晷快。例子中的时间均为地方太阳时，换算到民用钟表还需要经度和时区。

## Run

Python 3.10+ with standard library. Verified with Python 3.12.14. Run from this directory.

```bash
./sundial.py date 2024-02-29
./sundial.py date 2024-02-29 --eccentricity 0 --tilt 0
./sundial.py study --out /tmp/sundial-replay
python3 -m unittest -v
```

The date command accepts 1800–2199, eccentricity 0–0.8 and fixed obliquity 0–85°. Non-Earth parameters are thought experiments. The study command accepts optional inclusive start/end years. It writes daily raw rows, a monthly reference comparison and a JSON result. The independent sample always uses its original dates. Use an empty output directory to retain other runs.

## Primary experiment

The fixed hypothesis allowed 30 s absolute discrepancy each day across 2000–2039. **2,763 of 14,610 days exceeded it.** RMS discrepancy was 22.75 s. The worst day was 2037-01-11, with 53.43 s. The JPL monthly sample showed up to 1.40 s absolute orbital-model discrepancy, within its prespecified 5 s allowance. The harmonic estimate differed by up to 46.47 s on those 13 dates. The 40-year grid compares two models; independent ephemeris validation covers a smaller set. [Protocol](PROTOCOL.md) · [Summary](evidence/summary.json) · [Daily data](evidence/daily.csv.gz) · [JPL residuals](evidence/ephemeris.csv)

## Method and references

* NOAA specifies the coefficients and fractional-year phase, including the 366-day leap denominator. This compact calculation requires the day of the year. Its expression alone supplies no day-specific residual. We evaluated the published equation at 12 UT. [NOAA General Solar Position Calculations, p. 1](https://gml.noaa.gov/grad/solcalc/solareqns.PDF)
* USNO gives the J2000 mean anomaly, apparent mean longitude, secular obliquity and right-ascension projection. Our comparator replaces its truncated longitude correction with the true-minus-mean anomaly from Kepler's equation at fixed eccentricity 0.01671. One revolution equals 1,440 minutes of solar time. The principal signed longitude–ascension difference eliminates branch discontinuities. USNO's stated positional accuracy applies to its own formula. Secular eccentricity, detailed perturbations and nutation limit our comparator. [USNO approximate solar coordinates](https://aa.usno.navy.mil/faq/sun_approx)
* JPL Horizons supplied 13 DE441 topocentric solar hour angles at 12 UTC on the prime meridian (equator, sea level, airless), plus UT1−UTC. In seconds, E = 3600 × hour angle − DUT1. A site's apparent hour angle includes topocentric effects. This independent sample checks sign, scale and approximate absolute error. The CLI does all routine calculations offline with the original table included. [Archived JPL response](data/horizons-monthly.txt) · [Horizons manual, quantities 42 and 49](https://ssd.jpl.nasa.gov/horizons/manual.html)
* The USNO describes the sundial interpretation and the two physical causes of the seasonal signal. The combination of the signed residual, parameter controls and archived measurements is this project's contribution. [USNO equation of time](https://aa.usno.navy.mil/faq/eqtime)

## Provenance

The P01 project owner implemented the CLI, tests and experiment here. Source materials were read through web search. Horizons was queried directly with the public HTTP API. Source code is original to this repository. Reference formulas were independently implemented from the cited documentation. The JPL response retains its attribution and service notices. See the [development record](STAGES.md).

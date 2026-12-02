# Pressure witnesses and the pressure-only base radius

For each moving segment, use the low-lift end as the phase origin and write its radius as P + h f(w). Here P is the prime radius plus the lower endpoint lift, h is the positive stroke magnitude, and β is its span in radians. For a return, actual driver phase u = 1 − w. The four supplied laws satisfy f(1−w)=1−f(w) and have symmetric dimensionless rate g=f′. By symmetry the pressure magnitude reaches its maximum in the low-lift half, since the other half has the same numerator and a larger radius.

The pressure tangent magnitude is h g/[β(P+h f)]. Its interior stationary condition is D = (log g)′(P+h f) − h g = 0. Differentiation cancels the two g′ terms and gives D′ = (log g)″(P+h f). Up to positive constants g is sin(πw), sin²(πw), [w(1−w)]² or [w(1−w)]³. Each has strictly concave log rate on (0,1). D decreases from positive values near zero to a negative value at the midpoint. The single root therefore gives the peak. A dwell gives zero over the whole segment.

The implementation bisects on (0, 1/2), stopping at adjacent floating-point phases or after 64 subdivisions. It uses a small-argument series for cycloidal displacement near zero. A segment witness gives signed pressure, segment index and law, actual driver angle and segment phase, plus the final low-lift phase bracket. The bracket records the numerical search; its endpoints have no outward-rounded error guarantee. In a multiway tie the first peak is reported, and the per-segment list preserves other witnesses.

For a pressure preference L with 0 < L < 90°, impose Rb ≥ |s′|/tan L − s − Rr at every phase. Maximizing the right side of each stroke gives (log g)′ = β tan L, another unique half-stroke crossing. Take the largest bound across the segments and clamp at zero. The angle supporting the bound may differ from the current design's peak angle because changing the base radius also moves the pressure peak. A moving stroke has no finite radius satisfying a zero-degree limit; 90 degrees imposes no positive lower bound. A mathematically unrepresentable bound is identified in the report. Curvature and all other design criteria are evaluated separately from this bound.

## Example witnesses

Run the following commands in fresh output folders. Both cases exceed the chosen pressure limit and return 3 after creating their outputs.

```sh
python3 -B camfolio.py examples/between-rows.json --step 30 --out build/coarse --fail-on-risk
python3 -B camfolio.py examples/metu-pressure.json --out build/metu --fail-on-risk
```

| Case | Grid maximum | Refined maximum | Governing phase angle | Limit | Pressure-only minimum Rb |
| --- | ---: | ---: | ---: | ---: | ---: |
| Harmonic witness, Rb 39.2 mm | 56.155031° | 56.647693° | 24.026656° | 56.4° | 39.780376 mm |
| METU cycloidal, Rb 50 mm | 26.108739° | 26.109287° | 53.814545° | 26° | 50.367885 mm |

At 30° requested maximum spacing the harmonic example still receives the minimum eight equal subdivisions per stroke. The coarse grid records zero over-limit rows. The refined criterion triggers the CLI's exit status. Return pressure has the same magnitude and opposite sign on the mirrored return. The design bound can be checked by rerunning just below and just above it; the tests use ±0.0001 mm.

A separate reference maximizes the raw angle by golden-section search for all 36 predeclared study cases. For a harmonic rise h/P = q, the closed-form maximizer is w = acos(q/(2+q))/π and tan |φ| = πq/[2β√(1+q)]. These checks exercise independent computations as well as asymmetric and nonzero-lower-endpoint motion schedules. Only the four supported analytic laws use this peak calculation. The offset and curvature screen still samples the geometry.

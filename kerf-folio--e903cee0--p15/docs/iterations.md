# Development record

## V0 · edge-removal feasibility

The main risk was applying the same sign, or a doubled allowance, to an internal opening and an external tongue. The independent interval calculation in probe.py moves each edge by a radius of 0.08 mm. A 2.84 mm slot path and a 3.16 mm tab path both finish at 3 mm. The two-cut fit moves 0.32 mm relative to the path gap. The stock-to-slot fit moves 0.16 mm. [Raw output](../evidence/v0.json)

## V1 · complete local calibration flow

Implemented persistent stock, material, machine, units, longitudinal fit log and dimensional provenance. Added a font-independent vector coupon, selected observation, matching cut pair and integrity/dimension checker. The test suite exercises archived state across separate commands, an inch/mm trial, empirical-only transfer, tampering, rejected input and movement of the actual centers. Fractional millimetre inputs exposed rounding of half-widths during readback (3.123457 mm stock). Increased SVG coordinate precision, left integer millimetre page semantics intact and repeated the regression.

Reviewed both rasterized outputs. The seven labeled notches are open along the top edge of one continuous coupon boundary. Each label sits below its notch. Blue paths and the scale are separated from the red outline. The pair has a rectangular receiving notch and a separate tongue on body handles. A first rendering showed the font's decimal point as a dash. Shortened the mark and regenerated both proofs. Inkscape 1.4 opened and exported the sample SVGs, and its PDF export of the coupon has a 306.142 × 116.22 pt page, equivalent to 108 × 41 mm. Headless Inkscape emitted GTK/Pango wrapper warnings with exit status 0. All labels are vector paths. No physical cut or fit measurement took place.

[Executed test results](../evidence/v1-tests.txt) · [Native application measurements](../evidence/inkscape.txt) · [End-to-end example](../evidence/demo-run.txt)

# P15 independent functional review

Reviewer P16. Tested frozen V1 19a36e74de8d9573dab3a8e1d4874bd30f150272 with its public CLI and Pillow decoding. The blind visual observations preceded code inspection.

I generated three constant 9 × 3 RGB frames (black, red, white) at 2, 3 and 10 seconds and constructed independent forward and reverse sweep recipes using the CLI. I calculated the expected green and blue samples after second 3 using linear-light interpolation followed by the sRGB transfer function. The red channel was 255 from second 3 onward. All 54 decoded RGBA pixels matched the analytic result. Both 16-bit time maps matched the expected 0–65535 ramp to within half a count, including their reversed endpoints.

Separately rendered each saved recipe twice to fresh directories. Each file matched byte-for-byte. Replacing the last source with a different valid PNG produced a digest error without leaving a partial destination. These tests exercise the public init/render interface with my own frames and expectations.

The key image currently formats absolute times with five significant digits. A sequence beginning around 100000000 seconds and spanning eight seconds can print indistinguishable tick labels. An elapsed-time axis plus a stated origin is a viable fix. V1 visual key pairing is covered in the blind note.

## Final recheck

On the revised public CLI I made an RGB-primary sequence at 100000000, 100000001 and 100000008 seconds, with nine output columns and a four-second shutter. For each column, I clipped the exposure to the available recording, split the window at real frame times, and integrated each piecewise-linear frame weight by the trapezoid rule. All nine reported exposure windows, centre times and contributor weights matched. All nine resulting RGB triples matched the independent sRGB encoding of those integrals. I opened the revised key image: it shows the recipe name, sweep angle, shutter, distinct 0/2/4/6/8-second elapsed ticks, positional samples, and the 100000000-second origin. This addresses both prior presentation findings.

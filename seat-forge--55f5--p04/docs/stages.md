# Stage log

## V0 · Can one changed report create a false welfare improvement?

The hand calculation predicts the exact IA block, profitable swap and different DA outcome on three students and two seats. An independent Cartesian enumeration yielded the single stable seating. The CLI fixture subsequently reproduced all assignments and Bao's original rank improvement from 3 to 2, while switching their top two under DA left them at rank 2. Reproduce with `python seatforge.py examples/crossing.json`. Three students and a single-seat bottleneck by themselves give no incidence estimate.

## V1 · Paired finite-market experiment

Implemented separate IA and DA assignment routines, fixed complete priorities, strict partial preference validation, identified blocking edges, true-rank metrics and exhaustive adjacent-deviation replay. The CLI accepts user JSON and gives assignments plus every profitable adjacent report. Wrote the protocol before measuring. SHA-256 of the frozen text is `dd391afec1504afcf670fa2a3f60958d8529f11bc7039c9144ed8d35f52b24fb`.

Run `python -m unittest discover -s tests -v`, `python study.py --out /tmp/seatforge-reproduction` and the three comparisons in the README. Seven tests passed on Python 3.12.14. Across 4,500 exhaustive and 120 seeded markets we observed zero DA stability exceptions or beneficial adjacent reports. The primary paired effect on Boston was +4.14 percentage points, below the protocol's +10 point threshold. The evidence includes all per-seed negative and zero effects, raw exhaustive outcomes, inputs and separate denominators. Restricting the report set to single adjacent swaps is the main methodological gap for the next research phase.

## V2 and V3

Independent review and its separate retest are pending at this V1 snapshot. The proposed V3 analytic frontier and proof are in `frontier-design.md`.

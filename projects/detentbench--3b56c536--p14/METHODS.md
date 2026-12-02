# Measurement conventions

## Two observers on one waveform

The source holds each A/B value until the next timestamp. The direct observer feeds every row to a four-state Gray-code decoder. The periodic observer consumes the last held value at each poll. An event exactly at the poll time takes effect first. Both observers start with the same known state at zero and zero signed displacement.

For a polling period T and phase p with 0 ≤ p < T, the periodic observer takes a reset snapshot at zero, then polls at positive times p + kT. For p > 0 the reset-to-first-poll interval lasts p. The final level is held until the first poll at or beyond the last source timestamp. A zero-duration trace has only the reset snapshot. The terminal hold permits comparison over the same movement at every period. A real shaft may continue moving beyond the supplied capture.

The positive sequence is 00 → 01 → 11 → 10 → 00, using A as the high bit. The opposite ring direction subtracts one signed edge. Repeated states contribute zero. Opposite corners differ in both bits and contribute zero with a diagonal flag. The next transition uses the newly observed state. Exchanging the A and B wires reverses the sign. Under the default resolution four edges comprise one detent. Two-edge encoders are modeled using the same ring with two edges per detent.

Signed whole detents use truncation toward zero, leaving any signed remainder in edges. This is a display of net rotation since reset. It is not a firmware callback detector with a particular stable detent position. A knob moving one edge forward and one edge backward returns to zero without a full detent.

## Recipe and contact model

Each signed recipe segment supplies a constant number of detents or electrical edges. Edges occur one spacing apart even across direction reversals. A stationary recipe of zero yields an initial level only. Recipes start at 00. At each nominal instant the shaft advances by one recipe edge and the contact changes. With bounce delay b > 0 the contact returns to its old level after b µs and settles at its new level after 2b µs. Both bounce events retain the prescribed shaft position. The bound 2b < edge spacing prevents a contact pattern from overlapping the following nominal transition.

Controlled examples are deterministic. The comparisons use identical inputs, initial levels, sign convention, terminal hold, and transition rule. The only sampling variables are period and phase. The independent test oracle encodes explicit directed pairs, tabulates sampled levels from prefixes, and derives ticks by membership in the periodic grid. Every four-row waveform at times 0, 2, 5 and 9 µs is tested.

## Worked bounce and capture cases

At a 70 µs period and 10 µs phase, the supplied bounced return finishes at its true −4 edges. At 220 µs, two contact changes since the preceding sample have left the observed position at +1 and the nominal movement at +2. The final total alone hides this transient. At a 115 µs period with the same phase the final reading is −2, and the sampler reports three diagonals. [Raw bounce trajectory](evidence/bounce_samples.csv) · [Bounce report](evidence/bounce.txt)

The hand-authored diagonal fixture goes from 00 to 11 at 35 µs. Even a 5 µs poll has one diagonal. Both observers discard it. Agreement between observers cannot recover its direction. [Capture report](evidence/capture_report.json)

## Scope and reproduction

This is an integer-time single-knob behavioral simulator. It omits analog thresholds, variable contact dwell distributions, measured switch physics, debounce algorithms, clock jitter, and hardware-specific interrupt routines. An electrical cycle is four transitions, which may correspond to one or two mechanical detents. A supplied recording may itself drop full cycles invisibly. Absolute physical travel, direction of a diagonal, an exact count of missed physical transitions, and real-time hardware limits cannot be inferred from its endpoint states alone.

The analyzer stores source rows in memory and streams sample CSV rows. Each sweep visits every event and every scheduled poll once per period. Reserve output space proportional to the number of requested polls, especially for long recordings.

```sh
python3 -B evidence/v0_probe.py
python3 -B detentbench.py synth
python3 -B detentbench.py synth --moves=+1,-2 --edge-us 100 --bounce-us 15 --phase-us 10 --periods 25,70,115
python3 -B detentbench.py capture examples/capture_diagonal.csv --periods 5,50 --json
python3 -B verify.py
```

## A single pending change interrupt

Outside a supplied blackout, a change to either input immediately triggers one read of both pins. During the blackout a shared one-bit latch records that at least one change occurred. The handler reads the latest level exactly once on resume if the latch fired. With ties, masking begins before the event at START and the event at RESUME is applied before service. Equal-level input rows do not fire the latch. The initial row gives reset levels. Disjoint windows can extend past the final sample, where the last electrical level is held. The event-driven reader shares the direction table with periodic polling but observes a different sequence. Real interrupt controllers may have multiple pending bits, debounce filters, or an edge FIFO; measure the target before interpreting this model as firmware timing.

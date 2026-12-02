# Detentbench

Replay the two logic channels of a rotary encoder and locate the first poll at which its decoded position diverges. A keyboard firmware maker can paste a logic-analyzer export into a short CSV, compare polling periods, and take the precise interval back to a firmware trace.

## Run

Use Python 3.10 or newer. Verified with CPython 3.12.14 on Linux. Everything runs offline using the standard library.

```sh
python3 detentbench.py synth
python3 detentbench.py capture examples/partial_reversal.csv --periods 10,20,40
python3 detentbench.py synth --moves=+1,-2 --edge-us 100 --bounce-us 15 --phase-us 10 --periods 25,70,115 --json
python3 detentbench.py synth --moves=-3 --units edges --resolution 2 --periods 100
python3 -B verify.py
```

The default recipe turns three detents forward and one back, using four electrical transitions per detent. Its sixteen edges are 100 µs apart. Compare these measured final positions with the prescribed net position of +8 edges.

| Poll period | Observed signed edges | Whole detents | Sampled diagonals | First position discrepancy |
| --- | ---: | ---: | ---: | --- |
| 100 µs | +8 | +2 | 0 | none |
| 200 µs | 0 | 0 | 8 | At 200 µs the previous and current samples are 00 and 11 |
| 300 µs | −4 | −1 | 0 | At 300 µs the sampler reads 10 and decodes one reverse step |
| 400 µs | 0 | 0 | 0 | At 400 µs both samples read 00, spanning four forward transitions |

At 400 µs the measured count stays at zero through the entire turn. The first error already occurs on the first detent. At 300 µs the measured direction actually reverses. Check the [full per-sample trajectory](evidence/reversal_samples.csv) and [console report](evidence/reversal.txt).

## Replay your capture

Provide one row per synchronized A/B snapshot. Record the two initial levels at 0 µs. Use nonnegative integer timestamps, strictly increasing, and logic levels 0 or 1. Rows at the same timestamp must be resolved by the acquisition process into one simultaneous A/B snapshot. The absolute clock may be shifted to make a known initial reading occur at zero. Repeated levels at distinct times are valid. An initial snapshot alone represents a zero-duration recording.

```csv
time_us,A,B
0,1,0
20,0,0
35,1,1
60,1,0
```

```sh
python3 detentbench.py capture examples/capture_diagonal.csv --periods 5,50
python3 detentbench.py synth --trace-out turn.csv --periods 400 --samples-out polls.csv
python3 detentbench.py capture turn.csv --periods 400 --json
```

Output paths must be new. `--trace-out` stores the generated contact levels. `--samples-out` writes one trajectory row per poll for every requested period. Replaying the exported trace reproduces the sampled and direct-reference counts. The exported CSV carries no independent physical truth. Run `python3 detentbench.py synth --help` or `python3 detentbench.py capture --help` for options.

## Read the evidence

- **Reference** accumulates signed transitions over every input row. For a capture this defines a comparison to the supplied recording. Its own diagonals and anything lost before acquisition limit inference about the shaft.
- **Truth** is the signed position prescribed by a synthesis recipe. In capture mode the JSON uses `null` and the trajectory CSV leaves the truth column empty.
- **Observed** accumulates the same decoder's signed transitions over polls. Whole detents and signed residual edges partition net position under the chosen resolution. For example, −3 edges at two edges per detent is −1 detent with −1 edge remaining.
- **Ref-gap** and **truth-gap** are signed position differences in edges, each calculated as comparator minus observed. Positive and negative misses can cancel. A final zero gap can coexist with an earlier discrepancy.
- **Diagonal** means both bits changed between two observations. The decoder discards the increment and re-anchors at the current state. A diagonal can occur in the supplied source, in the polled stream, or both.
- **Collapsed interval** means at least two source changes occurred between polls. Inspect its source-change count and endpoints. A collapse can hide a complete cycle, a reversal, or a harmless bounce. The count refers only to transitions in the input.
- **First witnesses** retain the first interval for each condition. `previous_us` and `time_us` bound the interval open on the left, closed on the right. A truth gap can be temporary while a contact is bouncing.

A probe attached to two stationary-looking pins cannot distinguish an idle shaft from an unseen complete turn. The synthetic ground truth and richer captures make this ambiguity observable in controlled examples.

## Models, examples and verification

[Methods and limits](METHODS.md) defines reset, phase, endpoint, bounce, and resolution conventions. Original examples include the [clean reversal](examples/three_forward_one_back.csv), [bounced return](examples/chattering_return.csv), [partial displacement](examples/partial_reversal.csv), and [capture with one ambiguous transition](examples/capture_diagonal.csv). All are generated or hand-authored fixtures. None was recorded on physical hardware.

[Iteration record](ITERATIONS.md) connects the direct probe and runnable tool to the raw outcomes. The verifier checks 256 four-snapshot waveforms across seven schedules against a separately constructed transition table, compares every default sample to the original probe, replays synthesized files, exercises malformed input, and reproduces the committed output.

## Why this case matters

- QMK exposes resolution and direction configuration and documents a default position adjustment for 4× encoders that skip pulses on reversal. Detentbench lets a maker change edges per detent and inspect a reversal at sample resolution. Firmware default-position filtering lies outside the model. [QMK encoder configuration](https://docs.qmk.fm/features/encoders)
- PJRC documents four-count quadrature decoding and how delayed interrupt service can miss a change and affect following counts. Our 300 µs example exhibits the resulting direction ambiguity in periodic sampling. The reported timing is specific to this input and decoder. [PJRC Encoder library](https://www.pjrc.com/teensy/td_libs_Encoder.html)
- Wokwi documents which KY-040 pin goes low first in each direction, and recommends a CLK interrupt when loop polling becomes infrequent. Detentbench lets a maker replay one original waveform at several periods, with exact first-loss intervals and CSV trajectories. [Wokwi KY-040 reference](https://docs.wokwi.com/parts/wokwi-ky-040)

Code, examples, and generated evidence are original to this project and distributed under the [MIT license](LICENSE). The linked manufacturer and firmware documentation is attributed to its respective maintainers. No upstream code or media is bundled.

## Delayed interrupt service

Run `python3 -B detentbench.py synth --moves 2 --periods 100 --blackout 100:500` to compare polling with a change interrupt that latches a single pending read during the five affected edges. Both readers use the same generated transitions. Add another disjoint `--blackout START:RESUME` to model several periods during which the handler cannot run. On captured input the electrical reference still applies and physical truth remains unknown. [Comparison](evidence/blackout.json) · [Boundary rules](METHODS.md)

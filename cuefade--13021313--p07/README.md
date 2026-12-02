# 灯光走谱 · Cuefade

When an actor opens the cabin door halfway through a pier blackout, which lamps should still be fading? Cuefade compiles a patched rehearsal score into sampled DMX levels, a printable calling sheet and a per-channel record of the last move. It runs offline in Python 3.9+ using the standard library. Output represents single-universe, 8-bit lighting levels on a simulated clock. Verification used software only.

## Run the ferry rehearsal

From this directory, use a fresh destination for each compile.

```sh
python3 cuefade.py compile examples/last-ferry.json rehearsal
python3 cuefade.py replay rehearsal/frames.csv 627
python3 -m unittest discover -s tests -v
```

In the example the first horn interrupts the pier fade at 375 ms. The pier has reached exactly 765/8 before its new fade to zero begins. The boat rim continues its original fade to 192. At 627 ms replay reports the most recent emitted sample at 500 ms, with levels 72, 96 and 32. The called door snap at 625 ms first appears on the 750 ms frame. Inspect [the calling sheet](evidence/v1/ferry/calls.txt), [the exported DMX](evidence/v1/ferry/frames.csv) and [the ownership trace](evidence/v1/ferry/trace.csv).

## Write a score

Copy [last-ferry.json](examples/last-ferry.json). Set a show title, duration and positive sampling step in integer milliseconds. Map each channel name to a unique address 1–512 and an initial DMX level 0–255. A scene maps selected channel names to their target levels. Scene and channel names use Latin letters, numbers, periods, hyphens or underscores, starting with a letter or number.

List each GO in strictly increasing time order. Give it a unique text ID, script trigger in `call`, scene, `at_ms` and `fade_ms`. Fades must fit within the show duration. A fade begins at the previous instruction's exact continuous value. Zero fade snaps at the cue timestamp. Omitted channels keep their own running instructions. Explicitly writing the same target issues a fresh instruction. Address order determines exported column order.

The sampler starts at zero, includes the exact show endpoint once, and rounds half up only at emission. Trace rows record the exact value immediately before the instruction, resulting target, owner and nominal completion. A later cue may interrupt that completion. The short label `@patch` denotes an initial value. The compiler writes all three files together to a new directory. Replay reads just the exported CSV. It reports the last available sample at or before the requested integer millisecond.

## Production notes

Read [design, workflow and references](METHOD.md) and [the stage log](STAGES.md). The scope is a single linear cue stack with predetermined rehearsal GO times. Physical dimmer response, operator reaction time, HTP mixing and console import are outside the verified model.

The frame header begins with `time_ms`, followed by columns such as `U1.001 pier.wash`. Addresses must be three ASCII digits, in increasing order within 001–512. Channel names follow the patch naming rules. Each name and each address appears once. The first data row starts at zero and subsequent timestamps increase strictly.

## Run three kinds of change on one GO

In [Departure](examples/departure.json) the gangway dims in two seconds, the sign snaps on after one second and the sky color waits three seconds before a four-second fade. Put overrides in the cue's optional `timing` object. Each key must name a channel moved by that scene. Provide both `delay_ms` and `fade_ms`. A new instruction takes ownership at GO, holds the exact incoming value through its delay, then moves. A subsequent instruction can replace a waiting move. Omitted channels keep their previous owner. The discrete calling sheet and trace include the owner's planned motion start alongside its completion.

```sh
python3 cuefade.py compile examples/departure.json departure-run
python3 cuefade.py replay departure-run/frames.csv 5000
python3 -B evidence/v3/compare.py
```

The 5000-ms frame reads gangway 0, sky blue 120 and sign 200. [Calling sheet](evidence/v3/departure/calls.txt) · [Timed levels](evidence/v3/departure/frames.csv) · [Discrete cue comparison](evidence/v3/comparison.txt)

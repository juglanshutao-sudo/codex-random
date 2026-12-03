# 第二个换机点 · Second Cue

Keep a three-reel screening continuous from the projection booth. Thread the standby machine, watch the upper-right corner of the actual film, start its motor on the first dot and throw picture and sound on the second. A missed join can interrupt a spoken sentence, expose blank leader or cut away its last word.

```sh
python3 -m http.server 8000
```

Open [the projection booth](http://localhost:8000/) from this project directory. Choose a programme, optionally turn **Sound on**, set the leader and select **Begin screening**. M starts the incoming motor and C commands the shutter. Pause and frame step allow unhurried practice. A finished screening can be replayed from either join or inspected one audience tick at a time. It saves locally when browser storage is available. **Booth notes & replay files** imports, restores and exports action records.

| Programme | Original picture and dialogue | First / second machine pickup loss | Pass |
|---|---|---|---|
| The Last Ferry | A keeper signals the last launch across the harbour. | 8 / 12 frames | 80 |
| The Night Post | A letter leaves on the night train. | 12 / 6 frames | 85 |
| Under Glass | Two gardeners hear rain on the conservatory roof. | 6 / 14 frames | 90 |

## Why the two marks matter

At 24 ticks per second the incoming motor first advances one frame every two ticks before it advances one per tick. On the ferry’s first join the cue arrives 80 ticks before the end. A 72-frame leader covers the 80 ticks minus the 8 frames lost on pickup. Alternatively, thread 66 frames and start 6 ticks later. Both schedules can put frame zero in the gate at tick 196. A second four-frame mark warns of the coupled shutter’s mechanical latency. The outgoing machine continues to project until the shutter crosses.

The head on screen supplies both the picture and the corresponding 500 mono PCM samples. The full audience trace records tick, reel, local gate position, mark and picture validity. Blank leader and tail produce silence. Missing pictures are unique unshown source frames, repeats are excess exposures, and lost dialogue counts missing frames covered by the authored dialogue span. The score starts at 100 and deducts twice the missing frames, blank ticks, repeated ticks, twice the lost dialogue frames and ten per safety throw. Scores bottom out at zero. Passing also requires both manual throws. If a reel overruns by 24 frames with no throw pending, the booth makes a safety change and the show continues to its actual end.

## Inspect a run or author one

```sh
node tools/trace.js examples/ferry-late.json > audience-trace.json
python3 tools/render_audio.py examples/ferry-late.json audience.wav
python3 -B verify.py
```

Copy either JSON in [examples](examples/) and edit its actions. Use a film ID of ferry, mail or glass. Ticks count from zero. Each command executes before the audience sample at that tick. Supported commands are leader (integer value 36–96 before motor start), motor and throw. The incoming machine is automatically threaded with 72 frames at the next join unless changed. In the replay, ordered commands use the current incoming machine. An invalid record reports the error and retains the open screening. Compare the [clean seam](examples/clean-join.wav) and the [same seam thrown six ticks late](examples/late-join.wav). Both begin on tick 169 and run for 54 ticks.

## Versions and evidence

**V0.** First test whether leader, start and shutter timing can cause distinct observable outcomes. The independent ten-frame model uses four half-speed pickup ticks, two leader frames and an instantaneous shutter. An ideal 6/10 start/cut shows both sequences. A cut at 8 blanks two ticks and removes two outgoing frames. A cut at 12 blanks two ticks and removes two incoming frames. A motor start at 8 with a cut at 10 blanks two ticks without discarding picture. The core probe and raw rows are preserved. This stage omitted sound, additional reels and the browser. [Probe](proof/v0/probe.py) · [Raw rows](proof/v0/raw.json)

**V1.** Complete three 3-reel programmes, independent transport clocks, coupled shutter delay, original visual/audio content, live controls, pause, stepping, records and report. A manual ferry pass switches at ticks 196 and 380. The first join outputs I:195 then II:0. The second outputs II:183 then III:0. A throw six ticks late first produces I:196–201 as six blank ticks and then II:6. The six removed source frames carry part of the first sentence. Transport comparisons at 7, 30 and 60 paint updates/second produced identical 472-row sequences. Each programme has a verified perfect outcome and an unattended loss. [Transport results](proof/v1/transport.json) · [Actual browser actions](proof/v1/ui.json)

Run `python3 -B tools/browser_check.py --capture /tmp/second-cue-captures` with Python Playwright and Chromium installed to reproduce the keyboard win, mobile touch/pause, record download, reload/restore, invalid import and a no-input loss. It starts a temporary loopback server. The UI screenshots were captured at 1280 × 850 and 390 × 844 (full page). Visual self-check found a hard ring in the halo and crowded mobile key labels, which were adjusted before recapture. [Desktop](proof/v1/desktop.png) · [Narrow](proof/v1/narrow.png) · [Live join](proof/v1/active.png) · [Report](proof/v1/report.png)

The projection model abstracts a compressed, calibrated booth. Browser event delivery can defer real input; deterministic scoring uses the times delivered, and pause/step is available. Scenery uses illustrated shot plates and camera movement. The sound generator uses synthetic performers. No human usability or physical timing study has been conducted. The design comparison, historical references, remaining gaps and licensing details are included. [Four design directions](docs/design.md) · [Sources, samples and dependencies](docs/sources.md)

## Rehearse one changeover

Open [the two-tick-late show](examples/ferry-shifted.json) with **Open JSON**. At the first join, outgoing reel I showed F195 and two blank tail ticks. Incoming reel II starts at F0. Choose **Rehearse join 1**, keep the 72-frame leader and set motor lead to 80 and throw lead to 6. Select **Run trial**. The full score rises from 98 to 100. **Hear & watch trial** plays the recorded gate sequence starting a second before the cut. **Return to original** discards the take. **Keep trial as full show** saves all three reels, and **Export this run** writes a normal action file. [Resulting action file](examples/ferry-rehearsed.json) · [Original seam audio](examples/shifted-join.wav) · [Corrected seam audio](examples/clean-join.wav)

Lead is measured in audience ticks before the actual outgoing end. Each revised run retains the other join’s gate positions, dropped pictures, blank exposures, dialogue losses and manual/safety status. Its absolute tick can move when the first reel change moves the second reel’s transport clock. A candidate that cannot preserve the other join returns a timing error. Changing a field clears the previous take so the saved record always reflects the settings that were tested.

**V2.** Independent review of frozen V1 found the same incoming F0 label on ferry records with all motor and throw actions shifted by 0, 1 and 2 ticks. The scores differed. The revised report identifies the last outgoing and first incoming picture, blank tail/leader ticks, missing frames and dialogue loss on each side. The three reviewed variants now show 0, 1 and 2 outgoing tail blanks; each enters on F0. Throwing six ticks early drops six outgoing frames and exposes six incoming leader ticks. Throwing late drops six incoming frames and exposes six outgoing tail ticks. An unattended first join exposes 24 outgoing tail ticks and 80 incoming leader ticks. Counts are taken from the audience trace. [V2 counterexample outputs](proof/v2/diagnostics.json) · [Report](proof/v3/report-desktop.png)

**V3.** WUWM’s booth team tests and tunes an individual changeover. The rehearsal desk implements that repeatable experiment with the original cut retained for comparison. In the shifted ferry sample, fixing the first join moves the second shutter from tick 382 to 380 and preserves its picture and sound continuity. All six individual joins across three programmes were repaired, serialized and replayed. Desktop and 390 px touch-layout checks also exercised invalid timing recovery, accepting and discarding a take, sound audition, exporting and reloading the full record, and preserving a distinct safety takeover. These are instrumented operations. Real viewers’ perceptions of repaired joins remain unmeasured. [Six repairs](proof/v3/practice.json) · [Browser records](proof/v3/practice-ui.json) · [Desktop](proof/v3/practice-desktop.png) · [Narrow](proof/v3/practice-narrow.png)

```sh
node tools/check_joins.js
node tools/check_practice.js
python3 -B tools/practice_browser.py --capture /tmp/second-cue-rehearsal
python3 -B verify.py
```

[独立初审、修正记录与冻结版本复验](REVIEW.md)

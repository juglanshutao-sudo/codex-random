# Iterations

## V0 · whole-phrase search

Enumerated every complete path through a three-chord exercise to test the design hypothesis recorded in design.md. Ran `python spike.py`. Both methods returned 18 on 12 paths through layers of 2, 3 and 2 voicings. [Raw output](../evidence/v0.txt). This validates the objective on that fixture. It does not evaluate stylistic preference.

## V1 · from a score to a listening exercise

Added text parsing, complete chord coverage, specified inversions, per-pair transition costs, optimal-continuation alternatives and the type-1 MIDI writer. Ran the README workflow and reopened the generated MIDI with a separate byte-level reader. Each voice had eight note pairs starting at 0, 480, 720, 1440, 1920, 2400, 2880 and 3360 ticks. Tempo 714286 µs/quarter. The demo workbook sums to 94. [Reader output](../evidence/midi-readback.txt) · [Tests](../evidence/v1-tests.txt). Alternatives are described but this version can only render the lowest-cost one. Independent review pending.

## V3 · hear an alternative and its downstream consequences

V1 printed a comparison but a learner could hear only the lowest-cost route. Added `--alternate EVENT RANK` and WAV rendering from a reopened MIDI. An audition retains the earlier phrase, commits the selected voicing, then recomputes the rest of the route using the exact suffix costs. WAVs use original additive synthesis and short envelopes. Render-time limit is ten minutes.

Generated the two outputs with the README commands. The first bass goes C3–E2–F2–F2; the alternative goes C3–E3–F3–F3. All other voices and event times match. Both WAVs have 102857 frames and identical first events. During the next event the measured 82.4 Hz amplitude changes from 4846 to 53 PCM units. Five unit tests passed. Independently reopened both MIDI files with the Java MIDI system, which decoded five tracks and 4320 ticks in both. Commands and raw results:

```sh
python -m unittest -v
python verify_ab.py
java evidence/MidiInspect.java examples/arc/arrangement.mid examples/second-bass/arrangement.mid
```

[Tests](../evidence/v3-tests.txt) · [PCM measurements](../evidence/wave-readback.txt) · [Java decoding](../evidence/java-readback.txt). Audio measurements confirm content and timing. Listener preference has not been measured. V2 findings are managed by the independent review lane.

## V2 · 独立审查结案

完整记录见 [独立审查](independent-review/README.md)。本项目受审源码提交为 `39676b8525a95add84ea56b17d8dea4ed75ed1c2`。各份评审列有自己实际检查的版本、附加输入、观察与问题处理。

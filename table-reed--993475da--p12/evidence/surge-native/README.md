# Surge XT native reader check

The released Surge XT 1.3.4 reader and the pinned Nightly reader both delivered the Estuary export to `Wavetable::BuildWT` as **17 frames of 1024 samples**, with flags 0 and `AppendSilence=false`. All 17,408 Float32 values matched the source PCM24 samples divided by 8,388,608, in the same order. The JSON records each reader's return value, diagnostics, BuildWT arguments, and hashes of both the complete WAV and the captured audio. [Recorded results](result.json)

| Input | BuildWT calls | Frames × samples | Sample flag | AppendSilence |
| --- | ---: | --- | --- | --- |
| Original Estuary PCM24 with 17 cues | 0 | Rejected at format check | — | — |
| Float32 with the same 17 cues | 0 | Rejected at frame-size check | — | — |
| Estuary Float32 with 17 cues and `srge` | 1 | 17 × 1024 | Clear | False |
| The same Float32 with both markers removed | 1 | 17 × 1024 | Set | True |
| Single-frame export with `srge` | 1 | 1 × 64 | Clear | False |
| Same single-frame export with its original lone cue reinserted | 1 | 4 × 16 | Set | True |
| Maximum geometry supported by Table Reed | 1 | 256 × 4096 | Clear | False |

The unmarked Estuary control happens to produce the same numeric dimensions as the export. The sample flag and silence-padding request distinguish that one-shot path. With 17 regular cues, the reader computes the correct period but its `loopData` test requires `smpl`, `clm `, or `srge`. Without one of those markers, the frame-size check rejects the file before calling BuildWT. With just one cue, the reader gives the cue-derived length of −1 priority over `srge`. The single-frame export therefore omits that cue. Both pinned implementations show these branches. [Release source](https://github.com/surge-synthesizer/surge/blob/f7b97c682ade0b87da85ca5968b63d5c7c98e68d/src/common/WAVFileSupport.cpp#L354-L464) · [Nightly source](https://github.com/surge-synthesizer/surge/blob/5bc43b6a4abaa4d132c71df3b7ea89b80777a14b/src/common/WAVFileSupport.cpp#L438-L548)

## Reproduce from the Table Reed project directory

Use the project's Python dependencies and a C++17 compiler. This command fetches the pinned source files from GitHub, compiles both readers and runs every row above. A failed source checksum, dispatch result or byte comparison exits with an error.

```sh
python -m pip install -r requirements.txt
python evidence/surge-native/verify.py
```

To retain the four verified source files for offline replay and save a fresh JSON report, choose a cache and output path. Replay the same command with the populated cache. Set `CXX` to a C++17 compiler executable to override `c++`.

```sh
python evidence/surge-native/verify.py --cache ./surge-source-cache --output ./native-replay.json
```

The runner compiles each **complete upstream** `src/common/WAVFileSupport.cpp` unchanged, using its matching upstream `src/common/dsp/Wavetable.h`. Full Git commit IDs and SHA-256 checksums appear in the runner and results. The small local storage header supplies a filesystem adapter, mutex and error sink. The capture program calls the actual reader with the frame-size override at its upstream default of −1 and copies the exact buffer passed to BuildWT. This measurement ends at that call. Oscillator playback and host audio require a separate host run. [Capture program](capture.cpp) · [Runner](verify.py)

Each run invokes the public `export-surge` command on the checked-in Estuary bank. It makes the Float32 controls by changing only the specified metadata. It also builds a one-frame bank and a maximum-size bank through the public CLI. Every one of the latter's 256 frames differs, and the comparison covers all 1,048,576 samples including the final frame. Input WAVs, build directories, binaries and captured buffers are temporary.

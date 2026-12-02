# Range Reel

Resolve the bytes a local HLS VOD needs, cut out a troublesome media sequence, and hand a teammate a playable offline package with a source-verifiable ledger. Range Reel runs on Python 3.10+ and a POSIX filesystem. It uses the Python standard library. FFmpeg is optional for decoding the included demo and running the two independent playback tests.

## Try the package

Run these commands from this directory. The demo contains a three-second, 128 × 72 H.264 calibration clip generated with FFmpeg. Its three eight-frame fragments share one 27,912-byte MP4. The playlist starts at sequence 70, uses implicit offsets for 71 and 72, and declares a discontinuity before 72.

```sh
python3 range_reel.py plan demo/rundown.m3u8 --sequence 72
python3 range_reel.py extract demo/rundown.m3u8 incident --sequence 72
python3 range_reel.py verify demo/rundown.m3u8 incident --sequence 72
ffplay -autoexit incident/index.m3u8
```

| Sequence 72 requires | Start | Exclusive stop | Bytes |
| --- | ---: | ---: | ---: |
| Initialization section | 0 | 826 | 826 |
| Closing fragment | 18,644 | 27,912 | 9,268 |

The resulting package contains the last second of the video, with discontinuity sequence 6. It uses 10,094 source bytes, leaving the intervening 17,818 bytes out of the package. The packaged example is ready to inspect. [Incident playlist](evidence/incident-72/index.m3u8) · [Byte ranges and hashes](evidence/incident-72/plan.json)

Omit `--sequence` to process the full rendition. Supply `--sequence 71:72` to select both endpoints of that absolute media-sequence interval. Out-of-range, reversed, and open-ended intervals produce an error. The destination of `extract` must be new and its parent must exist. Diagnostics go to stderr and failures return status 2.

## Reading the plan

Each segment records its media sequence, discontinuity sequence, decimal duration, title, resource, half-open byte interval, and active map ID. A map applies until another declaration replaces it. For a segment with an omitted offset, the previous segment must use a byte range on the same resource. Returning to a resource used several segments earlier gives no implicit offset. Selecting a window resolves its dependencies against the entire original playlist.

The `physical` list groups spans by local resource and merges overlapping and adjacent intervals. A repeated span can occur several times in playback while appearing once in physical coverage. A whole-file reference uses `start: 0` and `stop: null`. Its byte count and the overall `unique_bytes` stay unknown during planning, which needs only the playlist. Extraction measures each output file from the local bytes.

The `extract` command streams slices in bounded chunks and emits an ordinary media playlist with a file per media sequence. It reuses identical initialization sections. `verify` re-derives the playback playlist and the ledger, including expected filenames, from the original input. It hashes each source span and its packaged file. This catches a swapped fragment even if someone updates its stored checksum. Verification covers the files referenced by the package and requires the original media to be available and stable.

## Supported input

Use a finished, clear, UTF-8 media playlist with `#EXTM3U`, `EXTINF`, `EXT-X-TARGETDURATION`, and `EXT-X-ENDLIST`. The supported tags include version, VOD type, media and discontinuity sequences, discontinuity, independent segments, map, byte range, and `KEY:METHOD=NONE`. Whole-file maps and explicit map offsets are supported. Byte-range maps require a quoted explicit offset. The parser reports other HLS tags so metadata outside this profile can be identified before packaging. Examples outside the profile include master playlists, encrypted media, timed metadata, partial segments, variable substitution, and sparse gap tags.

Place the media alongside the playlist or in its subdirectories. Relative URIs can use percent-encoded filenames. Remote, query-bearing, fragment-bearing and escaping paths are outside the offline profile. Extraction checks actual file size before writing, rejects resources resolving outside the playlist directory, and stages files before publishing the output directory. A malformed media bitstream can have correct byte addressing. Decoder tests separately establish playback for the fixture.

## Evidence and replay

```sh
python3 evidence/v0.py
python3 -m unittest discover -s tests -v
python3 range_reel.py verify demo/rundown.m3u8 evidence/reconstructed
python3 range_reel.py verify demo/rundown.m3u8 evidence/incident-72 --sequence 72
sha256sum -c evidence/v3.sha256
```

The 20 test methods include an adapted RFC playlist, a deterministic 150-case interval oracle, map replacement, implicit offsets after URI changes, whole-file coverage, bounds failures, path confinement, publication cleanup, ledger tampering, and FFmpeg frame comparisons for both exports. The decoder tests skip explicitly if FFmpeg is absent. The fixture generation command and actual development checks are recorded with the stage results. [Development and validation](evidence/STAGES.md) · [Public need and references](evidence/RESEARCH.md) · [Test transcript](evidence/v3-tests.txt)

Project `20261201-c79237b0b4-P08`, category C. Project owner `/root/p08`. Source, fixture, tests and stage evidence live under `range-reel--c792--p08/`. The project and its original synthetic fixture are available under the [MIT license](LICENSE).

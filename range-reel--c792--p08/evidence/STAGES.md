# Development and validation

Acceptance required a readable byte plan, correct map and discontinuity inheritance, exact binary slices, and a reconstructed fixture that decodes to the original frames. Development ran under Python 3.12.14 and FFmpeg 7.1.5. Each stage has a SHA-256 manifest. The two source patches record the implementation and test changes between V1, V2 and V3, allowing earlier source versions to be reconstructed in a disposable copy.

| Stage | Goal and change | Observed check | Remaining issue at that stage |
| --- | --- | --- | --- |
| V0 | Determine whether omitted offsets recover real fragment boundaries. Extract lengths and explicit starts from a three-fragment FFmpeg HLS encoding. Independently walk the ISO box headers. | All three inferred starts matched FFmpeg. Each segment contained sidx, moof and mdat, and ended exactly at a box boundary. [Probe](v0.py) · [Output](v0.txt) · [Hashes](v0.sha256) | Probe covered a single source and sequential offsets. |
| V1 | Resolve whole and ranged resources, active maps, discontinuities and physical coverage. Export independent slices, a playlist and a SHA-256 ledger. | Fifteen test methods passed, including exact concatenated binary reconstruction, independent frame decoding, changed-resource rejection, and 150 deterministic union comparisons. [Test run](v1-tests.txt) · [Output package](reconstructed/index.m3u8) · [Hashes](v1.sha256) | Independent review identified lost INDEPENDENT-SEGMENTS metadata. The baseline probe records the actual declaration before and after export. [Before](v1-review-probe.txt) |
| V2 | Retain the independent-segment declaration in the parsed model and normalized export. Regression test exercises the ordinary extraction path. | Sixteen test methods passed and the repeated review probe showed the declaration survived. [After](v2-review-probe.txt) · [Tests](v2-tests.txt) · [Hashes](v2.sha256) | Full-rendition export required packaging all media when a report concerned only one sequence. Checking a receipt alone could miss an altered slice and altered ledger. |
| V3 | Resolve inherited addressing before selecting an absolute sequence window. Emit only required ranges. Verify materialized bytes, regenerated manifest and ledger independently against source spans. | Twenty test methods passed. Sequence 72 used two disjoint intervals and decoded to exactly the final eight of 24 source frames. A changed media file with an updated ledger checksum failed source comparison. The batch lead confirmed the revised independent review passed. [Checks](v3-tests.txt) · [Sequence 72](incident-72/plan.json) · [Hashes](v3.sha256) | Scope remains clear, local completed playlists. Verification requires stable source assets. A range-correct package may still contain a preexisting codec or timestamp problem. |

Independent reviewer `/root` exercised the normal extraction flow, compared decoded source and repacked video, and checked rejection of an implicit offset after a URI change. The reviewer reported matching decoded-frame hash `6bbe7b4233fb390a325d57443acfa05c7884121e1b07772a34c5372d679c9322` in the initial review. The reviewer requested that the output preserve a declared INDEPENDENT-SEGMENTS header because consumers rely on it. Owner `/root/p08` captured the before/after probe, retained the declaration and added the regression test. The batch lead recorded the independent revised review separately.

## Reproducing the original fixture

Run the following in an empty directory to create a reference encoding. The checked-in fixture and its exact hashes allow tests to run with no encoder installed. Different encoder builds may generate different bytes and offsets.

```sh
ffmpeg -hide_banner -loglevel error -f lavfi -i testsrc2=size=128x72:rate=8 -t 3 \
  -threads 1 -c:v libx264 -pix_fmt yuv420p -g 8 -sc_threshold 0 -f hls \
  -hls_time 1 -hls_playlist_type vod -hls_segment_type fmp4 -hls_flags single_file \
  -hls_segment_filename reel.mp4 encoder.m3u8
```

The demo rundown keeps its encoder's media asset, ranges, durations and initialization map. It supplies descriptive segment titles, begins at media sequence 70 and discontinuity sequence 5, omits the second and third offsets, and introduces a discontinuity at sequence 72. The encoded media is an original synthetic calibration signal. Both the whole rendition and selected window are independently checked by decoding to frame data.

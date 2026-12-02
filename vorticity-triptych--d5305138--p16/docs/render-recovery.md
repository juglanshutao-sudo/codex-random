# Durable film rendering and the observed interruption

The initial uninterrupted rawvideo → MP4 command lost its execution session. Polling its former ID returned `Unknown process id` even in the original owner context. The progress log had reached 1008/1728, but only frame 576 had a durable complete checkpoint. The buffered CSV's final complete line was frame 999. Actual ffprobe returned exit 1 with `moov atom not found`. Therefore the partial file was never described as a playable film or a completed result. The exact cause of session termination is unavailable.

The evidence in `evidence/recovery/interruption.json`, the interrupted log and the partial trace records these facts. The incomplete 3.4 MB MP4 was moved to ignored scratch output; it is not a final deliverable. The original 576-frame checkpoint is preserved at `outputs/recovery/frame-0576-original.npz`.

## Implemented repair

The encoder now produces six complete 12-second video segments. Every segment closes FFmpeg, counts its actually decoded frames, atomically writes its numerical checkpoint, and writes a completion record last. A file without its final matching record is treated as incomplete and regenerated. Reusing a segment checks its movie hash, checkpoint state hash and the continuity of the state chain. A supplied recovery state must match the exact score/configuration and the recomputed or cached prefix.

The lost prefix is regenerated from frame 0. At frame 576, its state is required to equal the preserved original checkpoint byte-for-byte at the array/state-hash level. The 576–864 segment then starts by actually reopening the preserved original checkpoint. This ensures recovery is not merely a reseeding claim. Later segments continue from their newly saved boundary states.

At the end, FFmpeg's concat demuxer joins the complete matching H.264 segments with stream copy. It does not invent frames, add pauses, change the score or reduce duration. Final verification independently counts 1728 frames, checks 24 fps and 72 seconds, decodes the entire movie, and extracts the encoded frames used by the contact sheet.

## Bounded execution

```bash
python3 -m tidal render --segment-budget 2 \
  --recover-state outputs/recovery/frame-0576-original.npz
```

Repeat the same command until all segments close. A partial command returns `status: render_pending` and the true completed-frame count, not a success claim for the movie. Omitting `--segment-budget` requests the full pipeline in one process, still with durable boundaries. Existing completed output is recognized only when the final movie checksum matches its report.

This recovery fixes a concrete reliability failure discovered during V1 production. It is not relabelled as an independent V2 review or an aesthetic V3 improvement.

## Observed completion

The repeated budgeted commands completed all six 288-frame segments. `render-report.json` records `regenerated_prefix_matches_recovery: true`; the original frame-576 state hash is `4ff9743830b1038cfc7ec7a2301c15d9b661c076d3b7e975877af8743a424830`. The third segment's recorded origin is the preserved original checkpoint, not a fresh seed. The final state hash is `f5bce1b284ba8c7ac5bc20aa6eb461af55d45c2352528825f52216a28e65a1c4`.

Final ffprobe counted 1728 decoded frames at 24 fps and 72.000000 seconds. A complete `ffmpeg -xerror` decode returned 0 with empty stderr. The encoded movie is 7,760,914 bytes; SHA-256 `6c126cb2f92ca1ccaeb7901be7c90956fc5b01406a742df5517f8f19fe4a3358`. Owner image inspection covered the extracted contact sheet, the first/last and middle encoded frames and the three print files; no playback is claimed.

After final verification, six duplicate segment MP4s (7,764,717 bytes total) were removed. Their JSON/CSV/log evidence, all six numerical checkpoints, the original recovery state and the complete final movie remain. `evidence/artifact-retention.json` records the removed filenames and their hashes. Re-running the same command recognizes the checksum-matching complete movie; an independent rebuild into a new directory regenerates its segments. The damaged original MP4 remains explicitly excluded in `outputs/scratch/`; it is never presented as a final artifact.

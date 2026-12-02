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

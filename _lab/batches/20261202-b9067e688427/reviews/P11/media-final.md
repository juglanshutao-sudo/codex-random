# P11 independent final media review · PASS

Reviewer /root/review_media, 2026-12-03. Batch 20261202-b9067e688427. Frozen revision `da45d9591c53372666e3eb1a98d60f69aa96b177`. Earlier review at `5ef6c035c8fa55420c6756aa299359a8d7a8d233`. Both baseline issues closed.

**P11-M1, handoff.** I sampled new frames directly from the final MP4, which has SHA-256 `c9d8f2a99befa075c8e48d3ae3c64a7cc131a0d0b85842109e2d9268ce2bb4f0`. The tag approaches a rail with three open hooks on bare glass. The worker raises the loop, lowers it onto the left hook, opens their fingers and withdraws. The tag stays on that hook as the horizon brightens. The two empty J shapes make the rack immediately recognizable. The dark granular outlines remain visible. The evidence image shows, in reading order, independently selected frames 378, 400, 417, 433, 461 and 511. Numerical checks on the full film put the two empty stems 175 and 160 luminance units below their adjacent glass. All 12,000 tag particles stay fixed from seating through dawn. [Decoded final frames](evidence/final-decoded.jpg)

**P11-M2, the linen rhythm.** The final brush runs 22.70–23.20 s. The latch enters at 23.16 s. I reran the verification on the final AAC stream, subtracting a same-seed cloth-muted mix. The recovered brush correlated 0.9966 with the source just before the latch, then 0.9921 during the overlap. It ends 40 ms after latch onset, within a single 18 fps frame. Residual RMS after release was 0.0029. The subsequent quiet interval measured 0.0076 RMS and the first bird window 0.0196. Audio checks use decoded waveforms. This environment has no audible output for subjective listening.

**Reproduction and conservation.** I played all 30 seconds at normal speed with SDL dummy outputs and inspected the decoded frames. A full source-to-MP4 rebuild was byte-identical to the delivered movie. The full 540-frame audit matched the delivered audit byte for byte. There were 128,500 particle centers throughout, 131,583.477 total deposited mass to three decimals and a maximum 19.836 px per-frame displacement. The baseline witness grain 18,308 still moves from the bed fold to the key tooth, diagonal stair and final horizon. Six sampled source/codec frames had mean channel error 2.168–3.011 on a 255-level scale. The changed seed changed the sampled frame, and all four invalid-input tests returned the expected error. [Independently regenerated audit](evidence/final-grains.json)

Commands executed from the frozen P11 directory, or a byte-for-byte scratch copy for the handoff script that writes its own plate. `$review` denotes the P11 review directory and `$scratch` the temporary work directory.

```sh
ffprobe -v error -show_entries stream=index,codec_name,width,height,channels,sample_rate,nb_frames,r_frame_rate,duration -of csv=p=0 film/room-seven.mp4
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ffplay -autoexit -sync video -nostats -loglevel error film/room-seven.mp4
ffmpeg -v error -i film/room-seven.mp4 -vf "select='eq(n,378)+eq(n,400)+eq(n,417)+eq(n,433)+eq(n,461)+eq(n,511)',scale=510:287,tile=2x3" -frames:v 1 "$review/evidence/final-decoded.jpg"
python evidence/verify.py
python evidence/handoff.py
python render.py audit --out "$review/evidence/final-grains.json"
cmp evidence/grains.json "$review/evidence/final-grains.json"
python render.py movie --out "$scratch/room-seven.mp4"
cmp film/room-seven.mp4 "$scratch/room-seven.mp4"
```

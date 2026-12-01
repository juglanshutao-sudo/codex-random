# P14 · final recheck by the originating independent reviewer

Reviewer /root/p03. Rechecked immutable commit **539b5b32db84318ae4fe6e90efcaf42916681f10** on 2026-12-01, from a fresh git archive. Linux, CPython 3.12.14, NumPy 2.3.5, SciPy 1.17.0. Reused the original V1 counterexample WAVs with their original digests and arguments. **Both original defects closed; final scoped recheck passes.**

| Executed CLI check | Independent observation |
| --- | --- |
| Same 512-frame period-64 sine as V1; start 64:64, end 288:320, fade 32 | Chooses [64,288), 192 frames. The complete reopened mono PCM exactly equals the original tone starting at frame 96. All-sample RMSE is 0 LSB and last 32-frame RMS is 16970.542. Output digest b597c448479d8ed01b4c150162978cbef25206a7724752a265a826600936f04d matches the V1 hand-selected perfect alternative. |
| Original two PCM32 waveforms, alternating ±3 LSB around DC 0 and 1073741824; start 32:32, end 160:160, floor −190 dBFS | Both export [32,160), with 128 frames matching their source slice; independently decoded standard deviations are both 3.0 LSB. |
| Reopened original stereo inputs at 8/16/24/32 bits, fades 0 and 16 | Eight exports reopened in Python wave, channel order, rate, frame count and every PCM byte matched a separate integer/Fraction blend. Corresponding (dry, faded) frame counts are (256,256), (248,248), (230,214), (230,214). |
| Public flute cut, documented windows, fade 64; audition with eight cycles | [3843,8054), 4147 frames, loop SHA-256 6ae99e70fd4431bb55678d08b4d3f84036a5cf1370fb962df9cbbdb8437f5c44. Eight-cycle WAV has 33176 frames, SHA-256 ff902480b41c349f309e60f05132827ebfb6632dc635fc8e15b30f3e59a8feb6. Independent Python wave readback verified every sample is exactly the one-cycle signal repeated eight times. |
| Recomputed flute overlap diagnostics | stdlib statistics.correlation on the two 64-frame source overlaps gave 0.9956598835672361. Computing rendered mean square and the per-frame linearly interpolated source powers gave RMS ratio 0.9991460671025588. Both agree with the emitted JSON within 1e-12. |

Fresh full suite: 11/11 passed. Compared new loop WAV, ledger, eight-cycle WAV and audition diagnostics with the four committed files byte for byte. FFprobe identified pcm_s16le, mono, 22500 Hz and duration_ts 33176. The waveform and published diagnostic checks measure repeat fidelity. Listening preference was outside this check.

Reproduction from the project directory uses the two fixture generators in the original P14 review and these command lines; use separate, new output paths:

~~~sh
python3 -B wavecue.py cut sine.wav --start 64:64 --end 288:320 --fade 32 -o tone-loop
python3 -B wavecue.py cut dc0.wav --start 32:32 --end 160:160 --floor-db -190 -o dc0-loop
python3 -B wavecue.py cut dc1073741824.wav --start 32:32 --end 160:160 --floor-db -190 -o dc-bias-loop
python3 -B wavecue.py cut examples/flute-g6.wav --start 3800:4050 --end 7850:8100 --fade 64 -o flute-loop
python3 -B wavecue.py audition examples/flute-g6.wav flute-loop --cycles 8 -o audition.wav
python3 -B -m unittest -v
~~~

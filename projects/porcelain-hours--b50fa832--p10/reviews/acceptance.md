# Independent V1 acceptance review · Porcelain Hours

**V1 requires changes.** The complete performance renders and replays correctly. An input/output alias can erase the edited score. The discovery proposal's distribution and listening criteria also remain open.

Review task `/root/r_media`, project `20261201-b50fa832-P10`, 2026-12-01 18:52–18:57 UTC. Inspected snapshot `c45fc68c1b258ce35e9cbfa94066a5def71b4a4d`, project directory `projects/porcelain-hours--b50fa832--p10`. Ran from a private copy in `/tmp/rmedia_v1/P10`. Linux 6.18.64, Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0 and FFmpeg/FFplay 7.1.5.

| Acceptance item | Independent result |
|---|---|
| Master replay from event score; deterministic seed | Pass. `sh verify.sh /tmp/rmedia_v1/audio-captures` exited 0. Five tests passed. The score and seed 811 both produced 11,712,000 stereo frames of 48 kHz PCM24. Both raw PCM hashes were `1515453940331b149e1df4dc1e7e33df0811d8e3634f0763b1542bd4a844f8aa`. |
| Contrasting middle, recurrence and alternate editions | Structural and signal checks pass. The 811 score contains 35, 159 and 26 events in successive movements, with RMS −25.873, −19.423 and −26.037 dBFS. It places six bowls in the middle and restricts the final 38 seconds to Cobalt. Both opening and closing material preserve the scored motive, with its fifth pitch present only in the final solo. Seeds 73 and 2601 produced different PCM and middle-section one-second envelopes differing by 1.7653 and 1.8653 dB from the selected edition. All masters measured −1.8 dBTP. |
| Finished audio, software playback, relationship to score | Pass. Opened the supplied Opus in FFplay using its SDL disk audio driver. All 11,712,000 played stereo frames matched FFmpeg's independent decode after 2,048 leading silent frames. Decoded PCM16 SHA-256 `bf7ebe75e4978bc276725873315eb4a43e363bcf15424b3eb514ca96b3af3965`. I also decoded the score-rendered WAV and shipped Opus via FFmpeg to 12 kHz stereo float and correlated each movement's flattened channel samples. Correlations were 0.99973, 0.99945 and 0.99976. Shipped Opus SHA-256 `e96a0f6ac779aaa27506499b23cb7a378b404f72d77404e54cd6e297677e1bb9`. This was a software playback run. |
| Independent edited performance and natural ending | Pass for synthesis. The two-event score below, rendered as a Cobalt solo at 24 kHz, produced 6,155,712 stereo PCM24 frames, 256.488 s in total. Its late strike rings past the normal ending. |
| Protecting a source score during rendering | **Fail, high data-loss impact.** The same-file check compares resolved path strings. Different hard links to the same inode bypass it. |
| Publishing the selected lossless edition | **Open.** The discovery record requests distributing the selected WAV. The release contains a 3.2 MiB Opus, score and renderer. I reproduced the lossless master, but a listener currently needs the rendering environment to obtain it. Attach the verified master or a losslessly compressed, identified distribution with direct access to the promised WAV. |
| Five-listener blind return recognition | **Unverified.** Discovery sets ≥3 of 5 listeners identifying the motive's return. The README explicitly records no participants. Playback transport, structural recurrence and meter checks do not measure that outcome. Report real blinded observations, or explicitly carry the perceptual criterion as incomplete. |

## Reproduce score loss

I ran these commands in a disposable directory under the project copy.

```sh
cat > own-score.csv <<'CSV'
sec,bowl,midi,strength,touch,phrase
1.25,Lip,81,0.8,edge,custom high answer
241.5,Cobalt,43,0.6,held,extension
CSV
ln own-score.csv output-alias.wav
sha256sum own-score.csv
python porcelain.py render output-alias.wav --score own-score.csv --rate 24000 --solo Cobalt
sha256sum own-score.csv
```

Observed exit 0 with `256.488 s, 24000 Hz, PCM24 stereo`. The source changed from SHA-256 `ff9c650ad7cbd91cd756e8afd2ca2c896c9fa7a8cafa0356e032327abf9c3964` to `5b28d9f4ce164217b3b85dca8c2ced10a60f482656fd20982d855156931887c6` and now starts with RIFF/WAVE bytes. Use identity-aware output handling or stage a new file and safely publish it. A regression check should confirm a failed aliased render leaves the score byte-identical.

The verification entry point is `verify.sh`. The per-section comparison can be reproduced for each audio file with `ffmpeg -v error -i FILE -f f32le -ar 12000 -ac 2 -`, then `numpy.corrcoef` on aligned time slices 0–72, 72–168 and 168–244 s. The complete local verification output is `/tmp/rmedia_v1/music.log`.

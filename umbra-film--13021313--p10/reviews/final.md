# P10 final independent viewing

Reviewed commit `8faa1205bc9fbaed8fab0b3080eae2b69346a8c6`. Read-only Git diff confirmed that the MP4 and both supplied comparison sheets matched this commit. I viewed these assets before consulting any final production notes, then inspected an uncaptioned frame-per-second sequence sampled from the actual MP4.

**Verdict: pass both V1 visual findings.** The spring close-up now places the bird's feet on a raised stone. Over the next frames it leaves the stone, rises above the canopy and settles on the right-hand side before the summer shot. The umbrellas match across the shot change. The five successive poses in the flight sheet resolve the apparent jump I saw in V1.

The sparse budding branches in spring and heavy, irregular leafy crowns in summer remain distinct in the small grayscale comparison. They are visible in the actual MP4, where autumn's warmer bank and the bare winter trees carry the next changes of season. The autumn departure and winter return still read as a single action across the year.

**Playback and sound evidence.** The 25.2-second 800×450 H.264 picture and 44.1 kHz AAC track played from start to end using ffplay with virtual video/audio sinks (exit 0). Full ffmpeg decode of both streams also exited 0. I viewed extracted frames and the whole-track spectrogram; the winter hold has sparser activity before the closing transients. This environment exposes decoded images and signal plots to me and supplies no direct auditory perception, so the verdict covers visual continuity, seasonal readability and audio decoding. It does not rate the subjective listening mix.

Reproduce from the project directory with `ffplay -autoexit film/under-one-red-roof.mp4` and `ffmpeg -v error -xerror -i film/under-one-red-roof.mp4 -map 0:v -map 0:a -f null -`.

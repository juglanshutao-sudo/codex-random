# Actual C visual inspection

Before reading renderer/controller implementation I opened the committed radial.png. The poll trace visibly rises above the 50-mm observe baseline before converging, for all three controllers. Axes are distance in mm and time in s; a final improvement does not imply monotonic error.

After successfully producing a new --mp4 CLI replay, ffprobe reports H.264, 700×400, 20 frames at 20 fps and 1 second. FFmpeg decoded the entire file without error. I opened replay-contact.png containing actual decoded frames 0, 6, 13 and 19. Their on-frame physical times are 0.050, 0.350, 0.700 and 1.000 s. The arm departs from its straight posture, folds, and its endpoint approaches the held radial target. The solid executed trail retains the off-axis excursion while the dashed target is held at y=0. Equal physical axes produce a shallow plotting region and substantial white space; this is visible, and small target details are easier to inspect in the numeric trace. These are selected static frames from an actual new video, not continuous real-time playback.

Probe/decode/extraction commands, exit codes, frame indices and video SHA256 are preserved in video-decode.json.

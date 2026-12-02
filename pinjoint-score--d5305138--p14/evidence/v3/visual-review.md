# Author visual observation — actual rendered media

Date: 2026-12-02. This is an author observation, not independent approval.

Files actually opened with `view_image`:

- `outputs/v3/performance/contact-sheet.png`: eight samples show the initial planted stance, crossing step with a travelling greeting, a later lifted foot, settled arrival, then the offering/bow and return. Entire puppet and feet stay within the stage composition. Body panels remain rigid; occlusion at the crossing legs is visible and expected for this planar cutout.
- `evidence/v3/performance-decoded.png`: extracted from the delivered MP4 at approximately 5.83 score seconds. The rotated torso, pinned feet, shirt buttons, joint pins, header and bottom cue are legible; no clipped hand, title collision or stray guide is visible.
- `evidence/v3/overreach-decoded.png`: extracted from the diagnostic MP4 at score time 2.00 seconds. The red target is beyond the fully extended right arm; the line and `right_arm: 1.3860` label make the unresolved goal explicit. Other feet and hand diagnostic labels remain at their actual chain endpoints.
- `evidence/v3/performance-gif-decoded.png`: Pillow-decoded middle GIF frame at score time 4.50 seconds, re-opened after the final 1.1.0 rebuild. Shared palette retains the intended cream paper, blue limbs and warm shirt. Text is legible at 800×576. Fine paper grain is simplified by the GIF palette, as expected.

The full MP4 streams were decoded with FFmpeg, and all GIF frame durations were read separately from these visual samples. Those results are in `results.json`; this note does not claim that viewing still images alone verifies continuous playback. No browser capture was made or claimed.

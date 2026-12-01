# Independent review and author revisions

Reviewer `/root/review_p12` independently tested the V1 snapshot `1777b8d`. Browser playback worked, but the isolated 2.40-second pluck left the phrase's 4.02-second waveform in view. The reviewer also noted that the mobile add button wrapped. An additional review observation found that valid file values could disagree with the displayed sliders or trip native step validation, such as pitch 196.001 Hz and coupling 0.2201.

| Stage | Changes | Author verification |
| --- | --- | --- |
| V2 | Playback identifies the active waveform and duration. Stop and natural completion restore the current phrase. Numeric fields and sliders preserve valid JSON precision, and the compact add button stays on one line. | [Scope mismatch before](evidence/v2-red.txt), [precision mismatch before](evidence/v2-precision-red.txt), [Chromium after](evidence/browser.txt). A high-precision example reopens with matching native fields and identical JSON values. |
| V3 | A disconnected replay matches the last plucked string, holding its excitation, frequency and gains fixed. A labeled time axis gives the two audition traces the same scale. | Both Chromium viewports measured channel B peak 0.2862 during coupled A playback and exact zero during disconnected replay. The phrase WAV was byte-identical before and during the replay. [Coupled screenshot](evidence/coupled.png) · [Disconnected screenshot](evidence/disconnected.png). |

Independent verification of V2 and V3 is pending.

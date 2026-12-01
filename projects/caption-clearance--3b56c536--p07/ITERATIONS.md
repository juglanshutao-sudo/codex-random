# Caption Clearance iteration record

| Stage | Goal and change | Test and result | Remaining boundary |
| --- | --- | --- | --- |
| V0 | Check whether percentage line settings on a real native text track match simple frame coordinates. Generated a uniform VP8 plate and loaded three real cues in Chromium. | `python tools/probe_native.py evidence/v0` at 640×360. Upper and lower start at y=29 and y=281. Three lower lines reached y=343. [Raw rectangles and screenshots](evidence/v0/measurements.json). | Pixel width follows the text. Full WebVTT size is a conservative envelope. |
| V1 | Build and export the placement path, preserve authored cues, emit interval diagnostics and check real collision outcomes. | `python -B tests/check.py` checks the 0–10 s bands, switching, simultaneous speakers, locks, text bytes, input failure, CLI exports and 60 deterministic exhaustive objective comparisons. `python -B tools/render_studio.py evidence/studio` verifies five Chromium samples, including simultaneous speakers and a full-frame obstruction. [Native results](evidence/studio/measurements.json). | The predicted width overflags a measured margin case. Inspecting correspondence among positions, conflicting marks and times still requires reading the numerical report. |


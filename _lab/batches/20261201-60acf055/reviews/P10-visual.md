# P10 · Slit Orchestra · independent folio review

## Blind image inspection

I opened the three supplied PNGs at their native resolution before consulting the project files. Each landscape page names and numbers its movement. The large reel intervals are consecutive, 00–12, 12–24 and 24–36 seconds. The first dynamics trace depicts repeatedly grouped short attacks. The second depicts four long envelopes. The third shows early closely spaced events followed by separated longer ones. These patterns give a listener a way to recognize and locate each movement.

Every sheet pairs three reel timestamps with labeled enlargements and a 0–32 ms ruler. For example, at 16.695 s “Glass echo” has a scalloped thick upper band and fine lower teeth, and at 34.380 s “Departure” has pointed upper teeth and a nearly flat lower edge. At 10.665 s “Latch” has square upper teeth and fine lower teeth. Each footer identifies the exact source PNG, the 12 one-second lanes, scan direction, three-row aperture and transmitting white. The folio communicates that these pictured marks come from a specific playable image. The source filename is small, so the printed page is most legible at full size. The dynamics caption and descriptive sentence have conspicuously uneven letter spacing at this resolution. The larger titles, timestamps and source identification remain readable.

| Directly inspected image | SHA-256 |
| --- | --- |
| `folio-1.png` | `3b06779a951ceeef6e0847126b0737fc5c22f2f590aeba8591f6f93973aa69a5` |
| `folio-2.png` | `8b2c8996dbb5d8ccfc975b37da46eae4d4e7cbfc55df2b79c38016694dbbd63b` |
| `folio-3.png` | `4e097c0c8d5761df90fe18f165ad7fe766e6cc74fb9561c5f376e9fcd65f26b8` |

## Blind runtime screenshots

The listening room’s desktop and mobile layouts put a labeled 32 ms black-and-white enlargement alongside or above the movement list, durations, play button, numerical elapsed/total display and seek bar. The initial enlargement is explicitly identified as a featured cut at 0.120 s while playback is at 0.00 s. The expanded edit view at 1.200 s has an unmistakably different striped plate, reports the applied 1.200–1.700 s interval and exposes separate active-PNG and edited-WAV saves. It also shows that the permanent master WAV download and the edited WAV save serve different purposes. The collapsed mobile view keeps the splice bench discoverable below playback. These frames support locating the principal actions. The transport’s paused state, audible result and exported contents need a live probe.

| Directly inspected image | SHA-256 |
| --- | --- |
| `room-desktop.png` | `fea18f1f5f1fdb91d33c5cc7eac61975860e9ffd8887c73bbad92b3a3e95c269` |
| `room-mobile.png` | `fdd7faeadc799b1748bde348c8edc67d2b746cadd1a7a5257428bfa95e2e7156` |
| `room-edit.png` | `237fa3a3207b28fc89c64f35724434e35c529e4a37952a4c453aa7c88ac92fb3` |

## V1 optical decoding, playback and editing

Reviewer `/root/visual_review`. Frozen commit `3654bded0d896dd759ba908b4430bcb09736faad`. Goals included recovering the master from the actual plates, locating the ink shown in the browser, hearing the reel through a real media transport, and checking the effect of a cross-boundary edit on both exports. The six frozen PNG evidence hashes match the blind images. The printed folio contains three A3 landscape pages, 1190.55 × 841.89 pt.

My independent NumPy/SciPy calculation unpacked the PNG’s 12 lanes, averaged each row, used nearest-edge 3- and 401-row filters, applied the specified gain and quantized to PCM. It reproduced all 288,000 released samples with maximum absolute difference 0. The three movements’ peak PCM values were 15,979, 19,119 and 16,985. After selecting each movement in Chromium, I captured its 256 × 96 canvas pixels and matched each pixel to its source PNG. The three featured cuts begin at source rows 960, 10039 and 3960, within one sample of their printed times. Browser playback advanced into movement III and stopped when I clicked Pause. A separate full FFplay run found the full 576,000 PCM bytes intact in the ALSA output stream.

Using the splice bench at 23.800 s, I replaced the end of movement II with 250 Hz teeth. The UI clipped the operation at 24.000 s. The exported plate preserved every pixel outside its final 1,600 rows and those rows contained the expected 16-white/16-black cycle. A fresh independent decode of the exported plate plus the other original movements matched all exported WAV samples exactly. Changed PCM was confined to sample indices 190199–192200, within the filter support. Restore disabled the edited-WAV export and reported restoration of all three movements. The project’s independent validation also passed its reference signals, widening and mute checks.

```sh
cd /workspace/review60/V1-P10
python /tmp/review-60-visual-P10/sound_probe.py "$PWD"
python -B verify.py
python -B check_playback.py
pdfinfo release/folio.pdf
sha256sum evidence/*.png
```

**Disposition** — accepted for these visual, playback and export criteria. P10-VIS-01 is a minor editorial observation about uneven small folio lettering at screen resolution. Chromium loaded the byte content of the packaged standalone HTML because managed policy blocks file URLs. The audio check captured decoded output digitally. Physical loudspeaker listening, observer recognition rates and printing were outside this exercise.

## Final V3 retest

**Accepted at `607f393885e2a8d02904eb2755660563cadad8b8`. P10-VIS-01 closed.** I reopened all three folio sheets. The descriptive lines and dynamics captions now have regular word and letter spacing. I could read “Peak deviation from 50% exposure per 10 ms” in all three images and extract it from each corresponding PDF page. The PDF SHA-256 is `f29afd9a347df3798bdc1409624eeb30d14f5ddc6c0d6f779b99246e7ebd9ee3`. The desktop and mobile edit views show equal black/white teeth changing to constant gray at the selected cut boundary. They identify the master/edit auditions and give the save/open session controls distinct labels. The earlier independent master, browser crop, 23.800 s boundary and optical export comparisons passed again on V3.

I built a new three-cut session with a first-movement erase and two overlapping final-movement strokes. Its cursor was at 35.700 s. The Python replay and opened browser session produced the same complete WAV, SHA-256 `02c69cf94ea1a8798885ced5d62513fc60c88034b5cb41256366f4bd1f05a897`. A changed source digest, an impossible third stroke, and truncated JSON were each rejected while preserving the browser’s existing WAV byte for byte. The CLI also rejected the first two without creating an output folder. Saving returned exactly the original recipe. A fresh browser page reopened it to the same WAV. I selected the final-movement comb and auditioned master and edit separately. Both transports advanced and stopped at 36.000 s over the 35.600–36.000 s range. The supplied four-cut case also passed, with all three restored PNGs matching Python pixel for pixel. Its browser and Python edited audio differed by zero PCM counts. Verification used digital output and transport playback.

```sh
cd /workspace/review60/V3-P10
python -B /tmp/review-60-visual-P10/sound_probe.py "$PWD"
python -B /tmp/review-60-visual-P10/session_final.py "$PWD"
python -B check_room.py /tmp/review-60-visual-P10/v3room
sha256sum release/folio.pdf evidence/{folio-*,room-edit,room-session-mobile}.png
```

| Final inspected PNG | SHA-256 |
| --- | --- |
| `folio-1.png` | `4cc4a2f233129aed4f9ffc6da1ae4adfe3aa7e66fb56b3e31fae4de36a95c675` |
| `folio-2.png` | `12294dcec9f205ffb9bc81ac4ac77c2b0e94ad8d21494452f1e7a1fbb743dfc7` |
| `folio-3.png` | `ae2cc9a89db6ff63980c37ecde8b2290591f35cea9e6fe11796f3f75fd4fb7a5` |
| `room-edit.png` | `019dad4a5ad4f0ef427d724aef6d276ebd7ca9b061ef13c642068097b00e2c1d` |
| `room-session-mobile.png` | `42912e2de6aa140639483c41902fa11656ed865791f532408f65fc31d85ba952` |

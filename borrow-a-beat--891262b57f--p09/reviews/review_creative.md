# P09 · 把一拍借给我

Target: Redistribute a common pulse between two performers and retrieve separate practice parts.

Project: `borrow-a-beat--891262b57f--p09` at `fd01978db729b5bf969861e84380e2e2e5dbf56b`.

Independent reviewer: `/root/review_creative`. I did not participate in implementation. Environment: Debian Linux, headless Chromium 156.0.8078.79, Python 3.12 with Playwright, local HTTP. The screenshots were reviewed before opening the code, design rationale or test results. The review copy was assembled by comparing every file with its pinned Git blob ID using `git ls-tree -rz <commit> -- <project>` and recomputing the Git blob SHA-1.

## Blind review of supplied screenshots

Desktop and mobile both communicate the task immediately. A prominent instruction links a click on a sounding beat to handing it to the other performer. The interweaving tracks, filled circle, outlined diamond and rest mark continue through the score and its legend. The performer, passage range and BPM sit next to audition. Four sections, score editing and the rehearsal download are visible. On mobile the two-by-two arrangement preserves beat boundaries. The small 1/e/&/a labels and isolated undo/redo controls take more effort to read. The crossing illustration appears informational and is visually distinct from the pressable score.

## Independent operation and output

I read the UI handlers in `studio.js` and the score, audio clock and pack writer in `score.js`. From the review workspace I ran `python run09.py`. In Chromium I transferred the first attack from A to B, introduced a previously silent sixteenth across all four bars, changed to palm, set 173 BPM and started the full B-only rehearsal. The clock reached `递出 · 第 1 拍` after the four count-in beats. I saved JSON, changed a note, reloaded, imported the saved file and reloaded again. Both restores returned the expected owner. A file with four all-rest bars produced `载入失败。请选用排练包里的 composition.json；当前谱面已保留。` without changing the score.

I opened the shipped ZIP and the new browser download with Python's independent ZIP and WAV readers. I independently derived event frames from bar, slot and tempo, decoded all 64 symbols on each HTML part, and compared both mono PCM streams sample-for-sample with the respective stereo channels. Both archives had seven entries and valid CRCs. The count-ins matched in both voices.

```text
borrow-a-beat.zip bpm 113 frames 234159 onsets 36 stereo exact, 4-bar printed cells exact, cue frames exact
duet.zip bpm 173 frames 152948 onsets 40 stereo exact, 4-bar printed cells exact, cue frames exact
mobile {'width': 360, 'scroll': 360}
browser errors: []
```

At 173 BPM a 90 ms rim naturally rings into the next 86.7 ms subdivision. The initial test incorrectly required complete silence in the other stream from the next onset. I corrected the independent energy window to 6–11 ms after the onset, beyond that decay, and reran all checks. The shipped `node tests/audio.js` independently executed as a supplementary check, recording zero unequal samples across all 16 listed cases.

In a separate Chromium page for each downloaded part, printing produced one A4 page per performer (594.96 × 841.92 pt). At a 360 px viewport the first beat button measured 35.875 × 45 px.

## Scope and verdict

**Pass for digital score editing, reversible transfer, audition, project round-trip and downloadable rehearsal materials.** On the illustration all attack markers ride the warm-colored strand across its crossings. The grid's shape and performer legend give a clearer account of ownership. Physical duet coordination and timbre audibility in a room require listeners. The exports were decoded digitally in a muted headless Chromium environment.

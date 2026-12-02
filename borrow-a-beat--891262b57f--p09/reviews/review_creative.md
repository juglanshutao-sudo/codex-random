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

## V3 blind visual recheck

The mobile score now gives each beat its own row. Diamonds ride the light thread and circles ride the orange one. The new four-round exercise explains demonstration, quiet following, substitution and comparison; the current round is also printed in words during the exercise.

## Independent release-candidate decision · 2026-12-01

Pinned and actually operated `a34fa312abd21229daaba0559dbf862e4724a48f`. Original comparison revision: `fd01978db729b5bf969861e84380e2e2e5dbf56b`. Environment: Debian Linux, Chromium 156.0.8078.79 and Python 3.12. Both project snapshots were independently checked against their Git blob IDs before serving them on loopback.

I revisited the exact earlier revision. At 360 px the first hit button was 35.875 × 45 px and there was no relay control. The updated button measured 65.25 × 44 px. The previously misleading cover diamonds now visibly follow the light strand.

For a new counterexample I imported a 150 BPM bar with A only on the first sixteenth and B only on the last, selected B as the performer, and waited for the third round to appear during live playback. The instruction said “第 4 拍 a（第 16 格）”. I downloaded the rehearsal ZIP through the UI. Python's independent WAV reader found 176,400 stereo frames at 22,050 Hz. The B-channel peaks, by round, were **13,162, 3,290, 0, 13,162**. Each sample of the partner channel matched the demonstration throughout every round. All target samples agreed with gains 1, 0.25, 0 and 1 to within one integer count. The first B attack in each round was at sample **68,355, 103,635, 138,915, 174,195**, equal to the independently calculated final subdivision. Four count-in entries preceded the eight musical cues. The project's 32 relay cases also passed, including 45 and 200 BPM, a dense bar, a final-subdivision entry and an entirely resting part.

**Signed decision — pass.** The new practice recording implements the demonstrated, quieter, absent and restored target voice while preserving the accompanying performer. This is digital signal and interface verification. No physical performer study was conducted. Independent reviewer: `/root/review_creative`, 2026-12-01.

### Reproduction from the integrated project directory

The same portable reviewer probe runs from either snapshot. Set `CHROMIUM` if Chromium is outside PATH. Python dependencies: `playwright numpy`. In the following commands, the current directory is this project in a full repository clone that includes the final review, and Node is available for its supplementary checks.

```sh
probe="$PWD/reviews/creative_probe.py"
project_dir="$(basename "$PWD")"
repo_dir="$(git rev-parse --show-toplevel)"
old_tree="$(mktemp -d)"
new_tree="$(mktemp -d)"
git -C "$repo_dir" archive "fd01978db729b5bf969861e84380e2e2e5dbf56b:$project_dir" | tar -x -C "$old_tree"
git -C "$repo_dir" archive "a34fa312abd21229daaba0559dbf862e4724a48f:$project_dir" | tar -x -C "$new_tree"
(cd "$old_tree" && python "$probe" --baseline)
(cd "$new_tree" && python "$probe")
cd "$new_tree"
node tests/relay.js
```

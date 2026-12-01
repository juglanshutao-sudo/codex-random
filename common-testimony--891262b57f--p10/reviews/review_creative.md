# P10 · 同页异供

Target: Build two voices from one manuscript and inspect their shared words on screen and on printable masks.

Project: `common-testimony--891262b57f--p10` at `fd01978db729b5bf969861e84380e2e2e5dbf56b`.

Independent reviewer: `/root/review_creative`. I did not participate in implementation. Environment: Debian Linux, headless Chromium 156.0.8078.79, Python 3.12 with Playwright, local HTTP. The screenshots were reviewed before opening the code, design rationale or test results. The review copy was assembled by comparing every file with its pinned Git blob ID using `git ls-tree -rz <commit> -- <project>` and recomputing the Git blob SHA-1.

## Blind review of supplied screenshots

The two selection tabs and overlay-reading tab are visible immediately. Each numbered word has a clear selected state using fill and a tick. The live text beside the source demonstrates how removal creates a different testimony. On mobile the source and voice sit in reading order and the second author's blue fill is distinct from the first author's rust. The six-column mobile grid keeps more of the source visible but wraps three-character cells, narrowing targets. “保留 12 / 30 格” explains progress. Save, reopen, export and print are visible. The screenshots show author views only, so the actual overlay and its legend need hands-on inspection.

## Independent operation and output

I read the token/index model (`core.js`), the source and role workflow (`app.js`) and physical mask layout (`plates.js`). I ran `python run10.py` in the review workspace. I imported the delivered example JSON and exported the transcript. It matched the bundled TXT byte-for-byte. I then typed two new lines containing repeated 我 and 来, selected words out of order in both voices and opened the overlay. The live texts were `['我见', '我答应来见', '我再次见你']` (shared, A, B). The saved JSON held sorted indices `[[0,1,5,6],[0,4,6,7]]`. The text export listed shared positions `1、7` and both complete voices. I cleared A, refreshed, restored the JSON and tried an out-of-range ninth position in the eight-cell source. The reject message included 越界 and the four restored A marks persisted.

I clicked Print, invoked Chromium's PDF generation, inspected each SVG window at page coordinates and used Poppler on the new and shipped PDF. The two masks overlap precisely over the independently expected positions (1 and 7). Coordinates below are the top-left corners in mm:

```text
A [(18,71.5), (48,71.5), (48,86.5), (78,86.5)]
B [(18,71.5), (18,86.5), (78,86.5), (108,86.5)]
plates.pdf     Pages: 3    Page size: 594.96 x 841.92 pts (A4)
sample-a4.pdf  Pages: 3    Page size: 594.96 x 841.92 pts (A4)
mobile {'width': 360, 'scroll': 360}
browser errors: []
```

Supplementary `node tests/core.cjs` also passed its repeated words, 60-cell boundary and nine invalid records.

At a 360 px viewport the first word cell measured 49.83 × 79.70 px. Several source tokens wrap on the narrow sample while numeric labels and checkmarks remain visible.

## Scope and verdict

**Pass for two independent selections, source-order overlay, portable manuscript, transcript and aligned digital print.** Six words per narrow row split longer words across visual lines, which makes fast rereading harder. The role views are explicit, but both participants share one browser document and can switch into each other's view. Physical mask cutting, actual printer registration and two-person interpretation were outside the test.

## V3 blind visual recheck

Mobile now places the current reading directly above a roomier three-column token grid. The remote writing disclosure separates ordinary manuscript actions from exchange. The preview identifies which voice is affected, distinguishing local and incoming texts and giving both position lists and an explicit keep/merge choice.

## Independent release-candidate decision · 2026-12-01

Pinned and actually operated `a34fa312abd21229daaba0559dbf862e4724a48f`. Original comparison revision: `fd01978db729b5bf969861e84380e2e2e5dbf56b`. Environment: Debian Linux, Chromium 156.0.8078.79 and Python 3.12. Both project snapshots were independently checked against their Git blob IDs before serving them on loopback.

On the original revision, a 360 px token measured 49.83 × 79.70 px and the independent role-exchange control was absent. The new cell measured 102 × 45.41 px. I ran two isolated Chromium contexts with separate storage, opened the same exported blank source in each, selected A positions 1/10/15 and B positions 5/10/15, exported the envelopes and exchanged files both ways.

A same-side envelope returned “这是当前角色的稿件”, a changed mother title returned “作品标题或角色立场不同”, and duplicate word positions returned “选词位置重复或越界”. After each refusal the host's JSON still contained `[[0,9,14],[]]`. Cancelling the valid preview also left it unchanged. Both accepted merges produced `[[0,9,14],[4,9,14]]`. Undo restored the previous B marks and redo plus refresh restored the merged state. The shared text was “先来，那晚”. In the printed masks, the windows at (108, 86.5) and (78, 101.5) mm were common and the other two windows were distinct. The project's core tests also passed token, line, title, role, validation, and idempotent merge checks.

**Signed decision — pass.** Role exchange, refusal, explicit acceptance/cancellation, recovery, overlay and the digital masks work for the independently operated scenario. Two isolated contexts simulated separate devices. File transfer outside the browser, collaborative literary quality and a physical mask overlay were not measured. Independent reviewer: `/root/review_creative`, 2026-12-01.

### Reproduction from the integrated project directory

The same portable reviewer probe runs from either snapshot. Set `CHROMIUM` if Chromium is outside PATH. Python dependencies: `playwright`. In the following commands, the current directory is this project in a full repository clone that includes the final review, and Node is available for its supplementary checks.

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
node tests/core.cjs
```

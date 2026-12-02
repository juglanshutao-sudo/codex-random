# Kayles Stage · independent functional review

Reviewer /root/p11. V1 source was the frozen batch snapshot in /tmp/423snap/V1/kayles-stage--423832--p10. Blind observations were recorded first. Ran Node's included oracle and a separate Chromium touch-mode interaction script against the frozen directory via a local HTTP server.

* Oracle reported agreement on 8,192 boards and 70,656 legal move values. The game's adjacency checks rejected an intervening dark socket and crossing banks.
* In a 390 px touch viewport, tapped A1 then A3 (the selection reset to one), added A2 (a legal pair), committed and observed 13 lights and Player 2's turn. Switched to solo and played the first act to blackout by obtaining the hints, reading XOR, revealing and committing every human cue. The house replied between cues. Result: You win in 13 cues, progress 1/6, preserved on reload.
* Exported the finished JSON; scrubbed to cue 2, rehearsed, verified the new two-cue position, checked rejection of an unknown-format file, and reimported the full finished game. No uncaught browser errors.
* Material replay defect: “Rehearse from this cue / Fork the sheet” at cue 2 of 13 immediately overwrites the autosaved original. Opening Replay again shows a maximum of 2; neither the previous branch nor a recovery/confirmation control is available. A player who trusts “fork” loses a finished game unless they independently exported it first. Retain a separate copy, or explicitly label as rewind/replace with confirmation and offer an export before replacement.

Reverification should repeat these actions, inspect the compact selected-pair state and verify the old 13-cue sheet is still available, or confirm the player can cancel or export before replacing it.

## V2 recheck

Extracted the owner's frozen v2-source.tar.gz and replayed the entire 13-cue house game in Chromium. At cue 2 the rewind prompt identified exactly 11 later cues. “Keep the complete line” retained the 13-cue slider; the pre-rewind export was byte-equivalent as parsed JSON to the earlier full export. Only after selecting “Rewind and discard 11 cues” did the timeline become two cues. The compact V2 pair screenshot was opened separately: C3 and C4 both carry a checkmark and border; the prompt and commit button agree on the pair; all three chevrons render cleanly. Lamp numbers are clearly placed on dark blocks under the base. These revisions close the V1 functional and visual findings.

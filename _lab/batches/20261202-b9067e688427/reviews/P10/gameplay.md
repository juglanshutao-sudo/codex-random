# The fifth impression gameplay review

## Blind first look

I opened the field-folio image before the rules source or keeper’s transcript. The six-page booklet asks me to start at B2, read a waybill, and examine marks at the near end of one of several Reed bridges. B2 is visually unmistakable, and I can identify three competing Reed routes. I would reach for page 3 before choosing my first bridge. The stamp corners make me expect a rotation-and-overlay puzzle. The fact that the stamps are on one openly visible sheet makes claiming each stamp look like an honor-system step. The folio shows pages 1, 2, 4 and 6, so I cannot solve either the near-stone question or the final key from the overview alone.

## Reviewed artifact and play

Independent gameplay reviewer for P10, frozen at `5ef6c035c8fa55420c6756aa299359a8d7a8d233`. I played with the six-page A4 player PDF and the interactive Python entry point. I did not physically print the sheets. After completing the play I checked my results against the separate two-page A4 key. I also reviewed the wayfinding model, interactive commands, verification design and project brief.

Starting at B2 I considered the south Reed bridge. It has the correct nick, but taking the right turn lands at A3’s bell. The east bridge and right turn produce C3’s winch. From there I collected Spindle at B4 via B3, Pan at C5 via C4, and Gull at D4 via D5. In the clean terminal game, all four sites awarded the corresponding find.

I transcribed the raw squares and corner marks from the printed cut-sheet render, then rotated Rack, Spindle, Pan and Gull 3, 1, 2 and 0 clockwise quarter-turns. The resulting flag, central pier and foundation extensions match the C2→D2 plate. In the terminal game I walked D4→D3→D2→C2 and tried the return-side cut. It rejected the search. Crossing C2→D2 and entering tooth recovered the fifth box. The two-page keeper's key agreed. The existing routes are solvable in grayscale and a wrong bridge direction can be diagnosed from the published clues.

## Findings for revision

1. **The candidate plates reveal the fifth approach before earning an impression.** With only the page 5 render, I sampled the same 9×9 cell centers on all five candidates. A2→A1, E4→E3, E6→E5 and A6→B6 contain 26 marks each. C2→D2 contains 27 and is the union of all five. Each other plate is the same picture with one missing cell. Picking the sole complete ink pattern reveals the true bridge without consulting page 6 or the walks. Balance candidate populations and design swaps so a player needs evidence from each stamp. Validate the actual printed plates retain a unique full match, ambiguity when a stamp is withheld, and no unique densest/union candidate.
2. **The last on-foot observation on paper is already filled in beside the plate.** The C2→D2 plate displays “FAR-FOOT CUT tooth / On return star.” The map on page 2 has neither of these observations, and the answer box asks only for from, to and cut. The entire paper closing entry can be copied directly from one item on page 5. In the text game, the correct cut appeared on walking the bridge in the right direction. Put the paper cuts into a separate place or mark at the directional field location, and make the reader use that location to complete the entry.
3. **Physically undoing a detour does not restore stamp eligibility in the text game.** I entered `go B1`, `go B2`, `go C2`, `go C3`, `stamp`. My final two edges were the documented waybill and the current fixture was the winch. The game rejected the stamp and asked me to reconsider the bridge, near face, turn and fixture. It accepts those identical two edges after the special `return` command. Recognize retracing with ordinary adjacent movement, or recognize an exact valid leg after returning to its start. Retain rejection of a wrong near-face, wrong turn and nonadjacent shortcuts.

The direction marks, bridge-face ambiguity, separate key, physical rotations and recoverable reverse-side search worked in my play. The first two findings affect whether the physical edition rewards doing that work at all.

[Transcript](actual-play.txt) · [Independent input sequence](actual-walk.txt) · [Printed stamp reconstruction](printed-overlay.txt) · [Page 5 only plate comparison](candidate-only.txt). The two reader-page PNGs are direct renders of the player PDF at 1180 px. Baseline verdict: changes requested.

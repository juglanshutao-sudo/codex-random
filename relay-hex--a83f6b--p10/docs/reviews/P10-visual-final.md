# Relay Hex — independent frozen recheck

Frozen commit `ab995157690c1403b587d3f289f974c13ac896a2`.

## Image review before inspecting the revision

The supplied desktop capture now singles out the last Copper move at C7 with a dotted circular halo and the rail-to-rail chain. The empty G7 no longer has a distracting rectangle. The phone title and New match fit on one line, leaving room for the entire board, winner, recent moves and replay controls within the pictured phone screen. The Mint boundary rails are visually continuous and separate from the outer cells. Coordinates remain small on the phone, though the highlighted route and winner have clear visual hierarchy.

## Frozen browser recheck

Extracted the named commit with `git -C /workspace/lab archive ab995157690c1403b587d3f289f974c13ac896a2 relay-hex--a83f6b--p10` into `/tmp/a83f-visual-final`. Chromium 156.0.8078.79 ran at 1280 × 850 with mouse and 390 × 844 with touch. Browser interactions were performed against a loopback server in isolated sessions.

| Check | Observed behavior |
|---|---|
| Original keyboard failure | On each completed board, focused the third item in the move record and pressed Enter. The historical frame was selected, and `document.activeElement` remained that exact button. Tab then moved to the adjacent fourth item. Both viewport runs passed these identity assertions. |
| Complete matches and replay | Desktop B1–B7 won for Copper in 13 moves with 7 relays. Phone A4–G4 won for Mint in 14 moves with 7 relays. Both showed seven path markers and the stated winner. Previous removed the winning trace, the slider returned to the opening board, historical placements were rejected, and Latest restored the win. The terminal board survived reload. |
| Restart and exchange | Canceling New match preserved the existing result. Starting a game with the computer opening, taking Copper, and waiting for its following placement correctly advanced to 3/3 with Copper assigned to the human. Both viewport runs had zero horizontal overflow and zero uncaught page errors. |
| Independent tactical challenge | Imported the 28-move study separately for every possible human response on a 390 × 844 touch page. Each time the computer chose B6 on move 29. Tapped each of the 20 remaining legal hexes in turn. All 20 games ended on move 31 with a legal Copper win. Blocking B3 produced C5, while blocking C5 produced B3. The other 18 replies all produced B3. A separate Python six-neighbor breadth-first search confirmed the top-to-bottom path for every resulting arrangement. |
| Fresh visual inspection | Independently captured the B-file Copper victory and fourth-row Mint victory. The highlighted routes meet their corresponding rails on both boards. The phone’s winning marker, winner text and replay controls all fit within the 390 × 844 evidence. The desktop empty G7 stayed visually consistent with the other vacant cells. |

Commands were `python /tmp/a83f-visual-final/full.py relay` and `python /tmp/a83f-visual-final/advanced.py`. The tactical harness exhausted legal replies for this study; it did not repeat the project’s full 400-position experiment or estimate general playing strength.

Retained reviewer evidence: [desktop Copper win](visual-final-evidence/hex-1280.png), [phone Mint win](visual-final-evidence/hex-390.png), [phone tactical win](visual-final-evidence/hex-fork-phone.png), [gameplay and focus harness](visual-final-evidence/full.py) and [mobile tactical harness](visual-final-evidence/advanced.py).

**Verdict for ab995157690c1403b587d3f289f974c13ac896a2. Pass.** The move record retains focus, the winning connection reads clearly at both sizes, and the tactical fork wins against all 20 legal replies in the supplied position. Physical phones, other browser engines and screen readers remain unverified.

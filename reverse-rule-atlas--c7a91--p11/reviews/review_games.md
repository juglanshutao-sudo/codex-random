# Independent generative-art and interaction review

Project 20261202-c7a91-P11, reviewer task /root/review_games. V1 commit d16bf44879463af5277bfc6333c7e84220fdfa9a. Verified the 24 project blobs against Git and ran the copy on an ephemeral loopback HTTP origin. No implementation edits.

## Blind read

Reviewed evidence/desktop.png, fork-desktop.png and mobile.png before examining implementation. The original has an obvious generation-zero seam and two ordered temporal inks. The fork print shows an actual difference field, distinct removed/added inks and a count of 991. The right panel exposes rule, paired seed editor, palette, print depth and export. At mobile width the plot and legend remain intact above the editors; Origin wraps to a second row. The axis numerals and triplets are small. The source plate name is absent next to the comparison selector. The image visibly identifies the fork and its change count.

## Reproduction and scope

- Executed `node tests/reverse.mjs`, `node tests/model.mjs`, and `python /tmp/c7-games-review/p11.py /tmp/c7-games-review/p11v1` with Chromium 156.0.8078.79. Source paths include src/engine.mjs, model.mjs, proof.mjs, app.mjs and index.html. Relevant authored evidence includes evidence/endpoint.json, example-atlas.json and fork-difference.svg.
- Reversal suite enumerated all 87,040 combinations over widths 1–4 and all 256 rules. The model suite reported negative-time fork, single differing bit, adjacent unchanged row, frozen source, serialized SVG identity, cold recovery, 21 preset-width cases and 10 rejected inputs.
- Independently opened a seven-cell rule-90 endpoint with anchor 0 and rows 0101011/1010010. One forward and one back recovered its original file values. At generation −6 the branch flipped cell 3 of the second row only. Range-invalid rule 256 reverted. Editing the fork to rule 30 left the frozen source SVG byte-identical. A reopened atlas produced the identical difference SVG (2,354 bytes, SHA-256 4e5d869a50e68a76868e715adbd0573bbe1ebddda5474782709621acc93742b4). Importing unequal-width rows reported an error and retained that print. The seed edit dialog could toggle a bit by touch at 320 × 660 with no horizontal overflow. No uncaught JS errors; one HTTP 404 for /favicon.ico.
- The second-order XOR formula and rule/paired-row reconstruction align with Toffoli–Margolus and the Wolfram two-initial-state example. TimeTun’s reversible exploration is extended here to a persisted fork-local reference. Only periodic binary rings, documented time/width ranges and the sampled Chromium platform were evaluated. No press production, physical-device, human-usability or other browser testing is claimed.

## Finding and required retest

**“Save current pair” can save a different state from the print on screen.** In Frozen source, the reproduced source pair was 0101101/1011000. The button downloaded 0101101/1010000, the branch. After changing the fork rule to 30, the visible source stamp was R. 090, while the rule input and downloaded endpoint were both 30. The frozen SVG itself correctly used 90. A recipient reopening that endpoint gets a different print and continuation. Export the frozen checkpoint in Frozen source, or explicitly label each affected action's fork subject and provide a way to download the source checkpoint. Keep the difference display’s export subject explicit too. Retest source/plate/difference exports after editing the branch rule, inspecting the two rows and rule in a fresh import. This observation concerns the portable data and editor cues, independent of the sound inverse algorithm.

**First-load asset hygiene.** The icon 404 is incidental to the artwork. An explicit local icon or data favicon would close the console error. Retest a cold origin with network logging.

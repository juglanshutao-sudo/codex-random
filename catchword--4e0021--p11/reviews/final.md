# Final independent retest

Reviewer /root/flash, 2026-12-02 UTC. Fresh immutable archive of 209d81be90fbc30e46a686af56136485f30bbabf:catchword--4e0021--p11 in /tmp/p11-final-flash.rugRkp. I inspected the actual comparison screenshot before reading the changed code, then ran an independent Playwright session on loopback using local Chromium 156.0.8078.79, Python 3.12.14, Playwright 1.62.0, and a 390×844 touch viewport.

**The V1 dialog finding is closed.** Open Field guide and Casebook and query each via Playwright's `get_by_role("dialog", name=…, exact=True)`. The accessibility-tree roots were `dialog "Working with a gathering"` and `dialog "Your casebook"`. I exported a casebook, imported it into the open dialog and confirmed that the latter name persisted. Escape dismissed both panels. The comparison panel now also exposes its visible title, “Two readings of the papers”.

**The comparison examples support their captions.** I independently enumerated all leaf-ID permutations in Python and kept only those with each leaf's mate at the mirrored position. I transcribed the Salt and Blue physical, textual and witness conditions from the clue text. Using ordinary touch controls I selected these pairs and checked both witness counts.

| Dossier | Citations | First witness | Second witness |
|---|---|---:|---:|
| Salt | Common opening + Mary’s deposition | 7 | 1 |
| Salt | K ii signature + Mary’s deposition | 4 | 0 |
| Blue | Third leaf of M + returned letters | 14 | 2 |
| Blue | Second blue catchword + returned letters | 0 | 24 |

For each nonempty group I expanded the sample, decoded the visible leaf strip and checked its membership and maximum count of unchanged positions relative to my desk. Each selected example satisfied both marked clues and the named witness. Every reported zero group lacked an example. The presence/absence of a warning about other, unmarked clues agreed with the independent predicates. After each dismissal I compared the visible reading-order strip and the entire browser-saved casebook string with their pre-comparison values; both were unchanged in all four trials.

To replay, extract the subtree with `git archive 209d81be90fbc30e46a686af56136485f30bbabf:catchword--4e0021--p11`, serve it on loopback, then repeat the named controls above. Independent script executed as `python independent-final.py` in the temporary extraction. The matrix exhausts all bindings within each exercised citation pair. Other languages, screen-reader speech and browser engines were outside this focused retest. Disposition: accepted on the reviewed V3 revision.

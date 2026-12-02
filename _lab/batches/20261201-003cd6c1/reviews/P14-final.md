# P14 · Marble Parish · V3 independent final review

Reviewer `/root/review_visual`, 2026-12-02 UTC. Frozen candidate `b39ecca40e4f227e8f53d54df53c16a5ae516938`. The original custom-board and screen-width findings are in [P14-visual.md](P14-visual.md). All runs used an isolated source copy and fresh Chromium profile.

```sh
node verify.mjs
node evidence/branches.mjs
python evidence/browser.py --output /tmp/r003-visual/peg-v3-result
```

I repeated both original dead ends in my own browser script. On `o#*`, the result names the lone marble at A1, the required C1 and the available study, editing and campaign actions. The edit control takes the player back to their input. On `oo.*` after A1→C1, the result names C1 and the required D1 and gives an available Undo. On a 320 px viewport the measured document width is now 320. All five campaign routes still complete in 6, 8, 10, 12 and 14 jumps. Reload, touch, keyboard, malformed and valid board import, original endpoint analysis and the printable puzzle passed.

For the new branch analysis I separately enumerated legal moves and the complete set of singleton endpoints at 130 opening and intermediate positions, sampling 26 positions per built-in board with a fixed seed. All 305 next jumps, their endpoints and completeness flags agreed with the app. In Orchard Steps, an actual click on B3→B5 played the losing branch and B3→D3 played a winning branch. The supplied fixture with 22 holes reached its 60,000 expansion limit and displayed two proven wins and an undetermined branch; it did not label the residual branch a loss. The distributed checks also exercised zero and low budgets, 36 incomplete reports and 456 undetermined branch/target classifications.

I opened the real desktop and 320 px comparison PNGs. Each row gives the jump, whether it can attain C5, its reachable finish coordinates, and a “Play jump” control. All five choices remain visible at 320 px. The lower search-count footer is partially below the dialog viewport and can be scrolled into view. Fresh captures matched the supplied SHA-256 values 9939c144b862310ab5ba802a329a985b6583bff6a2b1c571aa8eebdb075980b5 (desktop) and c9d7e0a4f624608cf7083e8f47e75b5dcb8b219b4b0f90570f6ad480de8eab34 (phone). The engine and app source hashes were ad8363dc5a8a8ffada85f3e268152eb8433ad411a9652a19226704a2a28a98e6 and bec6f350b33837a918cd2c2c192fe9833b068ce1d02ebdba227d126747c1261d.

The original recovery and narrow-width defects are resolved. Hypothetical next jumps and uncertainty at the search cap reproduced in Chromium. Other browser engines, physical touch hardware and physical printing remain unverified.

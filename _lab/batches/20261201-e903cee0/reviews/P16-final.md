# Parcel Divide · independent final disposition

**Accepted.** P05 independently rechecked candidate `0ae2205444d150af53ffbd7421af26e0fa6a1d75` on 2026-12-02. All 32 candidate file blob hashes were verified before running a clean temporary copy. The earlier tariff and mobile findings are resolved. The replay adds a working, separately verified counterfactual study for completed contracts.

## Retest of the reported issues

- In the live initial cut, “Your parcel values · Mill prices are private” appeared immediately above the 24/16 offers. The mill banked B for 23. The player can now tell whose prices produced 16 before committing. The settled view separately offers “Watch recorded turns” and “Start a new attempt.”
- In Chromium 156.0.8078.79 at 390 × 844, the complete first confirmation occupied y=783–827. The previous candidate placed its top edge at y=959. At 320 × 568, the initial confirmation remained below the fold, with an “Adjust cut” jump available at y=177. One tap moved keyboard focus to the first direction button and placed the full confirmation at y=288–332. Tapping Horizontal and confirming then entered the parcel-pick state on both viewport sizes.
- The reviewer opened the newly captured desktop study, 390px first screen and 320px jumped-controls images. The tariff annotation, boundary, alternatives and confirmation were visible. The 320px view requires moving between map and controls.

## Normal play and replay

- A separate 1280 × 900 browser route used Enter to offer the default boundary and Space to select parcel B on the following turn. Closing and reopening the page restored that choice. The reviewer completed this route at 18/28. The unfinished replay exposed no decision study. The completed replay examined all six opening cuts, yielding ceilings 11, 21, 7, 10, 20 and 8 in selector order. The next pick offered A at 21 or recorded B at 18. The closing account reported 18 actual points and an opening ceiling of 21. The stored game record was byte-for-byte unchanged after studying alternatives.
- A fresh `python tests/browser.py` run completed all three contracts at 21/30, 45/21 and 24/50, reproduced successful and failed attempts, verified keyboard/dialog focus, persisted drafts, touch, damaged/blocked storage, bidirectional replay and private tariff boundaries. No uncaught browser errors were reported.
- `node tests/oracle.cjs` matched 1,056 binary-valued model positions with both roles and depths 1–3. `node tests/study-oracle.cjs` checked every reachable move ceiling of the authored campaign against a separately implemented point-set reference. Counts were 38, 46 and 109 alternatives across 17, 25 and 45 decision positions respectively: 193 alternatives across 87 positions.

The calculated ceilings assume optimal subsequent human decisions against the implemented deterministic mill policy. The oracle establishes these results for the authored orchards and small binary tests. The browser checks covered Chromium on three emulated viewport sizes; physical touch devices and other browser engines were outside this retest.

Signed by P05, independent final reviewer.

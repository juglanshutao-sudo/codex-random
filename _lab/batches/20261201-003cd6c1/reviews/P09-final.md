# P09 · Last Shutter · V3 independent final review

Reviewer `/root/review_visual`, 2026-12-02 UTC. I reviewed source revision `d434c6c4eae85475aefe49cf935ca1eef5c47eaf` from a fresh isolated copy. The initial stale-tab and compare-row findings are in [P09-visual.md](P09-visual.md).

```sh
node tests/spike.cjs
node tests/campaign.cjs --example
python tests/model.py
python tests/browser.py --capture
python tests/multitab.py
```

I independently repeated the original interaction with event delivery to the second tab suppressed. Tab A closed 8. Tab B still displayed the earlier board and selected 3. Reloading A kept the closure, 37 open points and the prompt to roll two dice. The other three shared-profile cases passed · live storage events, delayed events inside the open comparison dialog, and IndexedDB fallback with Web Locks disabled. Both tabs subsequently rolled 9 on the same campaign. All 128 paired model campaigns and the real three-round runs on desktop, mobile and compact Chromium also passed. HARBOR-09 again banked 9, 10 and 16 with the score-first policy.

I separately enumerated every possible one- and two-die outcome recursively using rational arithmetic and all legal combinations. From a fresh board the score-first value was 431830449503/39182082048 points with a shut probability of 1269331583/13060694016. The finish-first policy gave 216638680487/19591041024 points and shut probability 956177159/9795520512. With 1–6 open and a roll of 12, the independently optimal score action was 3 + 4 + 5 (33637/7776 points, 1613/7776 shut chance). The independently optimal shut action was 1 + 5 + 6 (33985/7776 points, 1685/7776 shut chance). This reproduces the real table-193 choice. The distributed all-state oracle passed all 512 boards, two outcomes and 6,132 board/roll pairs. Fifty-two physically possible pairs have a strict tradeoff.

The two actual final comparison screenshots show the selected objective, closures, mean points and percentages on both 1,365 px and 320 px widths. At 320 px the column labels wrap, five selectable rows remain visible, and the selected recommendation reads 21.67%. The browser selected a comparison row and committed the resulting move. The reproduced screenshot hashes were f281fabcfed119593641407c7c088a927eb1150971e2396ddb99f755770bc514 (desktop) and 1c67e52def51855d26b4a7ff694ef4acd41d9bc36e548817f540599f38a8ac8f (compact). The source hashes were 7b3eec7a33bd823af73948de8076bd91c8a28b40925a8668cd8630a6cd0a8c62 (engine.js) and 3bb8038754dc9a3e04704e8eb73701d1e65a4b9c098a3e1ee300771c6895e9f4 (play.js).

The two V1 issues are resolved, and the dual-objective comparison passes. Testing covered Chromium and emulated touch. Other browser engines and physical touch devices remain unverified.

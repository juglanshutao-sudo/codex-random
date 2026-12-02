# P15 · Emberline · V3 independent final check

Reviewer `/root/review_visual`, 2026-12-02 UTC. The V1 record and adverse-input reproducer are in [P15-visual.md](P15-visual.md). I used a fresh isolated copy and a fresh Chromium profile. The candidate source was revision `4a5cd377`. The files I retested had SHA-256 values 83a8364eae014a8f680524b8cabf97805963b8f1fcf7ee01f79c3783d977c7ef for app.js and 55997fec593cc3b10cd0e10ab85df2e15782b805b37ba86a78548fdb667a0e03 for engine.js.

```sh
node evidence/rules.cjs
python evidence/browser.py
sha256sum evidence/alternate.png
```

All rule checks, three campaign wins, a loss, reload, forward/backward replay, best retention, keyboard and phone interaction passed. I repeated my original independent adverse case by winning Alder, planning B2 in Juniper, reading Alder’s best replay and returning. The Juniper panel still said “Barrier planned at B2.” A nested best-to-last replay also restored keyboard focus to B2 and retained the active patrol. These steps erased that selection in V1.

I opened the candidate’s real alternate-result PNG. It identifies the shared start, shows that the record lost the cabin on turn 3, and compares the 229-point loss against the 325-point win. Its mobile and desktop wind controls also showed visible direction arrows and letters after the initial repair. Playing the alternate opening with B5, C3, hold and hold reproduced the score table and original PNG exactly. The PNG SHA-256 was b79520f99097d4b9d9d9a02c164c1a431407a09293a9e7dc181361940e782f3d. Exiting the trial returned to its recorded turn. Reloading during a branched trial returned to the actual patrol. Both retained identical stored record bytes.

The independent rule model previously matched 1,097 resolved turns in 360 deterministic playthroughs. This is a three-reserve abstract tactics game with a fixed wind schedule. Performance on real touch hardware and other browser engines was not tested. The prior review issue is resolved and the new alternate-turn feature passes independent review.

# P09 · Last Shutter · independent visual and use review

## First look, before reading the implementation

I opened the desktop, phone and comparison images directly. On the desktop board, 3 and 5 are visibly selected, the dice show three and five pips, the roll reads 8, and the “3 + 5 = 8 · Ready to close” line leads to “Close shutters.” The action, scorecard, first-turn ledger and strategy control all fit on one desktop screen. On the phone I can still identify all nine large shutters and the action without scrolling. The scorecard continues below the bottom of that viewport. The comparison lists six moves, explains why smaller scores are preferable, and distinguishes 8 at 9.06 points from 3 + 5 at 15.12. Only the best move has an obvious selection button. The other rows look like reference text.

| Examined image | SHA-256 |
| --- | --- |
| evidence/desktop.png | ae392e82e1d31aa4d845b1c54365c3cbf73e6e54ca725de918997e410f1fb277 |
| evidence/mobile.png | 45f7386e7f23267a1c3aec0f9c092af8b23896611f8501c5759c6739637120e7 |
| evidence/compare.png | bd8564dd6c9029654edb4b59c332c79373fcd1daf23856439d67a0ca8b302a18 |

## Play and reproduction

Independent reviewer `/root/review_visual`, 2026-12-02 UTC. I ran the following in an isolated copy. Chromium drove actual buttons, keyboard events and touch taps against the local HTTP entry point. The screenshots regenerated there match all three hashes above.

```sh
node tests/spike.cjs
python tests/model.py
node tests/campaign.cjs --example
python tests/browser.py --capture
```

The Fraction oracle matched all 512 states and 6,132 board/roll combinations. The initial expectation was 431830449503/39182082048. The 128 seeded repeat campaigns included 48 shut rounds, 336 blocked rounds and 109 single-die throws. Through the UI, the 1,365 × 920, 390 × 844 and 320 × 740 campaigns each banked 9, 10 and 16 and restored the 35-point result after reload. I confirmed a keyboard closure and zero-point single-die finish on table-6. The comparison dialog lists alternatives as text and applies only the leading move. Choosing other combinations directly on the board works.

I also exercised a fresh 320 px-wide browser context. Closing with 7 + 9 against 8 was disabled, with “Over by 8.” A spaces-only seed returned “Enter a seed,” 40 W characters fit without widening the viewport, and a corrupt localStorage record reopened a playable fresh board with a notice.

## Reproducible progress loss

1. Open the same local URL in two tabs of the same browser profile on the HARBOR-09 opening.
2. In tab A select 8 and click “Close shutters.” The instruction becomes “Roll two dice.”
3. Without refreshing tab B, click shutter 3 there. Reload tab A.
4. Tab A returns to “Make a total of 8,” shows “3 = 3 · Need 5 more,” and shutter 8 is open. The completed closure has disappeared.

The two tabs overwrite the one localStorage entry from independent in-memory action histories. The receiver does not handle the storage event, and the writer does not check whether the saved revision advanced. The short single-tab game and exact advisor are reproducible. Multi-tab resume needs coordination or an explicit conflict choice to protect a player’s progress. I tested desktop Chromium and emulated mobile widths. Actual touch hardware and other browser engines remain unverified.

# Understudy at the Orpheum — independent release review

**Software verdict: PASS.** Project `20261201-b50fa832-P09`. Reviewer `/root/interactive_release` reviewed V3 `fdb75151ff3b554c781023b29d069237fd3b3ef2` on 2026-12-02 UTC. Input `/workspace/scratch/review/fdb75151ff3b554c781023b29d069237fd3b3ef2/orpheum--b50fa832--p09`. Browser tests ran in a disposable copy because they regenerate images. Environment: Debian 13, Node 24.22.3, Python 3.12.14, Playwright 1.62.0, Pillow 13.0.0, Chromium 156.0.8078.79 with loopback HTTP.

**Visual inspection.** I opened the supplied `desktop`, `mobile`, `mobile-reveal`, `casting`, `early-curtain` and `curtain-call` WebPs. On the phone the stage and cue remain in view above the fixed GO bar. The bar names four missing conditions at the sixth beat. All five scenery controls fit one line. Desktop has a readable three-zone stage legend, two cast descriptions with different costs, and visibly distinct end panels showing the actual counts. At 390 px the smaller progress slashes and disabled controls still take more effort to distinguish than the large cue and GO. Beat numbers and text supply the same progression. This is my inspection of rendered images.

**V1 medium save defect — closed.** I selected scenario 6, moved the chair left and banked a line. I opened the browser file chooser three times with a missing V1 seed, a Boolean V2 seed, and an unknown V2 cast. Each produced a visible invalid-file message without a confirmation button. After all three the current record was still `{"version":2,"seed":6,"cast":"li","actions":["cl","book"]}`. The owner suite also rejected the fractional seed. I downloaded the half-beat JSON to disk, reopened it through the file chooser in a second clean browser context, declined the first replacement, then accepted the second. Reload restored both used crew. The next keyboard G produced `1 / 1` and appended precisely one `go`.

**V1 interaction evidence gap — closed for Chromium.** Keyboard Tab/Enter opened help, G inside the modal left the opening beat alone, and Escape returned focus to `help`. At 390×844 a hit test at (180,800) landed on GO, whose measured rectangle was x=15.59, y=784, width=314.80, height=53. Touch input switched between preview, dialogue and desk, banked and undid a line, then called GO for `1 / 1`. Both a full run replay and an 18-beat resumption ran in the browser suite. No page exceptions were recorded.

**V3 casting and outcomes — pass.** Button-driven scenario 3 reached `18 / 18` and `3 / 3` for each cast member, and exported the active performer's entire action list. Yu's replay closed with the bridge-rail line. Loading the very same commands with cast `li` produced `终场失利`, `12 / 18`, `1 / 3`. Twelve consecutive G keys in the default show produced the other failure, `提前落幕`. The engine search found perfect paths for both casts across all six scenarios and reproduced six legacy saves. These are observable gameplay and persistence differences.

**Reproduction.** From a fresh copy of the named snapshot, I ran the following commands, all with exit 0.

```sh
python -B tests/spike.py
node tests/game.cjs
CHROMIUM=/usr/bin/chromium python -B tests/browser.py
```

The additional independent half-beat procedure above used actual download, Playwright `expect_file_chooser`, `set_files`, a fresh context and DOM focus/hit tests. The three files were `{"version":1,"actions":["go"]}`, `{"version":2,"seed":false,"cast":"li","actions":["go"]}` and `{"version":2,"seed":1,"cast":"bad","actions":[]}`.

**Remaining human evidence.** Touch emulation and successful action sequences establish that these operations work in the tested browser. Five-person unaided comprehension, felt difficulty, enjoyment and time for a first full show remain unmeasured. No physical phone, screen-reader session or human participant was involved in this review.

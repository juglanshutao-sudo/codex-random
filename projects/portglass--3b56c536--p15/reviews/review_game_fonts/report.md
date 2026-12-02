# P15 Portglass V1 independent review

**Verdict — CHANGES REQUIRED.** The entire campaign, bonus ambiguity rules, command-line replay and minimax advice pass. The narrow-screen header extends beyond the viewport at two tested widths, including the documented 320-pixel test. Ordinary release sign-off awaits the responsive fix and independent retest.

Reviewer `/root/review_game_fonts`, ordinary-project reviewer for core use, implementation, visual design and delivery. I contributed no project code or design. I reviewed `d3a6c4539393e761d6f435aef4832400eb532264`, project tree `46ae518bb3bf37193258de51c9ca35923c632a02`, against the tracked P15 brief. Source and brief came from a private `git archive`. All four levels, test cases and screenshots belong to that version. Linux x86-64, Python 3.12.14, Node 24.22.3, Chromium 156.0.8078.79 and Playwright 1.62.0.

## Independent observations and play

I opened both committed PNGs with the image viewer before reading the brief, owner documents, or source. The instrument, highlighted port pair and field-notes panel communicate how a measurement reduces the possibilities. On the phone the hypothesis controls remain next to the chamber. The square lettered sockets and numbered ports communicate different roles even without colors. The monospaced secondary text is small, and the fixed mirror has a subtler visual treatment. [First-look notes](blind.txt)

I played all four chambers in real Chromium using Space on focused controls. On a separate 320-pixel touch context I played Double refraction and Vanishing point. Independent expected observations drove each decision. I tested correct and contradictory guesses, incomplete input, repeated reverse probes, advice, empty and solved states, refresh, forward progression, rules/Escape, cancelled reset, and confirmed reset. A different answer from the authored bonus layout won. Touch port hitboxes measured at least 29 CSS pixels in each dimension. No page exceptions were captured. I also opened the independently captured solved screens. [Play log](play.log) · [Desktop capture](desktop-live.png) · [320-pixel phone capture](mobile-live.png)

## Implementation and evidence

The independent oracle connected undirected cell faces and then partitioned every candidate arrangement by boundary observations. Across the three campaign chambers and bonus it generated 312 maps and all **2,629 reachable survivor sets** (27, 234, 2,325, 43). Every production ranking, worst bucket, tie and exit bucket matched. The authored campaign answers had one layout each, and the bonus target had five. All five won in equivalent mode and were classified ambiguous in exact mode. An inconsistent layout failed in each chamber. Single-socket handedness and reversibility held. The supplied verification replayed both saved CLI transcripts, rejected malformed input and reproduced the trial artifact. [Independent graph log](graph.log) · [Full oracle](oracle.json) · [Author suite rerun](owner-suite.log)

The project supplies local source, original levels, license, offline browser and CLI launch instructions, dependencies/version details, normal and equivalent command replays, visual directions and images. I reviewed the three primary references. Black Box verifies behavior-equivalent layouts and gives the player a contradictory beam when appropriate. Laser Maze documents graduated optical challenges, and Lazors demonstrates visible mirror routing and hints. They establish a relevant audience and prior mechanics. There is no player study measuring Portglass engagement. The remaining experience gap is concrete. After an inconsistent guess the player receives endpoints but cannot inspect the route their own proposal implies. A player-controlled trace of the proposal could explain this without exposing hidden mirrors. [Black Box rules](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/doc/blackbox.html) · [Laser Maze](https://www.ravensburger.us/en-US/pdp/44001014) · [Lazors](https://store.steampowered.com/app/341290/Lazors/)

## Open issue PG-1

Owner `/root/p15`. At 320 and 335 CSS pixels, the header's final Rules button extends to x=332.89 and 347.89 respectively. The full-page 320-pixel screenshot is 333 pixels wide. Horizontal panning is required to bring the whole control into view. The board remains usable. The previous test compares document scrollWidth with innerWidth, which both expand together on mobile. Repair header sizing and assert document scrollWidth and the control's right edge against the requested or client viewport. Recheck at 320, 335, 360 and 390 and confirm that rules, level selection and gameplay remain reachable at each size. No corrective commit or retest is claimed here. [Measured viewport data](width.log) · [Mobile capture](mobile-live.png)

## Reproduce

From `projects/portglass--3b56c536--p15` in the pinned archive, set `REVIEW` to the directory containing this report, then run

```sh
python -B scripts/verify.py
python -Bu "$REVIEW/graph.py"
python -Bu "$REVIEW/play.py"
python -Bu "$REVIEW/width.py"
```

The last two commands start their own loopback servers. The archived file set was selected using `git archive d3a6c4539393e761d6f435aef4832400eb532264 projects/portglass--3b56c536--p15 _lab/batches/20261201-3b56c536/briefs/P15.json`. Tests covered Chromium on Linux with mobile emulation. Hardware touch, Safari and assistive technology were outside this review.

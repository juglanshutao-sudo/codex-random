# 四人先后 · Cue Quartet

四位舞者，十六拍。甲的手臂落下时，乙开始侧步。改动甲的入拍，能看到乙、丙以及后来等待丙的甲依次延迟。另一个由时钟独立触发的舞者仍按原拍进场。

![Passing current in the choreography studio](evidence/desktop.png)

## Run

From this directory, run `python3 -m http.server 8000 --bind 127.0.0.1` and open [the local studio](http://127.0.0.1:8000/). The browser uses the local HTML, JavaScript and CSS files. No build, CDN, account, audio device or network service is needed. Browser tests use a local HTTP origin. The managed Chromium installation blocks direct file navigation.

1. Play **Passing current**. Its initial paused frame is count 3, when B responds to A. Rewind to begin at count 1. Use the slider for fractional counts or the numbers on the score for whole counts. On narrow screens, scroll the score horizontally.
2. Select A1 and change **Entry count** from 1 to 2. B1 moves from 3 to 4 and C1 from 6 to 7. D1 stays at 9. Each phrase contains one of four distinct gesture accents.
3. Click **Add cue**, choose a performer and movement, then choose a source gesture or an independent clock count. For a watched gesture, enter a wait of 0–4 counts after its accent.
4. Set a destination numerically or choose **Place on floor** and tap inside the outline. X runs from audience left to right, depth from upstage to downstage. The dashed line and ring show the selected phrase's travel and endpoint. Motion holds between phrases.
5. Edit the title, save a portable JSON score and reopen it using **Open**. Each successful edit also updates a local browser draft when storage permits. **Export** produces a printable, standalone HTML beat grid and cast cue list, or a looping, animated SVG of the full rehearsal. The sheet includes unresolved problems if exported while editing.

Try the built-in **In unison** and **Broken circuit** studies. To repair the broken one, select A1 in the diagnostic list, change its source to the score clock, and enter on count 1. Open [Passing places](examples/close-pass.json) and select its close-pass report to inspect two trajectories between count ticks. [Example of an actual exported rehearsal sheet](evidence/authored-sheet.html)

## What the score represents

The engine resolves a clock anchor or follows another phrase's entry plus its named accent offset plus a wait. Arm drops and side steps signal two counts after entry, half turns three, high reaches one. A four-count phrase may start as late as count 13. Phrases on different performers can overlap. Each performer has one body, so overlapping phrases on the same body require correction. Cycles, missing sources, blocked descendants and time beyond the closing boundary appear as selectable repair items. In an invalid draft, unaffected entries remain on the timeline. Playback and motion export require a coherent full score.

The four figures and their joint poses are original procedural cutouts. Position interpolates linearly between consecutive destinations, while limb poses ease through preparation, accent and release. The 128-frame SVG samples the score eight times per count at its chosen tempo. Native SVG animation support is needed to play the loop. The format supports up to 64 cues, four performers, a 40–200 BPM tempo and normalized stage coordinates. Starting positions are carried by the JSON document and cue destinations are editable on stage.

A closest-approach diagnostic examines all six dancer pairs on the normalized square coordinate system, dividing time at every entry and exit. On each interval, relative movement is linear. The minimum is at the clamped projection of the relative starting vector onto the relative motion vector. A report appears for a minimum separation of seven units or less. The view stretches the floor to fit. The distance is a composition aid in normalized units. The model has no limb clearance, sight lines, individual reaction-time variation, music synchronization or real-world physical calibration.

## Reproduce checks

Run the portable model suite from the project directory with Node.js 18 or later.

```sh
node tests/score.cjs
python3 tests/probe.py
```

For the end-to-end check, install Playwright for Python and its Chromium browser and run the following.

```sh
python3 -m pip install playwright==1.62.0
python3 -m playwright install chromium
python3 tests/browser.py
```

If using a separately installed Chromium, set `CHROMIUM_PATH` to its executable. The browser script creates a temporary localhost server and writes fresh screenshots, including a touchscreen viewport, and a generated sheet in `evidence/`. Verification here used Node 24.22.3, Python 3.12, Playwright 1.62.0 and Chromium 156.0.8078.79. See the [model results](evidence/model-checks.txt), [browser results](evidence/browser-checks.txt), [mobile view](evidence/mobile.png) and [close pass on the floor](evidence/floor.png).

## Project record

P10, batch 20261201-3bac1db6. The primary creative risk was giving a visible gesture a reliable downstream timing meaning while retaining legibility among simultaneous performers. The project investigates a documented choreography practice using a small editable score. [Source comparisons, demand evidence and four visual directions](docs/design.md) · [Iterations, evidence and review scope](docs/stages.md)

All source, movement samples, figure geometry, icons and UI are original to the project and supplied under [MIT](LICENSE). The studio relies on locally available typefaces and browser primitives. Source essays, product documentation and their images retain their respective rights. Their code, choreography, footage, datasets and images are not redistributed. Codex Designer's native Wish branch informed the design review on 2026-12-01. Node, Python and Playwright ran the checks.

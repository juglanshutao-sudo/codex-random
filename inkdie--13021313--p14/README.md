# Inkdie · 六面墨旅

Inkdie is a four-plate printmaking puzzle. Roll a numbered wooden block over permanent ink pads, then onto each marked tile with the requested color and numbered physical face underneath. Overprint asks you to use the same face twice with different inks.

Open `index.html` in a browser or run `python -m http.server 3344` in this directory and visit `http://localhost:3344/`. The game needs no build, network service, or external media. Play with the arrow keys, WASD, directional buttons, or taps on neighboring squares. Undo restores ink and impressions. The library saves a separate working route and shortest personal completion per plate on this device. **Check my route** computes the shortest finish from your actual cube orientation, inks, position and remaining budget. It can reveal a single next roll and the physical face that will land. An impossible continuation leaves your work intact so you can undo. The route viewer lets you step through a working route, personal best or shortest proof while preserving your current game.

| Plate | Press task | Optimal rolls | Budget |
|---|---|---:|---:|
| First register | Ink and print face 3 in vermilion | 6 | 12 |
| Counterprint | Coordinate face 3 with a second colored face | 10 | 23 |
| Overprint | Re-ink face 3 after the first impression | 10 | 22 |
| Final edition | Keep two face identities straight across three impressions | 19 | 31 |

## Verification

Run these commands from the project directory. Browser checks require Python with Playwright plus Chromium on PATH or an executable path in `CHROMIUM`.

```sh
node tests/v0.cjs
node tests/orientation.cjs
node tests/certify.cjs
node tests/continuations.cjs
python tests/revisions.py /tmp/inkdie-regressions
python tests/browser.py /tmp/inkdie-captures
```

The solver treats each legal roll as one edge. Its visited key includes the square, all six oriented face IDs, all six face inks and the number of ordered impressions. FIFO search returns the first completion and the certificates include the number of visited states in every completed shallower layer. The test reruns each search with a bound one smaller than its witness. A second geometry implementation rotates axis-aligned face normals and compares all 96 directed pose transitions. See [certificates](evidence/certificates.json), [stages](stages.md), and [design and sources](design.md).

A separate exhaustive depth-limited traversal cross-checks seven early continuations, including two positions without a legal finish within budget. All 49 prefixes of the four certified shortest routes return the corresponding remaining distances. See [continuation results](evidence/v3/continuations.txt).

![First register on the press bed](evidence/v3/desktop.png)

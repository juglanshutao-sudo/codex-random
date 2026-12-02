# Hex Courier · 六角邮差
A turn-based postal puzzle for pencil-puzzle players. Chart a course through five tidal islands, collect each letter before delivering it, and match each chart’s shortest certified crossing. Original game, maps and art, MIT licensed.

## Play
Run `python -m http.server 8015 --bind 127.0.0.1` from this folder and open `http://127.0.0.1:8015/`. No build or network assets. A modern browser with native dialogs and SVG is required.

Click a ringed hex, or Tab to it and press Enter. Wait advances the tide without changing location. A move is legal when its landing cell is dry **on the next phase**. You may leave a shoal as it floods or enter one as it dries. Each envelope and its matching flag are labeled A, B or C. Uncollected letters remain at their envelopes even if you visit their flags first. Carrying capacity is unlimited. Every move and wait costs one turn.

Open Chart index to select any chart. A completed chart offers the next one. Undo/restart keep personal bests. The browser saves each chart separately using local storage when available. Export route saves played moves plus a shortest-route certificate. Open route rechecks legality and certificate layers before replacing the active route. Opening a valid file replaces the saved run for that chart. For a finished example open [the Saltmere route](demo/saltmere.json).

## How the certificate works
Breadth-first search visits position × phase × collected mask × delivered mask. The first goal depth is minimal because all edges cost one. The witness supplies an upper bound. The list of fully exhausted, deduplicated layer sizes describes the lower-bound search. Verification requires reconstructing these layers from the built-in chart. A partial run may be exported, and its certificate still describes the entire chart from turn zero. No uniqueness claim is made.

## Verification
* `node tests/rules.js` runs rule fixtures and all five campaign shortest paths. [Output](evidence/rules.txt)
* `python tests/browser.py` starts a temporary localhost server and uses Python Playwright plus Chromium. Install the optional `playwright` Python package to recreate screenshots. Set `CHROMIUM` if the executable lives elsewhere. [Browser evidence](evidence/browser.txt)
* [Desktop chart](evidence/desktop.png) · [Phone chart](evidence/mobile.png) · [Certified delivery](evidence/certified.png)
* [Design and iterations](docs/iterations.md) · [Related work and rights](docs/references.md)

The chart index is an open campaign with five authored maps. Browser-local scores are a convenience for individual players.

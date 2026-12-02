# Salt Negative · 盐影三联

Three prints share edition 73. A particle landing on an oblique seam, an open rim or three small islands becomes part of the surface met by the next particle. Cream gives way to saffron, salmon and charcoal as each plate grows. The short engraved strokes turn through the empty space around the branches.

![Salt Negative, edition 73. An oxide-red fault, a green caldera and a blue group of shoals.](edition-0073/triptych.png)

**View and print** the [vector triptych](edition-0073/triptych.svg), the [raster triptych](edition-0073/triptych.png) or the [five-stage replay](edition-0073/replay.png). Individual impressions are available for [Fault](edition-0073/01-fault.svg), [Caldera](edition-0073/02-caldera.svg) and [Shoals](edition-0073/03-shoals.svg). Each has a matching 1140 × 1662 px PNG and compressed growth record in [the edition folder](edition-0073/).

## Explore the growth record

Open the self-contained [growth reader](edition-0073/reader.html) in a browser. It contains all three plates. Choose a plate, drag the slider to an attachment, then step once to see which cell joined and which earlier neighbour it touched. Switch **Browse by** to **launch** to inspect the attempts between deposits. The final position of each escaped or timed-out walker is recorded, including positions outside the print. Play runs through successive events. The reader opens paused.

The left view shows the occupied lattice at the selected prefix. The ring selects a walker; the 11 × 11 loupe places a dot on its earlier parent, when present. Position and travel are also shown as text. The display recomputes its distance bands and hatching for each prefix. The SVG and PNG remain the printable artwork.

![A recorded attachment on the Caldera plate in the growth reader](evidence/v3/reader-desktop.png)

## At the press

Run these commands from the project directory. 全程离线。三个盘面共用一个随机种子，可单独替换成核形状，也可用保存记录重印生长过程。

```sh
# Regenerate the shipped ensemble into a fresh directory.
python salt.py grow --out my-edition

# Change just the middle mask. Identical masks now receive identical growth.
python salt.py grow --masks fault shoals shoals --out changed-mask

# Make another edition and change the pigment sequence.
python salt.py grow --edition 2026 --particles 1050 --score nocturne --out night-print

# Export the single-plate reader and the printable five-stage sheet.
python salt.py replay edition-0073/02-caldera.json.gz --out rim-history

# Check every delivered byte, decoded image, causal edge and failure fixture.
python verify.py

# Exercise the reader on desktop and a touch viewport with Chromium + Playwright.
python browser_verify.py
```

Use `--vector-only` with either command for standard-library-only SVG, HTML and history production. PNG export also requires Inkscape on PATH and Pillow. `python salt.py grow --help` lists target, seed, mask and budget bounds. A nonempty output directory is protected. An exhausted launch budget saves the partial impressions and records, labels them PARTIAL and exits with code 2. A corrupt archive or output failure returns 1. You can exercise the partial path immediately with `python salt.py grow --particles 100 --budget 0 --vector-only --out unstruck`.

Print the SVG at your chosen size. The folio PNG measures 2646 × 1605 pixels, roughly 8.82 × 5.35 inches at 300 dpi. Ink colors are RGB approximations. Physical paper and ink will affect a press proof. The PNGs preserve the reference typography on systems with different local fonts.

## How to read a plate

The tiny shape above each deposit count shows the nucleation mask. Cream marks the mask and first quarter of the target. The next two inks identify the middle quarters, then charcoal records the last quarter. Colors use attachment index rather than walk duration. In a partial print the unresolved quarters can stay empty. A replay shows prefixes of the available events at 0, 25, 50, 75 and 100 percent. The initial mask is visible even at zero. Standalone sheets preserve the achieved and target counts. Exhausted budgets are printed alongside the partial status. Replays inherit the archived score and accept an optional `--score` override.

Printmakers and generative-art enthusiasts can compare the shelter inside the open caldera with the exposed ends of the fault. Replacing a single mask lets the unaffected plates act as controls. These are constructed mineral impressions. The finite walker model has no calibration to any particular mineral.

## Mechanism and bounds

1. A seeded CPython Mersenne Twister selects a uniform **perimeter cell** of the aggregate's bounding rectangle expanded by seven cells. Each walker then takes equiprobable unit steps north, south, east or west. The boundary has no periodic adjacency.
2. At first orthogonal contact with an occupied pixel the walker attaches irreversibly. The recorded parent is the earliest occupied neighbour to have made that position attachable. The three shoals can begin as separate components. Every later particle descends from at least one initial seed cell.
3. A 16-cell exterior region gives walkers space outside the printing area. Escapes at the outer boundary and contacts outside the printable stencil consume their launch. Each launch takes at most 1,200 moves. The per-plate ceiling is the user budget multiplied by 1,200 moves. Attachment count never exceeds the target. At high targets the stencil increasingly shapes peripheral branches. The art-directed 840-deposit ensemble leaves every deposited cell at least five cells from the paper edge.
4. A second, deterministic pass computes distance to the occupied set with costs 10 for axial steps and 14 for diagonal steps. Stepped ink density and tangent hatching in the empty field follow this distance. Dividing by ten gives between 0.9899 and 1.0771 times the true Euclidean distance on an unobstructed grid. These are rendering distances. Particle attachment itself uses exact integer coordinates. The replay retains the distance bands and omits the fine hatching at thumbnail scale.
5. `*.json.gz` contains `seeds=[[x,y],…]`, then `events=[[x,y,parent_x,parent_y],…]` in arrival order (top-left origin), settings, pigment score, launch fates and total walk steps. Walls, masks and pigments are original. The history checker independently replays coordinates into a set and rejects duplicated, out-of-bounds, nonadjacent and forward parentage. It checks the seed coordinates against the named mask and reconciles every launch, contact and move with the run totals. Current records also contain `launches=[[fate,steps,x,y],…]`, with fate 0 for an attachment, 1 for escape and 2 for timeout. Earlier archives without this optional table open in deposit mode. SHA-256 digests are listed in the [manifest](edition-0073/manifest.json).

The archive stores each walker's terminal cell and step count. Intermediate path coordinates are discarded. Timeouts, finite launch geometry and the printable stencil change the incoming flux. This project measures neither a fractal dimension nor an infinite-plane DLA distribution.

## Sources and relation to the work

* Witten and Sander develop irreversible aggregation of diffusing particles and discuss branching, scaling structures. Here the shared mechanism is random walking followed by irreversible contact. Our stored lattice parents and pigment quarters support visual comparison of three designed seeds. [Diffusion-limited aggregation](https://doi.org/10.1103/PhysRevB.27.5686)
* The NetLogo DLA model demonstrates a central seed, replacement walkers, near-aggregate launch and a stopping rule to avoid distorted edges. Our perimeter launch and exterior region serve a related purpose. The controlled boundary test shows precisely when the earlier margin stalled. [NetLogo Models Library](https://ccl.northwestern.edu/netlogo/models/DLA)
* The Coding Train demonstration makes walkers and clusters visible and explores single or multiple seeds. This folio extends that teaching idea to connected seed paths and several separated islands. Its archive preserves each parent and yields a printable replay. [Coding Challenge 34](https://thecodingtrain.com/challenges/34-diffusion-limited-aggregation)

All simulation, composition, plate geometries and images were produced here. The references informed the mechanism. Their code and artwork are not bundled. Original code and artwork are issued under the [MIT license](LICENSE). The reference environment uses CPython 3.12.14, Pillow 13.0.0 with zlib 1.3.1, Inkscape 1.4 (Debian 1.4-6), fonts-urw-base35 20200910-8 and fonts-dejavu-core 2.37-8. Font assets remain with their suppliers. Different font or rasterizer versions can alter PNG bytes. Vector composition and log generation run without external packages.

[Design and probe plan](evidence/design.md) · [Iteration log](ITERATIONS.md) · [Raw V0 records](evidence/v0.json) · [Boundary experiment](evidence/boundary-trials.json) · [Review corrections](evidence/v2/review-fixes.json) · [Final artifact verification](evidence/v3/verify.json) · [Offline Chromium checks](evidence/v3/browser.json). The optional browser test uses Python Playwright 1.62.0 and system Chromium. It loads the exact exported HTML bytes into an offline document and checks controls, magnified event data and occupied cells.

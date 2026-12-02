# 影幕曲谱 · Umbra Score

Umbra Score turns a point light and flat cut-paper shapes into an offline, looping SVG. Move a light key or change the cutout’s distance from the lamp and the projected size and trajectory change together. The same compile produces a timestamped still sheet for checking the shot.

**《鹤渡余晖》** 展示两张纸雕在灯幕上的八秒往返。打开循环 SVG 观看，或用六帧接触印样核对掠日、交叠和回程。修改 JSON 里的灯位、剪影深度或关键帧后，可在本地重新生成两份 SVG。

![Six-frame contact print for The Bellwether Crossing](evidence/contact.png)

- [Play the loop](demo/loop.svg)
- [Open the contact print](demo/contact.svg)
- [Edit The Bellwether Crossing score](examples/bellwether.json)
- [Start with two diamonds](examples/minimal.json)
- [Try the rapid-depth stress score](examples/depth-stress.json)

## Compile a shot

Requires Python 3.10 or later with the standard library. Use a browser with SVG animation support for playback. Download or keep the SVG as a local file and open it in the browser directly. Repository previews and image converters may display only the starting frame.

From this directory, run the following commands.

```sh
python3 umbra.py render examples/bellwether.json --out build/crossing
python3 umbra.py --help
python3 verify.py
```

Open `build/crossing/loop.svg` and `build/crossing/contact.svg`. To author a shot, copy `examples/minimal.json`, edit the silhouette vertices and key positions, then run `python3 umbra.py validate my-shot.json` followed by `python3 umbra.py render my-shot.json --out build/my-shot`. Try editing the near diamond’s only depth from 5 to 3. It grows and reacts more strongly to the same lamp sweep. The far cutout keeps its original motion. The CLI reports the screen-space error bound and how many adaptive samples it needed.

Validation checks the whole timeline and reports the offending field or occluder and time. It exits with status 2 for invalid scores and output errors. A failed score leaves existing exports intact. A successful render into an existing destination replaces `loop.svg` and `contact.svg`. Each completed file is renamed into place atomically. Renders to the same directory use an exclusive lock, so a second writer receives an error while the first writer publishes its pair. If a forced process termination leaves an abandoned `.umbra-export.lock` in that directory, remove the empty lock directory before retrying.

## Score format

Coordinates use SVG axes, with x increasing right and y increasing down. Depth z increases from the lamp toward the fixed parallel screen. Use the same units for planar positions and depth. Timing is in seconds and supports up to six decimal places.

| Field | Values |
| --- | --- |
| `version` | Required integer `1`. |
| `title`, `caption` | Required title of 1–80 printable characters. Optional description up to 240 characters, included in the loop’s accessible description. |
| `duration`, `fps` | Duration 0.1–60 seconds. Optional base sampling rate 4–60, default 24. |
| `tolerance_px` | Optional maximum geometric interpolation error in screen pixels. Range 0.01–8, default 0.5. |
| `screen` | Required integer `width` and `height` in 32–8192 and numeric `z`. Optional `glow: [x,y]`, `radius`, and `paper` as three `#RRGGBB` colors from center to outer edge. |
| `lamp` | One to 128 key objects with `t` and `position: [x,y,z]`. |
| `occluders` | One to 16 shapes drawn in the listed order. Each has a unique lowercase `id`, 3–256 local `points`, and its own `keys`. Optional `fill` and `opacity` between 0 and 1. |
| Occluder key | Lamp key fields plus optional clockwise `angle` in degrees and positive `scale` from 0.001 to 64. Omitted angle and scale use 0 and 1. Rotate and scale about local `[0,0]`. |
| `frames` | One to 24 sorted still times in `[0, duration]`. Defaults to six evenly spaced stills including 0. |
| `scenery` | Up to 512 static `behind` or `front` details, ordered within each layer. Each has a `layer`, optional `opacity`, and exactly one shape. `polygon: [[x,y],...]` and `ellipse: [cx,cy,rx,ry]` take `fill`. `line: [[x,y],...]` takes `stroke` and optional `width`. |

Each track starts at `t: 0`, then increases strictly and finishes before `duration`. The compiler adds a closing key with the first pose. Position, depth and scale interpolate linearly. Angle takes the shortest arc between two keys. To choreograph a full turn, include intermediate angles less than 180° apart. Use simple polygons. A repeated first vertex at the end is optional. Other repeated vertices, intersecting or touching non-neighboring edges and adjacent edges that double back are rejected with edge or vertex numbers. All coordinates must be finite and within ±1,000,000.

## The projection

For lamp \(L=(L_x,L_y,L_z)\), a transformed local cutout vertex \(Q=(Q_x,Q_y,Q_z)\), and screen depth \(S_z\), the shadow coordinate follows this relation.

```text
m = (Sz - Lz) / (Qz - Lz)
shadow_xy = lamp_xy + m * (vertex_xy - lamp_xy)
```

At fixed depth the factor \(m\) is uniform over one cutout, so one translate, one uniform scale and one rotation animate its whole contour. The GPU or browser never needs the source score. The compiler embeds the sampled transform lists and loops them with SVG’s declarative animation. Each authored key and contact time is included, even off the base sample grid. The compiler also subdivides intervals that would exceed the chosen screen-space tolerance. Reduced-motion mode displays the first pose.

The compiler checks `lamp.z < occluder.z < screen.z` and `m ≤ 64`. It checks the union of lamp and current occluder key times, including the closing pose. Between those times both depth differences are affine. Once ordering makes the denominator positive, the magnification check is also an affine inequality, so checking both ends covers the entire interval.

### Why the bound covers intermediate frames

Between adjacent trajectory keys, write `d(u)` for the lamp-to-cutout gap and `m(u)` for magnification, with normalized time `u` from 0 to 1. The projected translation is `lamp.xy + m * (cutout.xy - lamp.xy)`, and projected scale is `m * cutout.scale`. In both products, the vector or scalar factor `h` after `m` is affine. The difference between the exact product and SVG’s linear interpolation of its two endpoint values is

```text
delta(u) = (m1 - m0) * (d1*h0 - d0*h1) * u*(1-u) / d(u)
max u*(1-u)/d(u) = 1 / (sqrt(d0) + sqrt(d1))²
```

The second expression holds across the entire interval, including its only internal maximum. The compiler adds the translation error norm to the absolute scale error times the furthest contour vertex’s radius. The rotation interpolates exactly in the model because authored angle keys are part of the grid. This conservative bound covers every polygon point under the declared interpolation, including off-screen geometry. It measures geometric error in SVG screen units before browser precision, playback scheduling and rasterization.

The compiler bisects over-tolerance intervals until they pass the bound. It reports a score error with the limiting cutout and interval if the tolerance would need more than 8,192 samples or require subdivision below its timestamp resolution. In that case loosen `tolerance_px` or slow the relevant depth motion, then recompile.

## Existing workflows and the gap

Inspected on 2026-12-02. These sources establish that code-authored animation has working tools and documented workflows. The narrower need for point-lamp shadows is an inference from the production task and the convenience of one lighting edit driving both scale and position. No creator interviews or adoption data informed this build.

- Motion Canvas documents TypeScript generator scenes and real-time preview. Its 3.17.2 release is dated 2024-12-14. Umbra Score targets a smaller workflow with light and plane depths in the input and a portable loop plus review stills in the output. Motion Canvas is MIT-licensed. [Introduction](https://motioncanvas.io/docs/) · [Release](https://github.com/motion-canvas/motion-canvas/releases/tag/v3.17.2) · [Source](https://github.com/motion-canvas/motion-canvas)
- The Manim Community README shows a Python `Scene` that transforms a square into a circle, then opens a rendered video for preview. Manim’s general scene API accepts the animator’s transform instructions. Umbra Score derives the transforms from relative geometry and emits vector artwork. Manim Community publishes two MIT notices covering upstream and community contributions. [Usage and license](https://github.com/ManimCommunity/manim#usage) · [v0.19.0 changelog](https://docs.manim.community/en/stable/changelog/0.19.0-changelog.html)
- SVG.js 3.2 animation docs describe per-element runners, shared timelines and transform interpolation. Those are direct element animation controls. Umbra Score derives coordinated transforms from one lantern track and archives them in declarative SVG. SVG.js is MIT-licensed. [Animation docs](https://svgjs.dev/docs/3.2/animating/) · [Source and license](https://github.com/svgdotjs/svg.js)

The crane contours, reed shapes, landscape, keyframes, scores, test scenes, and SVG design were created here. The referenced projects supplied workflow examples. The compiler incorporates none of their code, media, or data. The artwork uses vector shapes and system font fallbacks.

## Evidence and limits

- **V0** tested the projection and rejection conditions with an independent exact-arithmetic program. The centered lamp doubles a square at half depth. Displacing the lamp to `(3,-2,0)` moves its shadow centroid to `(-3,2)`. Bringing the same cutout closer to the lamp makes the projection five times larger than the local shape. Parallel or inverted plane ordering and a 1,000× projection fail. [Pre-specification](evidence/v0-plan.md) · [Raw output](evidence/v0.txt)
- **V1** exports an 8-second original scene with two independently keyed cutouts and 204 samples. The exact wrap produced equal start/end transform matrices in Chromium. A 1 ms look on either side of the wrap gave a maximum matrix component change of 0.1123. All six contact panels matched their live transforms to within 0.00022, accounting for the browser’s timing and matrix precision. The offline test served the two exported SVGs by local request interception because this Chromium environment restricts direct file navigation. It recorded no other resource requests. Reduced motion displayed a stationary first pose. [Verification transcript](evidence/v1-run.txt) · [Browser measurements](evidence/browser.json)

- **V2** reproduced the independent review findings. A crossing contour validated, and a 4 fps depth ramp displayed a scale of 35.2 at 0.12 seconds where geometry gave 11.6364. Contour validation now catches crossings and retraces. Twenty-seven narrow reed leaves were redrawn as simple polygons. The V2 CLI diagnosed a 42.32 px base-grid error bound on the ramp. [Reproductions](evidence/v2-reproduced.txt) · [V2 transcript](evidence/v2-run.txt)
- **V3** adds 23 samples to the low-fps ramp and bounds its error by 0.4926 px. The fresh Chromium midpoint read 11.63646. A sweep of 251 times found a peak corner error of 0.49248 px. A separate test compares the exported SVG’s translation, rotation and scale at 1,001 times with both lamp and cutout moving. Bellwether’s 204-sample base grid had a 0.004119 px geometric bound. Its exact seam and six-frame fidelity were verified again in Chromium. [V3 verification](evidence/v3-run.txt) · [Live browser measurements](evidence/browser-v3.json) · [Captured 2.62 s frame](evidence/crossing-t2.62.png)

`python3 verify.py` runs the tests, checks the V0 transcript, reproduces the bundled SVGs byte-for-byte, and builds the small authoring sample and the rapid-depth test in a temporary directory. For an optional visual recheck, use Python Playwright, Pillow and Chromium and run `python3 evidence/browser_probe.py --output /tmp/umbra-browser`. Set `--chromium` for a different Chromium path.

The model uses a point light and parallel flat planes. Shadows have hard edges, painter-order overlaps and a stylized static light field. A looser tolerance allows smaller SVGs on demanding scores. Closed tracks guarantee positional continuity at the wrap. Seam velocity depends on the author’s near-seam keys. Rotation, translation, and scale preserve each local polygon; articulating cutouts or a moving receiver would require an extension.

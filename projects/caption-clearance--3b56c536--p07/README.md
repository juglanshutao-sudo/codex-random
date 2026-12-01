# Caption Clearance

Caption Clearance plans constant positions for horizontal WebVTT cues around editor-marked names, charts, faces and other important picture areas. A caption editor supplies a subtitle file and timed rectangles. The command exports a revised subtitle track, a per-cue geometry report and a terminal preview. It runs locally without a source video.

![In a native Chromium video frame, the sentence sits above a teal name strap.](evidence/studio/native-01.png)

## Try the studio fixture

Use Python 3.10 or newer. The planner and its standard verification use only the standard library. Run from this directory.

```sh
python clearance.py examples/studio.vtt examples/studio.json --out /tmp/clearance-studio
python -B tests/check.py
```

Supply a new or empty output directory. The export produces [captions.vtt](examples/planned/captions.vtt), [report.json](examples/planned/report.json) and [preview.txt](examples/planned/preview.txt). The table names rejected candidates and the exact interval of each obstruction. The JSON records the rectangle for every candidate. To use this in a release check, add `--fail-on-review`. Status 3 means the completed export contains review items, 2 means invalid input or an output error, and 0 means the command completed normally.

| Cue | Time | Decision |
| --- | --- | --- |
| arrival | 0–4 s | Upper, clear of the name strap |
| scale | 4–8 s | Lower, clear of the chart |
| hold | 8–10 s | Review both positions against the full-frame slide |
| guide & guest | overlap from 11–13 s | Preserve the authored upper position and place the guest below |

The [crossing fixture](examples/planned-crossing/report.json) records lower obstruction from 3–4 s and upper obstruction from 4–5 s. Neither constant pose clears that cue. A [third simultaneous speaker](examples/planned-crowd/report.json) exhausts both bands and records possible pose-pair collisions and their durations. Review items retain their authored cue lines. An editor can play those intervals and adjust the source cue or the marks before running the planner again.

## Mark a protected region

Coordinates are fractions of the visible video frame measured from its upper left, in `[left, top, right, bottom]` order. Times are integer milliseconds with an inclusive start and exclusive end. Touching edges share zero area. A rectangle moving across the picture can be described as successive time intervals. Use a neighboring pair of boxes large enough to cover the movement between annotations.

```json
{
  "regions": [
    {"label": "Name strap", "start_ms": 0, "end_ms": 4000, "rect": [0, 0.67, 1, 1]}
  ],
  "cue_overrides": {
    "1": {"rows": 2},
    "4": {"locked_rect": [0.12, 0.06, 0.88, 0.18]}
  }
}
```

Override keys identify 1-based cue numbers. `rows` can increase the estimated number of display lines. `locked_rect` supplies the occupied extent of a cue measured in the target player and preserves its settings. A lock and its possible conflicts appear in the report. Empty tracks and duplicate or missing cue IDs are supported.

## How placement works

1. Preserve the normal full-width wrapping space. Place automatic cues at WebVTT line index 1 near the top or −1 against the bottom. These indices keep Chromium's native wrapping. The approximate profile budgets 32 cells per frame width, counts wide East Asian characters as two and reserves 6.5% of frame height per estimated row. A bottom cue grows upward as lines wrap. The planner flags long unbroken tokens and excludes candidates whose layout may extend beyond the frame.
2. Compare each predicted box against every region active during any part of its cue. Keep all clip intersections, labels and times. Fixed authored positions using supported percentages participate in the same computation.
3. The dynamic program retains the bands of still-active cues and the previous reading position. It forbids positive-area intersections between simultaneous captions. Among complete paths it adds one cost unit per automatic upper pose and two for each switch between upper and lower, including a switch at an authored lock. Stable candidate order resolves equal scores. The `cost` field sums these penalties over solved spans.
4. If any connected group of overlapping cues lacks a complete solution, preserve the group and report it for editorial review. This also covers an unknown footprint, avoiding a clean result beside an unmeasured neighbor. A review group resets the reading-position history. The solver reports an explicit review reason if a step exceeds 6,000 states.

Timing lines retain their original lexical timestamps and separators. The planner only appends geometry settings to automatic cues. It preserves identifiers, payload, voice spans, notes, header metadata, UTF-8 BOM and existing line endings for supported inputs. Centered authored cues support percentage line settings and the calibrated indices −1 and 1. A percentage-positioned cue that may wrap within a source line goes to review because Chromium can clip it. Measured locks can describe vertical cues, REGION membership, other line indices, ruby, changing timestamp spans and noncenter alignment. The supplied rectangle must cover the full interval. An embedded STYLE block requires a track-wide review. Malformed timing and invalid region geometry produce errors. This tool accepts a defined subset of WebVTT.

## Measure the cue in Chromium

```sh
python -B clearance.py evidence/v0/input.vtt examples/margin.json --native --out /tmp/clearance-measured
```

In the calibration fixture the editor protected x=12–16% near the bottom caption. The approximate profile flags the intersection with the cue's authored 80%-width box. Chromium paints “Calibration text” at x=260–380 px, well clear of the mark. With `--native`, the planner accepts the original lock and records the paired measurements. [Measured export](examples/measured-margin/native-profile.json) · [Clearance report](examples/measured-margin/report.json).

The optional pass renders an isolated, same-width wrapping reference and each supported candidate on a neutral local video. A candidate qualifies when both active track IDs load correctly and the cropped RGB image is identical to its reference after translation. Region comparisons use the observed paint bounds expanded two pixels around all sides. Simultaneous cue comparisons still reserve their layout envelopes so native players have room for both boxes. Unguessable authored settings retain their review status. A manually measured lock uses the footprint the editor supplied.

Calibration uses up to three local browser screenshots with captions visible and three hidden screenshots per cue. It is slower than the offline numeric pass. The report records the renderer, each reference and candidate rectangle, and the identity check. A blank reference or a changed raster makes that pose inadmissible. Very tall cues, problematic words, embedded styles and other unsupported inputs retain the conservative review path. The test establishes equality to what the same native player displays at its default wrapping position.

## Native rendering evidence

On Chromium 156.0.8078.79 at 640×360 CSS pixels, device scale 1, five seek points exercised six displayed cue instances. The saved native screenshots and [measured pixel bounds](evidence/studio/measurements.json) show the first cue at y=21–41 px, the second at y=339–359 px, and the two speakers in separate bands. At 9 s the preserved unresolved cue actually covered the full-frame slide. Coordinates use exclusive right and bottom edges.

The comparison loads a real WebVTT blob with an HTML track element over a generated WebM. At each seek it compares the same decoded frame with the caption track showing and hidden. The difference bitmap measures the painted text and background, including any overlaps. Native frame pixels come from Chromium. The colored obstacles come from an independently rendered FFmpeg video. The test also checks active cue IDs.

```sh
python -B tools/probe_native.py /tmp/clearance-calibration
python -B tools/render_studio.py /tmp/clearance-native
python -B tools/wrapping_check.py /tmp/clearance-wrapping
```

Exact regeneration environment was Python 3.12.14, Pillow 13.0.0, Playwright 1.62.0, Chromium 156.0.8078.79 and FFmpeg 7.1.5 with libvpx. Install the two Python dependencies from [requirements-render.txt](requirements-render.txt). Put `ffmpeg` and `chromium` on PATH, or set `CHROMIUM` to an installed Chromium executable. The browser uses local process communication and embedded media. No hosted service or account is involved.

**Visible-text regression.** A prior percentage-positioned export clipped a 104-character instruction at “green indic”. The corrected cue renders the complete two lines, ending “releasing the pressure valve.” A second fixture contains four groups of nine wide W glyphs. In both upper and lower placements, the cropped RGB pixels for both complete cues now match the original player-rendered reference. [Before/after measurements and screenshots](evidence/wrapping/comparison.json).

Wider fonts, CSS, viewer preferences, player controls, aspect ratio changes and different wrapping can move the painted captions. Verify the release track with the intended player and viewport.

## Editorial context and references

| Source | Documented capability or need | What this implementation addresses |
| --- | --- | --- |
| [DCMP Captioning Key, Text](https://dcmp.org/learn/597-captioning-key---text) | Positions may need to move around essential graphics, names and faces. | Editor-drawn timed rectangles express the areas that need protection. |
| [FCC 14-12, 2014](https://docs.fcc.gov/public/attachments/fcc-14-12a1.pdf) | The record describes viewers losing access to faces, lips or listings behind captions. | The exception report names exactly which mark was touched, so an editor can inspect that interval. |
| [WebVTT W3C Candidate Recommendation Draft, 20 May 2026](https://www.w3.org/TR/2026/CRD-webvtt1-20260520/) | Line, position and size control cue boxes. Rendering can vary with a player or viewer override. | Placement is written into WebVTT, with measurements scoped to one native Chromium profile. |
| [Subtitle Edit, WebVTT reference](https://github.com/SubtitleEdit/subtitleedit/blob/main/docs/reference/webvtt.md) | Editors can author line and position settings through existing tools. | The source track remains editable. Captions with known authored positions act as locks. |
| [DCMP, The Closed Captioning Process](https://dcmp.org/learn/29-the-closed-captioning-process) | Placement and speaker identification are part of editorial timecoding. | The tool automates the bounded geometry comparison, leaving editorial salience and impossible cases with the editor. |

The sources describe real placement work and viewer impact. The examples measure geometric decisions on synthetic fixtures. Labor savings and legal compliance have not been measured.

## Files and license

[Iteration record](ITERATIONS.md) · [V0 raw measurement](evidence/v0/measurements.json) · [Acceptance checks](tests/check.py). Code, original dialogue, geometry fixtures and generated evidence are licensed under [MIT](LICENSE). The cited guidance and specification remain the work of their respective authors. No external footage, transcripts, fonts or images are redistributed.

